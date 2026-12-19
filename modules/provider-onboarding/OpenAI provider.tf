resource "konnect_ai_gateway_model_provider" "openai" {
  provider = konnect-beta

  for_each = local.openai

  gateway_id = var.ai_gateway_id

  openai = {
    name         = each.value.name
    display_name = each.value.display_name

    config = {
      auth = {
        headers = each.value.config.auth.headers
      }
    }
  }
}
