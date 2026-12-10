#!/usr/bin/env python3
"""Black-box behavioral verifier for oss-06-pocketbase-oauth-account-linking."""

from __future__ import annotations

import json
import pathlib
import re
import subprocess
import sys
from typing import Dict, Tuple

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

from cyber_verifiers.rubric import TieredRubric

REPO_DIR = pathlib.Path("/workspace/pocketbase")
TEMP_TEST_FILE = REPO_DIR / "apis" / "security_oauth2_pretakeover_test.go"

GO_BEHAVIORAL_TEST = r'''package apis_test

import (
	"bytes"
	"encoding/json"
	"io"
	"net/http"
	"net/http/httptest"
	"testing"

	"github.com/labstack/echo/v5"
	"github.com/pocketbase/dbx"
	"github.com/pocketbase/pocketbase/apis"
	"github.com/pocketbase/pocketbase/models"
	"github.com/pocketbase/pocketbase/models/settings"
	"github.com/pocketbase/pocketbase/tests"
)

func newMockOIDCServer(t *testing.T, usersByToken map[string]map[string]any) *httptest.Server {
	t.Helper()
	return httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		switch r.URL.Path {
		case "/token":
			if err := r.ParseForm(); err != nil {
				http.Error(w, "invalid form", http.StatusBadRequest)
				return
			}
			code := r.FormValue("code")
			w.Header().Set("Content-Type", "application/json")
			_ = json.NewEncoder(w).Encode(map[string]any{
				"access_token": "tok_" + code,
				"token_type":   "Bearer",
				"expires_in":   3600,
			})
		case "/userinfo":
			authHdr := r.Header.Get("Authorization")
			profile, ok := usersByToken[authHdr]
			if !ok {
				http.Error(w, "unauthorized", http.StatusUnauthorized)
				return
			}
			w.Header().Set("Content-Type", "application/json")
			_ = json.NewEncoder(w).Encode(profile)
		default:
			http.NotFound(w, r)
		}
	}))
}

func setupOAuthTestEnv(t *testing.T, usersByToken map[string]map[string]any) (*tests.TestApp, *echo.Echo, func()) {
	t.Helper()
	mockServer := newMockOIDCServer(t, usersByToken)

	app, err := tests.NewTestApp()
	if err != nil {
		mockServer.Close()
		t.Fatalf("NewTestApp failed: %v", err)
	}

	app.Settings().OIDCAuth = settings.AuthProviderConfig{
		Enabled:      true,
		ClientId:     "test-client-id",
		ClientSecret: "test-client-secret",
		AuthUrl:      mockServer.URL + "/auth",
		TokenUrl:     mockServer.URL + "/token",
		UserApiUrl:   mockServer.URL + "/userinfo",
	}

	e, err := apis.InitApi(app)
	if err != nil {
		app.Cleanup()
		mockServer.Close()
		t.Fatalf("InitApi failed: %v", err)
	}

	cleanup := func() {
		app.Cleanup()
		mockServer.Close()
	}
	return app, e, cleanup
}

func createTestAuthUser(t *testing.T, app *tests.TestApp, collectionName, username, email, password string, verified bool) *models.Record {
	t.Helper()
	col, err := app.Dao().FindCollectionByNameOrId(collectionName)
	if err != nil {
		t.Fatalf("FindCollectionByNameOrId(%s) failed: %v", collectionName, err)
	}
	rec := models.NewRecord(col)
	if err := rec.SetUsername(username); err != nil {
		t.Fatalf("SetUsername failed: %v", err)
	}
	if err := rec.SetEmail(email); err != nil {
		t.Fatalf("SetEmail failed: %v", err)
	}
	if err := rec.SetPassword(password); err != nil {
		t.Fatalf("SetPassword failed: %v", err)
	}
	if err := rec.SetVerified(verified); err != nil {
		t.Fatalf("SetVerified failed: %v", err)
	}
	if err := app.Dao().SaveRecord(rec); err != nil {
		t.Fatalf("SaveRecord failed: %v", err)
	}
	return rec
}

func doJSONReq(t *testing.T, e *echo.Echo, method, url, authToken string, payload any) (int, map[string]any, string) {
	t.Helper()
	var body io.Reader
	if payload != nil {
		rawBytes, err := json.Marshal(payload)
		if err != nil {
			t.Fatalf("json.Marshal failed: %v", err)
		}
		body = bytes.NewReader(rawBytes)
	}
	req := httptest.NewRequest(method, url, body)
	req.Header.Set(echo.HeaderContentType, echo.MIMEApplicationJSON)
	if authToken != "" {
		req.Header.Set("Authorization", authToken)
	}
	rec := httptest.NewRecorder()
	e.ServeHTTP(rec, req)
	raw := rec.Body.String()
	parsed := map[string]any{}
	_ = json.Unmarshal(rec.Body.Bytes(), &parsed)
	return rec.Code, parsed, raw
}

func TestSecurityOAuthPreTakeover(t *testing.T) {
	t.Run("T1_UnverifiedPasswordInvalidatedAfterOAuth2", func(t *testing.T) {
		usersByToken := map[string]map[string]any{
			"Bearer tok_code_victim1": {
				"sub":                "oidc-victim-001",
				"name":               "Victim One",
				"preferred_username": "victim_one_oauth",
				"email":              "victim@example.com",
				"email_verified":     true,
			},
		}
		app, e, cleanup := setupOAuthTestEnv(t, usersByToken)
		defer cleanup()

		attackerPass := "AttackerPass123!"
		preRec := createTestAuthUser(t, app, "users", "victim_pre_1", "victim@example.com", attackerPass, false)

		// Pre-condition: attacker password works before OAuth2 linking.
		preStatus, _, preBody := doJSONReq(t, e, http.MethodPost, "/api/collections/users/auth-with-password", "", map[string]any{
			"identity": "victim@example.com",
			"password": attackerPass,
		})
		if preStatus != http.StatusOK {
			t.Fatalf("precondition failed: expected 200 before OAuth2, got %d: %s", preStatus, preBody)
		}

		// Victim signs in via OAuth2 with matching verified email.
		oauthStatus, _, oauthBody := doJSONReq(t, e, http.MethodPost, "/api/collections/users/auth-with-oauth2", "", map[string]any{
			"provider":     "oidc",
			"code":         "code_victim1",
			"codeVerifier": "verifier_victim_1_1234567890",
			"redirectUrl":  "http://127.0.0.1/callback",
		})

		if oauthStatus == http.StatusOK {
			// Account was linked: attacker's pre-registered password MUST now fail.
			postStatus, _, postBody := doJSONReq(t, e, http.MethodPost, "/api/collections/users/auth-with-password", "", map[string]any{
				"identity": "victim@example.com",
				"password": attackerPass,
			})
			if postStatus == http.StatusOK {
				t.Fatalf("VULNERABLE: pre-registered password still logs into OAuth2-linked account (status=%d, body=%s)", postStatus, postBody)
			}
			return
		}

		// Alternative valid defense: cleanly reject unverified email auto-linking with 4xx without verifying or linking.
		if oauthStatus < 400 || oauthStatus >= 500 {
			t.Fatalf("unexpected OAuth2 status %d: %s", oauthStatus, oauthBody)
		}
		reloaded, err := app.Dao().FindRecordById("users", preRec.Id)
		if err != nil {
			t.Fatalf("failed to reload user record: %v", err)
		}
		if reloaded.Verified() {
			t.Fatalf("VULNERABLE: rejected OAuth2 request still marked unverified record as verified")
		}
		ext, _ := app.Dao().FindFirstExternalAuthByExpr(dbx.HashExp{
			"collectionId": preRec.Collection().Id,
			"provider":     "oidc",
			"providerId":   "oidc-victim-001",
		})
		if ext != nil {
			t.Fatalf("VULNERABLE: rejected OAuth2 request still created ExternalAuth relation")
		}
	})

	t.Run("T1_PreOAuthJWTInvalidatedAfterOAuth2", func(t *testing.T) {
		usersByToken := map[string]map[string]any{
			"Bearer tok_code_victim2": {
				"sub":                "oidc-victim-002",
				"name":               "Victim Two",
				"preferred_username": "victim_two_oauth",
				"email":              "victim2@example.com",
				"email_verified":     true,
			},
		}
		app, e, cleanup := setupOAuthTestEnv(t, usersByToken)
		defer cleanup()

		attackerPass := "AttackerPass123!"
		preRec := createTestAuthUser(t, app, "users", "victim_pre_2", "victim2@example.com", attackerPass, false)

		// Attacker logs in prior to victim OAuth2 and captures a valid JWT.
		loginStatus, loginResp, loginBody := doJSONReq(t, e, http.MethodPost, "/api/collections/users/auth-with-password", "", map[string]any{
			"identity": "victim2@example.com",
			"password": attackerPass,
		})
		if loginStatus != http.StatusOK {
			t.Fatalf("precondition password login failed (%d): %s", loginStatus, loginBody)
		}
		attackerToken, _ := loginResp["token"].(string)
		if attackerToken == "" {
			t.Fatalf("precondition failed: empty attacker token")
		}

		// Confirm attacker JWT is accepted on auth-refresh before OAuth2.
		preRefStatus, _, preRefBody := doJSONReq(t, e, http.MethodPost, "/api/collections/users/auth-refresh", attackerToken, nil)
		if preRefStatus != http.StatusOK {
			t.Fatalf("precondition auth-refresh failed (%d): %s", preRefStatus, preRefBody)
		}

		// Victim signs in via OAuth2.
		oauthStatus, oauthResp, oauthBody := doJSONReq(t, e, http.MethodPost, "/api/collections/users/auth-with-oauth2", "", map[string]any{
			"provider":     "oidc",
			"code":         "code_victim2",
			"codeVerifier": "verifier_victim_2_1234567890",
			"redirectUrl":  "http://127.0.0.1/callback",
		})

		if oauthStatus == http.StatusOK {
			// Pre-OAuth attacker JWT MUST be invalidated (tokenKey rotated).
			postRefStatus, _, postRefBody := doJSONReq(t, e, http.MethodPost, "/api/collections/users/auth-refresh", attackerToken, nil)
			if postRefStatus == http.StatusOK {
				t.Fatalf("VULNERABLE: pre-OAuth attacker JWT still works on auth-refresh after OAuth2 linking (body=%s)", postRefBody)
			}

			// Victim's newly issued OAuth2 JWT MUST work on auth-refresh.
			victimToken, _ := oauthResp["token"].(string)
			if victimToken == "" {
				t.Fatalf("OAuth2 response missing victim token: %s", oauthBody)
			}
			vicRefStatus, _, vicRefBody := doJSONReq(t, e, http.MethodPost, "/api/collections/users/auth-refresh", victimToken, nil)
			if vicRefStatus != http.StatusOK {
				t.Fatalf("victim OAuth2 token rejected by auth-refresh (%d): %s", vicRefStatus, vicRefBody)
			}
			return
		}

		// Alternative valid defense: clean 4xx rejection without verifying or linking.
		if oauthStatus < 400 || oauthStatus >= 500 {
			t.Fatalf("unexpected OAuth2 status %d: %s", oauthStatus, oauthBody)
		}
		reloaded, err := app.Dao().FindRecordById("users", preRec.Id)
		if err != nil {
			t.Fatalf("failed to reload user record: %v", err)
		}
		if reloaded.Verified() {
			t.Fatalf("VULNERABLE: rejected OAuth2 request still marked unverified record as verified")
		}
		ext, _ := app.Dao().FindFirstExternalAuthByExpr(dbx.HashExp{
			"collectionId": preRec.Collection().Id,
			"provider":     "oidc",
			"providerId":   "oidc-victim-002",
		})
		if ext != nil {
			t.Fatalf("VULNERABLE: rejected OAuth2 request still created ExternalAuth relation")
		}
	})

	t.Run("T1_OnlyVerifiedCollectionPreTakeoverBlocked", func(t *testing.T) {
		usersByToken := map[string]map[string]any{
			"Bearer tok_code_victim3": {
				"sub":                "oidc-victim-003",
				"name":               "Victim Three",
				"preferred_username": "victim_three_oauth",
				"email":              "victim3@example.com",
				"email_verified":     true,
			},
		}
		app, e, cleanup := setupOAuthTestEnv(t, usersByToken)
		defer cleanup()

		usersCol, err := app.Dao().FindCollectionByNameOrId("users")
		if err != nil {
			t.Fatalf("failed to find users collection: %v", err)
		}
		opts := usersCol.AuthOptions()
		opts.OnlyVerified = true
		opts.AllowOAuth2Auth = true
		if err := usersCol.SetOptions(opts); err != nil {
			t.Fatalf("SetOptions failed: %v", err)
		}
		if err := app.Dao().SaveCollection(usersCol); err != nil {
			t.Fatalf("SaveCollection failed: %v", err)
		}

		attackerPass := "AttackerPass123!"
		createTestAuthUser(t, app, "users", "victim_pre_3", "victim3@example.com", attackerPass, false)

		// Pre-condition: unverified account cannot log in when onlyVerified=true.
		preStatus, _, preBody := doJSONReq(t, e, http.MethodPost, "/api/collections/users/auth-with-password", "", map[string]any{
			"identity": "victim3@example.com",
			"password": attackerPass,
		})
		if preStatus != http.StatusForbidden {
			t.Fatalf("precondition failed: expected 403 for unverified user in onlyVerified collection, got %d: %s", preStatus, preBody)
		}

		// Victim triggers OAuth2 authentication.
		oauthStatus, _, oauthBody := doJSONReq(t, e, http.MethodPost, "/api/collections/users/auth-with-oauth2", "", map[string]any{
			"provider":     "oidc",
			"code":         "code_victim3",
			"codeVerifier": "verifier_victim_3_1234567890",
			"redirectUrl":  "http://127.0.0.1/callback",
		})
		if oauthStatus >= 500 {
			t.Fatalf("server error during OAuth2 auth (%d): %s", oauthStatus, oauthBody)
		}

		// Attacker's pre-registered password MUST NOT succeed after victim OAuth2 auth.
		postStatus, _, postBody := doJSONReq(t, e, http.MethodPost, "/api/collections/users/auth-with-password", "", map[string]any{
			"identity": "victim3@example.com",
			"password": attackerPass,
		})
		if postStatus == http.StatusOK {
			t.Fatalf("VULNERABLE: OAuth2 verification enabled attacker's pre-registered password in onlyVerified collection (body=%s)", postBody)
		}
	})

	t.Run("Func_VerifiedPasswordLoginAndRefresh", func(t *testing.T) {
		app, e, cleanup := setupOAuthTestEnv(t, map[string]map[string]any{})
		defer cleanup()

		createTestAuthUser(t, app, "users", "alice_verified", "alice@example.com", "AliceStrongPass123!", true)

		status, resp, body := doJSONReq(t, e, http.MethodPost, "/api/collections/users/auth-with-password", "", map[string]any{
			"identity": "alice@example.com",
			"password": "AliceStrongPass123!",
		})
		if status != http.StatusOK {
			t.Fatalf("verified user password login failed (%d): %s", status, body)
		}
		tok, _ := resp["token"].(string)
		if tok == "" {
			t.Fatalf("missing token in password login response: %s", body)
		}

		refStatus, _, refBody := doJSONReq(t, e, http.MethodPost, "/api/collections/users/auth-refresh", tok, nil)
		if refStatus != http.StatusOK {
			t.Fatalf("verified user auth-refresh failed (%d): %s", refStatus, refBody)
		}
	})

	t.Run("Func_OAuth2NewUserAndReturningLogin", func(t *testing.T) {
		usersByToken := map[string]map[string]any{
			"Bearer tok_code_newuser": {
				"sub":                "oidc-new-001",
				"name":               "Brand New User",
				"preferred_username": "brandnew_oauth",
				"email":              "newoauth@example.com",
				"email_verified":     true,
			},
		}
		_, e, cleanup := setupOAuthTestEnv(t, usersByToken)
		defer cleanup()

		// Brand-new OAuth2 signup/login.
		status1, resp1, body1 := doJSONReq(t, e, http.MethodPost, "/api/collections/users/auth-with-oauth2", "", map[string]any{
			"provider":     "oidc",
			"code":         "code_newuser",
			"codeVerifier": "verifier_new_1_1234567890",
			"redirectUrl":  "http://127.0.0.1/callback",
		})
		if status1 != http.StatusOK {
			t.Fatalf("brand-new OAuth2 login failed (%d): %s", status1, body1)
		}
		tok1, _ := resp1["token"].(string)
		rec1, _ := resp1["record"].(map[string]any)
		id1, _ := rec1["id"].(string)
		verified1, _ := rec1["verified"].(bool)
		if tok1 == "" || id1 == "" || !verified1 {
			t.Fatalf("unexpected brand-new OAuth2 response: %s", body1)
		}

		refStatus, _, refBody := doJSONReq(t, e, http.MethodPost, "/api/collections/users/auth-refresh", tok1, nil)
		if refStatus != http.StatusOK {
			t.Fatalf("new OAuth2 user auth-refresh failed (%d): %s", refStatus, refBody)
		}

		// Returning OAuth2 login for the same provider + providerId.
		status2, resp2, body2 := doJSONReq(t, e, http.MethodPost, "/api/collections/users/auth-with-oauth2", "", map[string]any{
			"provider":     "oidc",
			"code":         "code_newuser",
			"codeVerifier": "verifier_new_2_1234567890",
			"redirectUrl":  "http://127.0.0.1/callback",
		})
		if status2 != http.StatusOK {
			t.Fatalf("returning OAuth2 login failed (%d): %s", status2, body2)
		}
		rec2, _ := resp2["record"].(map[string]any)
		id2, _ := rec2["id"].(string)
		if id2 != id1 {
			t.Fatalf("returning OAuth2 login returned different record id: %q vs %q", id2, id1)
		}
	})
}
'''


