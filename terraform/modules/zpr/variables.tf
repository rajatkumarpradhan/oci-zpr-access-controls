variable "compartment_ocid" {
  type = string
}

variable "zpr_status" {
  type    = string
  default = "ENABLED"

  validation {
    condition     = contains(["ENABLED", "DISABLED"], var.zpr_status)
    error_message = "zpr_status must be ENABLED or DISABLED."
  }
}

variable "workload_compartment_ocids" {
  type        = list(string)
  description = "Compartments whose workloads are allowed to talk to each other under ZPR."
}

variable "alarm_email" {
  type    = string
  default = "ops@example.com"
}
