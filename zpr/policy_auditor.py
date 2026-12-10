"""ZPR posture auditor (dependency-free).

Audits a zero-trust posture document: the ZPR configuration state plus the
ZPR policies that allow traffic. Everything here is offline string and shape
checking; it does not call OCI.

Input shape:

  {"configuration": {"status": "ENABLED", "default_deny": true},
   "policies": [{"name": "instances-read-buckets",
                 "statements": ["allow any-user to read objects in tenancy where request.principal.type = 'instance'"]}],
   "exemptions": [{"resource": "ocid1.vcn...", "reason": "legacy peering", "expires": "2027-01-31"}]}

NOTE: the bundled sample is simulated, hand-written data, not an OCI export.
"""

import json
import re
import sys

VALID_STATUS = ("ENABLED", "DISABLED")
WHERE_RE = re.compile(r"\bwhere\b", re.I)
OVERBROAD_RE = re.compile(r"manage\s+all-resources\s+in\s+tenancy", re.I)
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def validate_configuration(config):
    """Return problems with the ZPR configuration block."""
    if not isinstance(config, dict):
        return ["configuration must be a JSON object"]
    problems = []
    status = config.get("status")
    if status not in VALID_STATUS:
        problems.append("configuration.status must be ENABLED or DISABLED")
    elif status != "ENABLED":
        problems.append("configuration.status is DISABLED: ZPR is not enforcing anything")
    if config.get("default_deny") is not True:
        problems.append("configuration.default_deny must be true for a deny-by-default posture")
    return problems


def validate_policy(policy):
    """Return problems with one ZPR policy."""
    if not isinstance(policy, dict):
        return ["every policy must be a JSON object"]
    name = policy.get("name")
    problems = []
    if not isinstance(name, str) or not name.strip():
        problems.append("policy is missing a name")
        name = "<unnamed>"
    statements = policy.get("statements")
    if not isinstance(statements, list) or not statements:
        problems.append("policy %r has no statements" % name)
        return problems
    for statement in statements:
        if not isinstance(statement, str) or not statement.strip():
            problems.append("policy %r has an empty statement" % name)
            continue
        if not WHERE_RE.search(statement):
            problems.append(
                "policy %r has a statement with no condition: %r"
                % (name, statement[:80])
            )
        if OVERBROAD_RE.search(statement):
            problems.append(
                "policy %r grants manage all-resources in tenancy" % name
            )
    return problems


def validate_policies(policies):
    """Return problems with the policy list, including duplicate names."""
    if not isinstance(policies, list) or not policies:
        return ["policies must be a non-empty JSON array"]
    problems = []
    seen = set()
    for policy in policies:
        problems.extend(validate_policy(policy))
        if isinstance(policy, dict):
            name = policy.get("name")
            if isinstance(name, str):
                if name in seen:
                    problems.append("duplicate policy name %r" % name)
                seen.add(name)
    return problems


def validate_exemptions(exemptions):
    """Return problems with the exemption list."""
    if exemptions is None:
        return []
    if not isinstance(exemptions, list):
        return ["exemptions must be a JSON array when present"]
    problems = []
    for item in exemptions:
        if not isinstance(item, dict):
            problems.append("every exemption must be a JSON object")
            continue
        label = item.get("resource", "<unnamed>")
        if not item.get("reason"):
            problems.append("exemption %r has no reason" % label)
        expires = item.get("expires")
        if not isinstance(expires, str) or not DATE_RE.match(expires):
            problems.append("exemption %r needs an expiry date (YYYY-MM-DD)" % label)
    return problems


def audit_document(doc):
    """Audit a parsed posture document and return a list of findings."""
    findings = []
    findings.extend(validate_configuration(doc.get("configuration", {})))
    findings.extend(validate_policies(doc.get("policies", [])))
    findings.extend(validate_exemptions(doc.get("exemptions")))
    return findings


def handle(raw):
    """Entry point: raw JSON document -> result dict."""
    try:
        doc = json.loads(raw)
    except (TypeError, ValueError):
        return {"ok": False, "error": "invalid JSON"}
    if not isinstance(doc, dict):
        return {"ok": False, "error": "document must be a JSON object"}
    findings = audit_document(doc)
    return {
        "ok": True,
        "verdict": "pass" if not findings else "fail",
        "findings": findings,
    }


if __name__ == "__main__":
    print(json.dumps(handle(sys.stdin.read()), indent=2, sort_keys=True))
