module "zpr" {
  source = "../../modules/zpr"

  compartment_ocid           = var.compartment_ocid
  zpr_status                 = var.zpr_status
  workload_compartment_ocids = var.workload_compartment_ocids
  alarm_email                = var.alarm_email
}
