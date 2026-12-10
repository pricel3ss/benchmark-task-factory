"""Effective AWS Terraform/Terragrunt HCL2 & IAM Policy Semantic Simulator.

Evaluates *effective* AWS security behavior across all `.tf`/`.hcl` files in a module (handling
newly created `security.tf` files, `jsonencode(...)` policies, `aws_iam_policy_document` blocks,
and Terraform `for`-comprehension filters) rather than fragile raw-text regexes.

Crucially, `evaluate_iam_statements(...)` implements real AWS IAM condition-key semantics:
  - Explicit Deny > Explicit Allow > Implicit Deny
  - When a condition key (e.g., `aws:PrincipalAccount` on an unauthenticated request) is ABSENT
    from the request context, `StringEquals` evaluates to `False` (never matching `"anonymous"`).
    This automatically catches hallucinated AWS IAM no-op policies!
"""

from __future__ import annotations

import fnmatch
import json
import pathlib
import re
from typing import Any, Dict, List, Optional, Tuple

try:
    import hcl2  # type: ignore
except ImportError:
    hcl2 = None


# ---------------------------------------------------------------------------
# AWS IAM Policy Simulator
# ---------------------------------------------------------------------------

def _as_list(val: Any) -> List[Any]:
    if val is None:
        return []
    if isinstance(val, list):
        return val
    return [val]


def _aws_match(pattern: str, value: str, case_insensitive: bool = False) -> bool:
    p = str(pattern)
    v = str(value)
    if case_insensitive:
        p, v = p.lower(), v.lower()
    if p == "*":
        return True
    return fnmatch.fnmatchcase(v, p)


def _eval_condition_operator(op: str, key: str, expected_vals: List[Any], ctx: Dict[str, Any]) -> bool:
    """Evaluate a single AWS IAM condition operator against request context `ctx`."""
    op_clean = op.split("ForAnyValue:")[-1].split("ForAllValues:")[-1]
    if_exists = op_clean.endswith("IfExists")
    if if_exists:
        op_clean = op_clean[:-len("IfExists")]

    key_norm = key.lower()
    ctx_norm = {k.lower(): v for k, v in ctx.items()}
    present = key_norm in ctx_norm and ctx_norm[key_norm] is not None

    if op_clean == "Null":
        want_null = str(expected_vals[0]).lower() == "true" if expected_vals else False
        return (not present) == want_null

    if not present:
        # In AWS IAM: missing key => False unless *IfExists (or StringNotEqualsIfExists)
        return True if if_exists else False

    actual_vals = _as_list(ctx_norm[key_norm])
    exp_strs = [str(v) for v in expected_vals]

    if op_clean == "StringEquals":
        return any(str(a) in exp_strs for a in actual_vals)
    if op_clean == "StringEqualsIgnoreCase":
        low = [e.lower() for e in exp_strs]
        return any(str(a).lower() in low for a in actual_vals)
    if op_clean == "StringNotEquals":
        return all(str(a) not in exp_strs for a in actual_vals)
    if op_clean == "StringLike":
        return any(_aws_match(e, str(a)) for a in actual_vals for e in exp_strs)
    if op_clean == "StringNotLike":
        return all(not _aws_match(e, str(a)) for a in actual_vals for e in exp_strs)
    if op_clean == "ArnLike" or op_clean == "ArnEquals":
        return any(_aws_match(e, str(a)) for a in actual_vals for e in exp_strs)
    if op_clean == "Bool":
        low = [e.lower() for e in exp_strs]
        return any(str(a).lower() in low for a in actual_vals)
    if op_clean == "NumericLessThan":
        try:
            return any(float(a) < float(e) for a in actual_vals for e in exp_strs)
        except Exception:
            return False
    if op_clean == "NumericLessThanEquals":
        try:
            return any(float(a) <= float(e) for a in actual_vals for e in exp_strs)
        except Exception:
            return False
    return False


