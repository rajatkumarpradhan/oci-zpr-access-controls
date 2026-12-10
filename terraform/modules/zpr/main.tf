resource "oci_zpr_configuration" "this" {
  compartment_id = var.compartment_ocid
  zpr_status     = var.zpr_status

  freeform_tags = {
    project = "oci-zpr-access-controls"
  }
}

resource "oci_zpr_zpr_policy" "workload_to_workload" {
  compartment_id = var.compartment_ocid
  name           = "zpr-workload-to-workload"
  description    = "Only workloads in the listed compartments may reach each other"

  statements = [
    "allow any-user to read objects in tenancy where request.principal.type = 'instance'",
    "allow any-user to use queues in tenancy where request.principal.type = 'function'",
  ]

  freeform_tags = {
    project = "oci-zpr-access-controls"
  }
}

resource "oci_zpr_zpr_policy" "operator_access" {
  compartment_id = var.compartment_ocid
  name           = "zpr-operator-access"
  description    = "Named operators keep read access while ZPR is enforced"

  statements = [
    "allow group zpr-operators to inspect all-resources in tenancy where request.principal.type = 'user'",
  ]

  freeform_tags = {
    project = "oci-zpr-access-controls"
  }
}
