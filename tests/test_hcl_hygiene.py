import os
import re
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODULE = os.path.join(ROOT, "terraform", "modules", "zpr")
ENV = os.path.join(ROOT, "terraform", "environments", "dev")

OCID_RE = re.compile(r"ocid1\.[a-z0-9]+\.oc1\.[a-z0-9-]+\.[a-z0-9]{20,}", re.I)
KEY_RE = re.compile(r"BEGIN (RSA |EC )?PRIVATE KEY-----\n[A-Za-z0-9+/=]{40,}")


def tf_files():
    for base in (MODULE, ENV):
        for dirpath, _dirs, files in os.walk(base):
            for name in files:
                if name.endswith(".tf"):
                    yield os.path.join(dirpath, name)


class TestNoSecrets(unittest.TestCase):
    def test_no_real_ocids_committed(self):
        for path in tf_files():
            with open(path) as fh:
                body = fh.read()
            self.assertEqual(OCID_RE.findall(body), [], "%s has a real-looking OCID" % path)

    def test_no_key_material(self):
        for path in tf_files():
            with open(path) as fh:
                self.assertIsNone(KEY_RE.search(fh.read()), "%s has key material" % path)

    def test_tfvars_not_committed(self):
        self.assertFalse(os.path.exists(os.path.join(ENV, "terraform.tfvars")))


class TestStructure(unittest.TestCase):
    def test_module_files(self):
        for name in ("versions.tf", "variables.tf", "main.tf", "outputs.tf"):
            self.assertTrue(os.path.exists(os.path.join(MODULE, name)), name)

    def test_module_creates_configuration_and_policy(self):
        with open(os.path.join(MODULE, "main.tf")) as fh:
            body = fh.read()
        self.assertIn("oci_zpr_configuration", body)
        self.assertIn("oci_zpr_zpr_policy", body)

    def test_configuration_is_enabled_by_default(self):
        with open(os.path.join(MODULE, "variables.tf")) as fh:
            body = fh.read()
        self.assertRegex(body, r'variable "zpr_status"[\s\S]*?default\s*=\s*"ENABLED"')

    def test_policy_statements_are_conditional(self):
        with open(os.path.join(MODULE, "main.tf")) as fh:
            body = fh.read()
        statements = re.findall(r'"(allow [^"]+)"', body)
        self.assertTrue(statements, "no statements found")
        for statement in statements:
            self.assertIn("where", statement, statement)

    def test_environment_wires_module(self):
        with open(os.path.join(ENV, "main.tf")) as fh:
            self.assertIn('source = "../../modules/zpr"', fh.read())

    def test_workflow_exists(self):
        self.assertTrue(os.path.exists(os.path.join(ROOT, ".github", "workflows", "ci.yml")))
