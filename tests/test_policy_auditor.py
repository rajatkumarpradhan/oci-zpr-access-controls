import json
import unittest

from zpr import policy_auditor as auditor

GOOD = {
    "configuration": {"status": "ENABLED", "default_deny": True},
    "policies": [
        {"name": "instances-read-buckets",
         "statements": ["allow any-user to read objects in tenancy where request.principal.type = 'instance'"]}
    ],
    "exemptions": [
        {"resource": "legacy-peering-vcn", "reason": "migration", "expires": "2027-01-31"}
    ],
}


def good():
    return json.loads(json.dumps(GOOD))


class TestHandle(unittest.TestCase):
    def test_invalid_json(self):
        self.assertEqual(auditor.handle("{nope")["error"], "invalid JSON")

    def test_non_object(self):
        self.assertEqual(auditor.handle("[]")["error"], "document must be a JSON object")

    def test_good_passes(self):
        out = auditor.handle(json.dumps(GOOD))
        self.assertTrue(out["ok"])
        self.assertEqual(out["verdict"], "pass")
        self.assertEqual(out["findings"], [])


class TestConfiguration(unittest.TestCase):
    def test_disabled(self):
        doc = good()
        doc["configuration"]["status"] = "DISABLED"
        self.assertTrue(any("DISABLED" in f for f in auditor.audit_document(doc)))

    def test_unknown_status(self):
        doc = good()
        doc["configuration"]["status"] = "PAUSED"
        self.assertTrue(any("ENABLED or DISABLED" in f for f in auditor.audit_document(doc)))

    def test_default_deny_false(self):
        doc = good()
        doc["configuration"]["default_deny"] = False
        self.assertTrue(any("default_deny" in f for f in auditor.audit_document(doc)))


class TestPolicies(unittest.TestCase):
    def test_no_policies(self):
        doc = good()
        doc["policies"] = []
        self.assertIn("policies must be a non-empty JSON array", auditor.audit_document(doc))

    def test_policy_without_statements(self):
        doc = good()
        doc["policies"][0]["statements"] = []
        self.assertTrue(any("no statements" in f for f in auditor.audit_document(doc)))

    def test_statement_without_condition(self):
        doc = good()
        doc["policies"][0]["statements"] = ["allow any-user to read objects in tenancy"]
        self.assertTrue(any("no condition" in f for f in auditor.audit_document(doc)))

    def test_overbroad_statement(self):
        doc = good()
        doc["policies"][0]["statements"] = [
            "allow any-user to manage all-resources in tenancy where request.principal.type = 'instance'"
        ]
        self.assertTrue(any("all-resources" in f for f in auditor.audit_document(doc)))

    def test_duplicate_names(self):
        doc = good()
        doc["policies"].append(json.loads(json.dumps(doc["policies"][0])))
        self.assertTrue(any("duplicate policy name" in f for f in auditor.audit_document(doc)))

    def test_unnamed_policy(self):
        doc = good()
        del doc["policies"][0]["name"]
        self.assertTrue(any("missing a name" in f for f in auditor.audit_document(doc)))

    def test_empty_statement(self):
        doc = good()
        doc["policies"][0]["statements"] = ["  "]
        self.assertTrue(any("empty statement" in f for f in auditor.audit_document(doc)))


class TestExemptions(unittest.TestCase):
    def test_missing_reason(self):
        doc = good()
        del doc["exemptions"][0]["reason"]
        self.assertTrue(any("no reason" in f for f in auditor.audit_document(doc)))

    def test_missing_expiry(self):
        doc = good()
        doc["exemptions"][0]["expires"] = "next quarter"
        self.assertTrue(any("expiry date" in f for f in auditor.audit_document(doc)))

    def test_not_a_list(self):
        doc = good()
        doc["exemptions"] = {"resource": "x"}
        self.assertTrue(any("exemptions must be a JSON array" in f for f in auditor.audit_document(doc)))

    def test_absent_is_fine(self):
        doc = good()
        del doc["exemptions"]
        self.assertEqual(auditor.audit_document(doc), [])


if __name__ == "__main__":
    unittest.main()