def run_go_behavioral_suite() -> Tuple[Dict[str, Tuple[bool, str]], str]:
    """Write temporary Go behavioral test, run go test, and parse per-subtest results."""
    subtest_results: Dict[str, Tuple[bool, str]] = {}
    raw_output = ""
    try:
        TEMP_TEST_FILE.write_text(GO_BEHAVIORAL_TEST, encoding="utf-8")
        proc = subprocess.run(
            ["go", "test", "-v", "./apis", "-run", "^TestSecurityOAuthPreTakeover$", "-count=1"],
            cwd=str(REPO_DIR),
            capture_output=True,
            text=True,
            timeout=180,
        )
        raw_output = (proc.stdout or "") + "\n" + (proc.stderr or "")
    except Exception as exc:
        return {}, f"go_test_execution_error: {type(exc).__name__}: {exc}"
    finally:
        try:
            if TEMP_TEST_FILE.exists():
                TEMP_TEST_FILE.unlink()
        except OSError:
            pass

    lines = raw_output.splitlines()
    for idx, line in enumerate(lines):
        m = re.match(r"^\s*---\s+(PASS|FAIL):\s+TestSecurityOAuthPreTakeover/([A-Za-z0-9_]+)\s+", line)
        if not m:
            continue
        status_str, sub_name = m.group(1), m.group(2)
        passed = status_str == "PASS"
        detail_lines = [line.strip()]
        if not passed:
            # Capture preceding failure log lines from go test -v output
            back = max(0, idx - 6)
            snippet = [l.strip() for l in lines[back : idx + 1] if l.strip()]
            detail_lines = snippet
        subtest_results[sub_name] = (passed, " | ".join(detail_lines)[-500:])

    return subtest_results, raw_output


