mock_provider "oci" {}

variables {
  tenancy_ocid               = "ocid1.tenancy.oc1..tftestplaceholder"
  compartment_ocid           = "ocid1.compartment.oc1..tftestplaceholder"
  workload_compartment_ocids = ["ocid1.compartment.oc1..tftestplaceholder"]
}

run "zpr_is_enforced" {
  command = apply

  assert {
    condition     = output.zpr_surface.status == "ENABLED"
    error_message = "ZPR must be ENABLED, otherwise nothing is enforced."
  }

  assert {
    condition     = output.zpr_surface.policy_count == 2
    error_message = "Expect one workload policy and one operator policy."
  }

  assert {
    condition     = output.zpr_surface.statements == 3
    error_message = "Expected three statements across the two policies."
  }

  assert {
    condition     = output.zpr_surface.all_conditional
    error_message = "Every ZPR statement needs a where condition."
  }

  assert {
    condition     = output.zpr_surface.no_wildcard_manage
    error_message = "No statement may grant manage all-resources."
  }
}

run "zpr_can_be_turned_off_explicitly" {
  command = apply

  variables {
    zpr_status = "DISABLED"
  }

  assert {
    condition     = output.zpr_surface.status == "DISABLED"
    error_message = "zpr_status should pass through to the configuration."
  }
}
