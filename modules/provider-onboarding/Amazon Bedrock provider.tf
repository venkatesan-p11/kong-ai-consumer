resource "konnect_ai_gateway_model_provider" "bedrock" {
  provider = konnect-beta

  for_each = local.bedrock

  gateway_id = var.ai_gateway_id

  bedrock = {
    name         = each.value.name
    display_name = each.value.display_name

    config = {
      auth = {
        aws = {
          access_key_id     = var.aws_access_key_id
          secret_access_key = var.aws_secret_access_key
        }
      }
    }
  }
}
