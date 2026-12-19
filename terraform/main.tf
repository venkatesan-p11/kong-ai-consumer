# Module 1: Consumer Onboarding

module "ai_onboarding" {
  source = "../modules/ai-onboarding"

  gateway_id  = var.gateway_id
  consumers   = var.consumers
  groups      = var.groups
  memberships = var.memberships
}


# Module 2: AI Provider Onboarding

locals {
  provider_contract = jsondecode(
    file("${path.module}/providers.json")
  )
}

module "provider_onboarding" {
  source = "../modules/provider-onboarding"

  gateway_id = var.gateway_id
  providers  = local.provider_contract.providers
}
