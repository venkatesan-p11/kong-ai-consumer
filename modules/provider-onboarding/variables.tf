variable "ai_gateway_id" {
  description = "Existing Kong AI Gateway ID"
  type        = string
}

variable "providers" {
  description = "AI provider configurations from providers.json"

  type = list(object({
    display_name = string
    name         = string
    type         = string

    config = object({
      auth = object({
        type = string

        headers = optional(list(object({
          name  = string
          value = string
        })), [])
      })
    })
  }))

  validation {
    condition = alltrue([
      for p in var.providers :
      contains(
        ["openai", "azure", "bedrock", "gemini"],
        p.type
      )
    ])

    error_message = "Supported types: openai, azure, bedrock, gemini."
  }
}
