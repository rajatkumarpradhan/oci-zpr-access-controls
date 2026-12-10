variable "tenancy_ocid" {
  type = string
}

variable "region" {
  type    = string
  default = "ap-mumbai-1"
}

variable "compartment_ocid" {
  type = string
}

variable "workload_compartment_ocids" {
  type = list(string)
}

variable "zpr_status" {
  type    = string
  default = "ENABLED"
}

variable "alarm_email" {
  type    = string
  default = "ops@example.com"
}
