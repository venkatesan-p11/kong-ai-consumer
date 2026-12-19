locals {
  openai = {
    for p in var.providers : p.name => p
    if p.type == "openai"
  }

  azure = {
    for p in var.providers : p.name => p
    if p.type == "azure"
  }

  bedrock = {
    for p in var.providers : p.name => p
    if p.type == "bedrock"
  }

  gemini = {
    for p in var.providers : p.name => p
    if p.type == "gemini"
  }
}
