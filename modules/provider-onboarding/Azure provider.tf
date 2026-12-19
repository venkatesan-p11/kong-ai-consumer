resource "konnect_ai_gateway_model_provider" "azure" {
  provider = konnect-beta

  for_each = local.azure

  gateway_id = var.ai_gateway_id

  azure = {
    name         = each.value.name
    display_name = each.value.display_name

    config = {
      auth = {
        headers = each.value.config.auth.headers
      }
    }
  }
}
