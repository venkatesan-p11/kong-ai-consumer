variable "environment" {
  type    = string
  default = "dev"
}

locals {
  onboarding = jsondecode(
    file("${path.module}/../environments/${var.environment}/onboarding.json")
  )
}

# Module 1: Consumer Onboarding
module "ai_onboarding" {
  source = "../modules/ai-onboarding"

  gateway_id  = local.onboarding.gateway_id
  consumers   = try(local.onboarding.consumers, {})
  groups      = try(local.onboarding.groups, {})
  memberships = try(local.onboarding.memberships, {})
}

# Module 2: AI Provider Onboarding
module "provider_onboarding" {
  source = "../modules/provider-onboarding"

  providers = {
    konnect-beta = konnect-beta
  }

  gateway_id      = local.onboarding.gateway_id
  model_providers = try(local.onboarding.providers, [])
}
