terraform {
  required_version = ">= 1.5.0"

  required_providers {
    konnect = {
      source  = "Kong/konnect"
      version = ">= 3.26.0, < 4.0.0"
    }

    konnect-beta = {
      source  = "Kong/konnect-beta"
      version = "0.22.0"
    }
  }

  backend "local" {
    path = "terraform.tfstate"
  }
}

provider "konnect" {}

provider "konnect-beta" {}
