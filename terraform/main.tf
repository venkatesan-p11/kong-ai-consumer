module "ai_onboarding" {
  source="../modules/ai-onboarding"
  gateway_id=var.gateway_id
  consumers=var.consumers
  groups=var.groups
  memberships=var.memberships
}