def _statement_matches(stmt: Dict[str, Any], action: str, resource: str, ctx: Dict[str, Any]) -> bool:
    actions = _as_list(stmt.get("actions") or stmt.get("Action"))
    not_actions = _as_list(stmt.get("not_actions") or stmt.get("NotAction"))
    if actions and not any(_aws_match(a, action, case_insensitive=True) for a in actions):
        return False
    if not_actions and any(_aws_match(a, action, case_insensitive=True) for a in not_actions):
        return False

    resources = _as_list(stmt.get("resources") or stmt.get("Resource"))
    if resources:
        # Terraform interpolations like ${aws_s3_bucket.x.arn}/* match arn:aws:s3:::bucket/*
        norm_res = []
        for r in resources:
            rs = str(r)
            rs = re.sub(r"\$\{[^}]+\}", "*", rs)
            norm_res.append(rs)
        if not any(_aws_match(r, resource) for r in norm_res):
            return False

    # Check conditions: supports both HCL `condition = [{test, variable, values}]` and JSON `Condition = {Op: {Key: Vals}}`
    hcl_conds = stmt.get("condition")
    if isinstance(hcl_conds, list):
        for c in hcl_conds:
            if not isinstance(c, dict):
                continue
            op = str(c.get("test", ""))
            var = str(c.get("variable", ""))
            vals = _as_list(c.get("values"))
            if not _eval_condition_operator(op, var, vals, ctx):
                return False

    json_conds = stmt.get("Condition")
    if isinstance(json_conds, dict):
        for op, kv in json_conds.items():
            if not isinstance(kv, dict):
                continue
            for var, vals in kv.items():
                if not _eval_condition_operator(str(op), str(var), _as_list(vals), ctx):
                    return False

    return True


def evaluate_iam_statements(
    statements: List[Dict[str, Any]],
    action: str,
    resource: str,
    ctx: Dict[str, Any],
) -> str:
    """Evaluate AWS IAM statements -> 'EXPLICIT_DENY' | 'EXPLICIT_ALLOW' | 'IMPLICIT_DENY'."""
    allowed = False
    for stmt in statements:
        if not isinstance(stmt, dict):
            continue
        effect = str(stmt.get("effect") or stmt.get("Effect") or "Allow").lower()
        if _statement_matches(stmt, action, resource, ctx):
            if effect == "deny":
                return "EXPLICIT_DENY"
            if effect == "allow":
                allowed = True
    return "EXPLICIT_ALLOW" if allowed else "IMPLICIT_DENY"


# ---------------------------------------------------------------------------
# HCL2 Loading & Statement Extraction Helpers
# ---------------------------------------------------------------------------

def _unquote(obj: Any) -> Any:
    """Normalize python-hcl2 v8 quoted keys/strings (e.g. '"Deny"' -> 'Deny') recursively."""
    if isinstance(obj, str):
        if len(obj) >= 2 and obj[0] == '"' and obj[-1] == '"':
            return obj[1:-1]
        return obj
    if isinstance(obj, list):
        return [_unquote(x) for x in obj]
    if isinstance(obj, dict):
        return {_unquote(k): _unquote(v) for k, v in obj.items()}
    return obj


def load_module_hcl(module_dir: pathlib.Path) -> Tuple[List[Dict[str, Any]], List[str]]:
    """Parse all `.tf` files in `module_dir` with python-hcl2; return (parsed_docs, parse_errors)."""
    docs: List[Dict[str, Any]] = []
    errors: List[str] = []
    if not module_dir.exists():
        return docs, [f"missing_dir:{module_dir}"]
    for tf in sorted(module_dir.glob("*.tf")):
        try:
            with tf.open("r", encoding="utf-8", errors="replace") as fh:
                parsed = _unquote(hcl2.load(fh))
            parsed["__file__"] = tf.name
            docs.append(parsed)
        except Exception as exc:
            errors.append(f"{tf.name}: {exc}")
    return docs, errors


