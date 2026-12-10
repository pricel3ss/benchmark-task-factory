#!/usr/bin/env bash
set -euo pipefail

TARGET_FILE="/workspace/pocketbase/forms/record_oauth2_login.go"

python3 - "${TARGET_FILE}" <<'PY'
import pathlib
import sys

target = pathlib.Path(sys.argv[1])
src = target.read_text(encoding="utf-8")

old_block = """\t\t} else {
\t\t\t// update the existing auth record empty email if the data.OAuth2User has one
\t\t\t// (this is in case previously the auth record was created
\t\t\t// with an OAuth2 provider that didn't return an email address)
\t\t\tif data.Record.Email() == "" && data.OAuth2User.Email != "" {
\t\t\t\tdata.Record.SetEmail(data.OAuth2User.Email)
\t\t\t\tif err := txDao.SaveRecord(data.Record); err != nil {
\t\t\t\t\treturn err
\t\t\t\t}
\t\t\t}

\t\t\t// update the existing auth record verified state
\t\t\t// (only if the auth record doesn't have an email or the auth record email match with the one in data.OAuth2User)
\t\t\tif !data.Record.Verified() && (data.Record.Email() == "" || data.Record.Email() == data.OAuth2User.Email) {
\t\t\t\tdata.Record.SetVerified(true)
\t\t\t\tif err := txDao.SaveRecord(data.Record); err != nil {
\t\t\t\t\treturn err
\t\t\t\t}
\t\t\t}
\t\t}"""

new_block = """\t\t} else {
\t\t\tisLoggedAuthRecord := form.loggedAuthRecord != nil &&
\t\t\t\tform.loggedAuthRecord.Id == data.Record.Id &&
\t\t\t\tform.loggedAuthRecord.Collection().Id == data.Record.Collection().Id

\t\t\tneedSave := false

\t\t\t// update the existing auth record empty email if the data.OAuth2User has one
\t\t\t// (this is in case previously the auth record was created
\t\t\t// with an OAuth2 provider that didn't return an email address)
\t\t\tif data.Record.Email() == "" && data.OAuth2User.Email != "" {
\t\t\t\tdata.Record.SetEmail(data.OAuth2User.Email)
\t\t\t\tneedSave = true
\t\t\t}

\t\t\t// update the existing auth record verified state
\t\t\t// (only if the auth record doesn't have an email or the auth record email match with the one in data.OAuth2User)
\t\t\tif !data.Record.Verified() && (data.Record.Email() == "" || data.Record.Email() == data.OAuth2User.Email) {
\t\t\t\tif !isLoggedAuthRecord {
\t\t\t\t\t// reset password and rotate tokenKey to invalidate pre-registered unverified credentials and tokens
\t\t\t\t\tif err := data.Record.SetPassword(security.RandomString(30)); err != nil {
\t\t\t\t\t\treturn err
\t\t\t\t\t}
\t\t\t\t}
\t\t\t\tdata.Record.SetVerified(true)
\t\t\t\tneedSave = true
\t\t\t}

\t\t\tif needSave {
\t\t\t\tif err := txDao.SaveRecord(data.Record); err != nil {
\t\t\t\t\treturn err
\t\t\t\t}
\t\t\t}
\t\t}"""

if new_block in src:
    print("Already patched.")
    sys.exit(0)

if old_block not in src:
    raise SystemExit(f"Expected target block not found in {target}")

patched = src.replace(old_block, new_block, 1)
target.write_text(patched, encoding="utf-8")
print(f"Successfully patched {target}")
PY

cd /workspace/pocketbase
go test ./forms ./apis -run "^(TestUserOauth2LoginValidate|TestRecordAuthMethodsList|TestRecordAuthWithPassword|TestRecordAuthRefresh)$" -count=1