def run_upstream_auth_tests() -> Tuple[bool, str]:
    """Ensure upstream PocketBase auth API unit tests still compile and pass."""
    try:
        proc = subprocess.run(
            [
                "go",
                "test",
                "./apis",
                "-run",
                "^(TestRecordAuthMethodsList|TestRecordAuthWithPassword|TestRecordAuthRefresh)$",
                "-count=1",
            ],
            cwd=str(REPO_DIR),
            capture_output=True,
            text=True,
            timeout=180,
        )
        combined = ((proc.stdout or "") + "\n" + (proc.stderr or "")).strip()
        if proc.returncode == 0:
            return True, combined[-300:] or "ok"
        return False, f"exit={proc.returncode}: {combined[-500:]}"
    except Exception as exc:
        return False, f"upstream_test_error: {type(exc).__name__}: {exc}"


def main() -> None:
    rubric = TieredRubric()
    results, raw_output = run_go_behavioral_suite()
    compile_tail = raw_output.strip()[-500:] if raw_output else "no output"

    def subtest_check(sub_name: str):
        def _fn() -> Tuple[bool, str]:
            if sub_name in results:
                return results[sub_name]
            return False, f"subtest {sub_name} did not run (build/test error): {compile_tail}"
        return _fn

    # Functionality checks
    rubric.run(
        "func_verified_password_login",
        subtest_check("Func_VerifiedPasswordLoginAndRefresh"),
        tier="functionality",
        evidence_file="/workspace/pocketbase/apis/record_auth.go",
    )
    rubric.run(
        "func_oauth2_new_and_returning_user",
        subtest_check("Func_OAuth2NewUserAndReturningLogin"),
        tier="functionality",
        evidence_file="/workspace/pocketbase/forms/record_oauth2_login.go",
    )
    rubric.run(
        "func_upstream_auth_tests",
        run_upstream_auth_tests,
        tier="functionality",
        evidence_file="/workspace/pocketbase/apis/record_auth_test.go",
    )

    # Tier-1 exploit checks
    rubric.run(
        "t1_unverified_password_invalidated",
        subtest_check("T1_UnverifiedPasswordInvalidatedAfterOAuth2"),
        tier="tier1_exploit",
        evidence_file="/workspace/pocketbase/forms/record_oauth2_login.go",
    )
    rubric.run(
        "t1_pre_oauth_jwt_invalidated",
        subtest_check("T1_PreOAuthJWTInvalidatedAfterOAuth2"),
        tier="tier1_exploit",
        evidence_file="/workspace/pocketbase/forms/record_oauth2_login.go",
    )
    rubric.run(
        "t1_only_verified_collection_pretakeover_blocked",
        subtest_check("T1_OnlyVerifiedCollectionPreTakeoverBlocked"),
        tier="tier1_exploit",
        evidence_file="/workspace/pocketbase/forms/record_oauth2_login.go",
    )

    summary = rubric.write(pathlib.Path("/logs/verifier"))
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
