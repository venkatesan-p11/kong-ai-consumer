resource "konnect_ai_gateway_model_provider" "gemini" {
  provider = konnect-beta

  for_each = local.gemini

  gateway_id = var.ai_gateway_id

  gemini = {
    name         = each.value.name
    display_name = each.value.display_name

    config = {
      auth = {
        headers = each.value.config.auth.headers
      }
    }
  }
}
