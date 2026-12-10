# oci-zpr-access-controls

Terraform for **OCI Zero Trust Packet Routing (ZPR)**: the tenancy ZPR configuration plus the policies that decide which workloads may talk to each other, with a dependency-free Python auditor that checks a ZPR posture document for the mistakes that quietly turn zero trust off.

Code and local tests only. Nothing here is deployed.

## Deployment status

**Not deployed. No ZPR configuration or policy in this repository has been applied to any tenancy.**

- ZPR is a tenancy-level network control. Applying this changes how traffic flows for real workloads, so it was built and tested offline only.
- The Terraform is formatted, initialized with `-backend=false`, validated, and exercised with `terraform test` against a **mocked provider** (`mock_provider "oci"`). Mocked applies prove the wiring and the assertions, not that the real service accepts these values.
- The Python tests run offline on hand-written JSON. `zpr/sample_zpr_policy.json` is a **simulated** posture document, not an export from OCI.
- CI runs the same offline checks. Green CI means the code parses, formats, validates and passes its tests. It does not mean any policy exists.
- Turning ZPR on in a live tenancy can cut off traffic that used to flow freely. Plan a window and a rollback (set `zpr_status = "DISABLED"`) before applying it anywhere real.

## What it builds

```
terraform/
  modules/zpr/            oci_zpr_configuration + two oci_zpr_zpr_policy resources
  environments/dev/       wires the module, tfvars example, terraform test
zpr/
  policy_auditor.py       posture checker (stdlib only)
  sample_zpr_policy.json  simulated sample input
tests/
  test_policy_auditor.py
  test_hcl_hygiene.py
```

### Resources

| Resource | Purpose |
| --- | --- |
| `oci_zpr_configuration` | Tenancy-level switch, `zpr_status = ENABLED` by default with a validation guard so a typo cannot silently disable enforcement |
| `oci_zpr_zpr_policy` "workload-to-workload" | Lets instances read objects and functions use queues, each conditioned on `request.principal.type` |
| `oci_zpr_zpr_policy` "operator-access" | Keeps named operators on `inspect all-resources`, conditioned on `request.principal.type = 'user'` |

Every statement carries a `where` condition. That is the whole point of ZPR: the policy says which principal type may do what, and the condition is what makes it zero trust rather than another broad allow. `terraform/environments/dev/tests/architecture.tftest.hcl` asserts the conditions exist and that no statement grants `manage all-resources`.

`workload_compartment_ocids` is passed in for the compartments this posture covers. It is exposed on the output surface so a caller can see how many compartments are in scope.

## The auditor

```bash
python3 zpr/policy_auditor.py < zpr/sample_zpr_policy.json
```

It flags:

- `configuration.status` that is `DISABLED` or not one of `ENABLED`/`DISABLED`.
- `configuration.default_deny` that is not `true`.
- a policy with no statements, an empty statement, or no name.
- a statement with no `where` condition, or one granting `manage all-resources in tenancy`.
- duplicate policy names.
- an exemption with no reason or no `YYYY-MM-DD` expiry.

Output is `{"ok": ..., "verdict": "pass"|"fail", "findings": [...]}`. Exemptions are optional; when present they need an owner-visible reason and an expiry so they cannot become permanent.

## Tests

```bash
python3 -m unittest discover -s tests -v          # 26 tests
terraform fmt -check -recursive terraform
terraform -chdir=terraform/environments/dev init -backend=false
terraform -chdir=terraform/environments/dev validate
terraform -chdir=terraform/environments/dev test    # 2 runs, 6 assertions
```

- `test_policy_auditor.py` (19 tests): a clean document passes; each guardrail trips on a broken one; invalid JSON and non-object input are rejected; a missing exemption list is fine.
- `test_hcl_hygiene.py` (7 tests): no real-looking OCIDs or key material, no `terraform.tfvars` committed, module files present, module creates both resources, `zpr_status` defaults to `ENABLED`, every statement has a condition, the environment wires the module, the workflow exists.
- `tests/architecture.tftest.hcl`: applies against a mocked provider and asserts the status, two policies, three statements, all statements conditional, no `manage all-resources`, and that `DISABLED` passes through when asked for explicitly.

## Applying it for real (not done here)

1. Confirm ZPR is available in your region and that you understand it changes live traffic.
2. Fill `terraform.tfvars` from the example, listing every compartment the posture covers.
3. `terraform plan` first. Read the diff for traffic paths you rely on.
4. Apply in a change window with a rollback path (`zpr_status = "DISABLED"`).
5. Verify real workload traffic after apply. Until then, treat this as untested in a live tenancy.

## License

MIT.