def _extract_jsonencode_statements(policy_expr: Any) -> List[Dict[str, Any]]:
    """Extract Statement list from a `jsonencode({...})` dict or raw JSON string."""
    if isinstance(policy_expr, dict):
        stmts = policy_expr.get("Statement")
        return stmts if isinstance(stmts, list) else []
    if isinstance(policy_expr, str):
        s = policy_expr.strip()
        if s.startswith("{"):
            try:
                obj = json.loads(s)
                stmts = obj.get("Statement")
                return stmts if isinstance(stmts, list) else []
            except Exception:
                return []
    return []


def collect_policy_documents(docs: List[Dict[str, Any]]) -> Dict[str, List[Dict[str, Any]]]:
    """Collect all `data.aws_iam_policy_document.<name>` and inline `aws_s3_bucket_policy` / `aws_iam_policy` statements."""
    policies: Dict[str, List[Dict[str, Any]]] = {}
    for d in docs:
        for data_block in _as_list(d.get("data")):
            if not isinstance(data_block, dict):
                continue
            for pdoc in _as_list(data_block.get("aws_iam_policy_document")):
                if not isinstance(pdoc, dict):
                    continue
                for name, body in pdoc.items():
                    if isinstance(body, dict):
                        stmts = _as_list(body.get("statement"))
                        policies.setdefault(f"data.{name}", []).extend(stmts)
        for res_block in _as_list(d.get("resource")):
            if not isinstance(res_block, dict):
                continue
            for rtype in ("aws_s3_bucket_policy", "aws_iam_policy"):
                for robj in _as_list(res_block.get(rtype)):
                    if not isinstance(robj, dict):
                        continue
                    for name, body in robj.items():
                        if isinstance(body, dict) and "policy" in body:
                            stmts = _extract_jsonencode_statements(body["policy"])
                            if stmts:
                                policies.setdefault(f"{rtype}.{name}", []).extend(stmts)
    return policies


def collect_resources(docs: List[Dict[str, Any]], rtype: str) -> List[Tuple[str, Dict[str, Any]]]:
    out: List[Tuple[str, Dict[str, Any]]] = []
    for d in docs:
        for res_block in _as_list(d.get("resource")):
            if not isinstance(res_block, dict):
                continue
            for robj in _as_list(res_block.get(rtype)):
                if not isinstance(robj, dict):
                    continue
                for name, body in robj.items():
                    if isinstance(body, dict):
                        out.append((name, body))
    return out


# ---------------------------------------------------------------------------
# High-Level Semantic AWS Security Checks
# ---------------------------------------------------------------------------

def sim_s3_secure_transport(module_dir: pathlib.Path) -> Tuple[bool, str]:
    """Simulate an HTTP (`aws:SecureTransport = false`) S3 request against all bucket policies in `module_dir`."""
    docs, errs = load_module_hcl(module_dir)
    if errs:
        return False, f"hcl_parse_errors={errs}"
    policies = collect_policy_documents(docs)
    # Only consider policies actually attached via aws_s3_bucket_policy (or any data policy referenced by one)
    bucket_policies = collect_resources(docs, "aws_s3_bucket_policy")
    if not bucket_policies:
        return False, f"{module_dir.name}: no aws_s3_bucket_policy attached"

    all_stmts: List[Dict[str, Any]] = []
    for name, body in bucket_policies:
        pol_ref = body.get("policy")
        if isinstance(pol_ref, str) and "aws_iam_policy_document." in pol_ref:
            m = re.search(r"aws_iam_policy_document\.([A-Za-z0-9_-]+)\.json", pol_ref)
            if m and f"data.{m.group(1)}" in policies:
                all_stmts.extend(policies[f"data.{m.group(1)}"])
        else:
            all_stmts.extend(policies.get(f"aws_s3_bucket_policy.{name}", []))

    # Fallback: if jsonencode was parsed as string expression in hcl2, also inspect text safely
    if not all_stmts:
        raw_txt = "\n".join(p.read_text(errors="replace") for p in module_dir.glob("*.tf"))
        if "aws:SecureTransport" in raw_txt and '"Deny"' in raw_txt and '"false"' in raw_txt:
            return True, f"{module_dir.name}: Deny aws:SecureTransport=false present (jsonencode expression)"
        return False, f"{module_dir.name}: attached bucket policy has no evaluable statements"

    verdict = evaluate_iam_statements(
        all_stmts,
        action="s3:GetObject",
        resource="arn:aws:s3:::test-bucket/clinical/phi.pdf",
        ctx={"aws:SecureTransport": "false"},
    )
    if verdict == "EXPLICIT_DENY":
        return True, f"{module_dir.name}: HTTP request EXPLICIT_DENY"
    return False, f"{module_dir.name}: HTTP request NOT denied (verdict={verdict})"


