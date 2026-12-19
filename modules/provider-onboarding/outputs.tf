output "openai_provider_ids" {
  value = {
    for name, provider in
    konnect_ai_gateway_model_provider.openai :
    name => provider.id
  }
}

output "azure_provider_ids" {
  value = {
    for name, provider in
    konnect_ai_gateway_model_provider.azure :
    name => provider.id
  }
}

output "bedrock_provider_ids" {
  value = {
    for name, provider in
    konnect_ai_gateway_model_provider.bedrock :
    name => provider.id
  }
}

output "gemini_provider_ids" {
  value = {
    for name, provider in
    konnect_ai_gateway_model_provider.gemini :
    name => provider.id
  }
}
