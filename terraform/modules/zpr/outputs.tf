output "configuration_id" {
  value = oci_zpr_configuration.this.id
}

output "policy_ids" {
  value = [
    oci_zpr_zpr_policy.workload_to_workload.id,
    oci_zpr_zpr_policy.operator_access.id,
  ]
}

output "test_surface" {
  value = {
    status                = oci_zpr_configuration.this.zpr_status
    policy_count          = 2
    statements            = length(oci_zpr_zpr_policy.workload_to_workload.statements) + length(oci_zpr_zpr_policy.operator_access.statements)
    all_conditional       = alltrue([for s in concat(oci_zpr_zpr_policy.workload_to_workload.statements, oci_zpr_zpr_policy.operator_access.statements) : can(regex("where", s))])
    no_wildcard_manage    = alltrue([for s in concat(oci_zpr_zpr_policy.workload_to_workload.statements, oci_zpr_zpr_policy.operator_access.statements) : !can(regex("manage all-resources", s))])
    workload_compartments = length(var.workload_compartment_ocids)
  }
}