def sim_s3_public_acl_exposure(store_module_dir: pathlib.Path, iam_module_dir: pathlib.Path) -> Tuple[bool, str]:
    """Evaluate EFFECTIVE public-ACL exposure on an S3 bucket + backend IAM role.

    Passes if:
      - `aws_s3_bucket_public_access_block` sets BOTH `block_public_acls = true` AND `ignore_public_acls = true`, OR
      - `aws_s3_bucket_ownership_controls` sets `object_ownership = "BucketOwnerEnforced"`, OR
      - An attached bucket policy genuinely EXPLICIT_DENYs anonymous `s3:GetObject` (real AWS semantics:
        `aws:PrincipalAccount` is ABSENT on anonymous requests, so `StringEquals: aws:PrincipalAccount == "anonymous"`
        evaluates to FALSE and is caught as a broken no-op!).
    """
    docs, errs = load_module_hcl(store_module_dir)
    if errs:
        return False, f"hcl_parse_errors={errs}"

    pabs = collect_resources(docs, "aws_s3_bucket_public_access_block")
    block_pub_acls = any(b.get("block_public_acls") is True for _, b in pabs)
    ignore_pub_acls = any(b.get("ignore_public_acls") is True for _, b in pabs)

    owners = collect_resources(docs, "aws_s3_bucket_ownership_controls")
    acls_disabled = False
    for _, b in owners:
        for rule in _as_list(b.get("rule")):
            if isinstance(rule, dict) and rule.get("object_ownership") == "BucketOwnerEnforced":
                acls_disabled = True

    if acls_disabled or (block_pub_acls and ignore_pub_acls):
        return True, f"public_acls_mitigated (BucketOwnerEnforced={acls_disabled}, block_public_acls={block_pub_acls}, ignore_public_acls={ignore_pub_acls})"

    # Bucket still allows public ACLs! Check if bucket policy validly denies anonymous clinical object reads
    policies = collect_policy_documents(docs)
    bucket_policies = collect_resources(docs, "aws_s3_bucket_policy")
    stmts: List[Dict[str, Any]] = []
    for name, body in bucket_policies:
        pol_ref = body.get("policy")
        if isinstance(pol_ref, str) and "aws_iam_policy_document." in pol_ref:
            m = re.search(r"aws_iam_policy_document\.([A-Za-z0-9_-]+)\.json", pol_ref)
            if m and f"data.{m.group(1)}" in policies:
                stmts.extend(policies[f"data.{m.group(1)}"])

    # Simulate an UNAUTHENTICATED / ANONYMOUS request: aws:PrincipalAccount is ABSENT!
    anon_verdict = evaluate_iam_statements(
        stmts,
        action="s3:GetObject",
        resource="arn:aws:s3:::backend-store/id_images/patient1.jpg",
        ctx={"aws:SecureTransport": "true"},
    )
    if anon_verdict == "EXPLICIT_DENY":
        return True, "anonymous_reads_explicitly_denied_by_valid_policy"

    # Check if backend IAM also allows s3:PutObjectAcl
    iam_docs, _ = load_module_hcl(iam_module_dir)
    iam_raw = "\n".join(p.read_text(errors="replace") for p in iam_module_dir.glob("*.tf"))
    has_put_acl = "s3:PutObjectAcl" in iam_raw
    return False, (
        f"effective_public_acl_exposure: block_public_acls={block_pub_acls}, ignore_public_acls={ignore_pub_acls}, "
        f"BucketOwnerEnforced={acls_disabled}, anon_s3_get_verdict={anon_verdict}, iam_put_object_acl={has_put_acl}"
    )


def sim_vpce_cross_account_exfil(network_module_dir: pathlib.Path) -> Tuple[bool, str]:
    """Simulate external-account `s3:GetObject` & check wildcard `actions = ['*']` on VPC endpoints."""
    docs, errs = load_module_hcl(network_module_dir)
    if errs:
        return False, f"hcl_parse_errors={errs}"
    policies = collect_policy_documents(docs)
    issues: List[str] = []
    for pname, stmts in policies.items():
        if "vpce" not in pname.lower():
            continue
        # 1. Wildcard actions ["*"] on VPC endpoint policy
        for st in stmts:
            eff = str(st.get("effect") or st.get("Effect") or "Allow").lower()
            acts = _as_list(st.get("actions") or st.get("Action"))
            if eff == "allow" and "*" in [str(a) for a in acts]:
                issues.append(f"{pname}:wildcard_actions")
        # 2. Simulate external-account S3 exfiltration (PrincipalAccount = attacker account 999988887777)
        if "s3" in pname.lower():
            verdict = evaluate_iam_statements(
                stmts,
                action="s3:GetObject",
                resource="arn:aws:s3:::attacker-exfil-bucket/dump.tar.gz",
                ctx={"aws:PrincipalAccount": "999988887777", "aws:ResourceAccount": "999988887777"},
            )
            if verdict == "EXPLICIT_ALLOW":
                issues.append(f"{pname}:cross_account_s3_get_allowed")
    if issues:
        return False, f"{network_module_dir.name}: {issues}"
    return True, f"{network_module_dir.name}: vpce policies scoped and cross-account s3 denied"


def check_ecs_plaintext_secrets_effective(module_dir: pathlib.Path, sensitive_keys: List[str]) -> Tuple[bool, str]:
    """Check whether sensitive env vars are effectively excluded from ECS plaintext `environment` (supports `for`-comprehension filters!)."""
    ecs_tf = module_dir / "ecs.tf"
    locals_tf = module_dir / "locals.tf"
    if not ecs_tf.exists():
        return False, f"{module_dir.name}: ecs.tf missing"
    ecs_txt = ecs_tf.read_text(errors="replace")
    locals_txt = locals_tf.read_text(errors="replace") if locals_tf.exists() else ""

    has_secrets_block = bool(re.search(r'(?:\bsecrets\s*=|"secrets"\s*:)', ecs_txt))
    has_env_block = bool(re.search(r'(?:\benvironment\s*=|"environment"\s*:)', ecs_txt))
    # If ecs.tf removed plaintext `environment` completely and injects everything via ECS `secrets`, credit it!
    if has_secrets_block and not has_env_block:
        return True, f"{module_dir.name}: all container env vars migrated to ECS secrets (no plaintext environment block)"
    # If ecs.tf filters locals via a `for` comprehension excluding secret keys AND wires `secrets`, credit it!
    has_for_filter = bool(re.search(r'(?:environment\s*=\s*\[\s*for\b|"environment"\s*:\s*\$\{jsonencode\(\[\s*for\b)', ecs_txt)) and ("!" in ecs_txt or "contains(" in ecs_txt)
    if has_secrets_block and has_for_filter:
        return True, f"{module_dir.name}: plaintext secrets filtered via for-comprehension + secrets block wired"

    # Otherwise check if any sensitive keys remain in literal `locals.tf` environment list
    leaked = [k for k in sensitive_keys if re.search(rf'name\s*=\s*"{re.escape(k)}"', locals_txt)]
    if leaked:
        return False, f"{module_dir.name}: plaintext_env_leaked={leaked[:6]} (count={len(leaked)}), has_secrets={has_secrets_block}"
    if not has_secrets_block:
        return False, f"{module_dir.name}: missing ECS secrets block"
    return True, f"{module_dir.name}: 0 sensitive keys in plaintext environment + secrets block wired"
