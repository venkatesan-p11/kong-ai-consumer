variable "gateway_id" {
  type = string
}

variable "consumers" {
  type = map(object({
    name         = string
    display_name = string
    custom_id    = optional(string)
    type         = string
    labels       = optional(map(string), {})
    managed_by   = optional(map(string), {})
    policies     = optional(list(string), [])
  }))
}

variable "groups" {
  type = map(object({
    name         = string
    display_name = string
    labels       = optional(map(string), {})
    managed_by   = optional(map(string), {})
    policies     = optional(list(string), [])
  }))
}

variable "memberships" {
  type = map(object({
    consumer_key      = string
    group_key         = optional(string)
    existing_group_id = optional(string)
  }))
}

resource "konnect_ai_gateway_consumer" "consumer" {
  for_each = var.consumers

  gateway_id   = var.gateway_id
  name         = each.value.name
  display_name = each.value.display_name
  custom_id    = each.value.custom_id
  type         = each.value.type

  labels     = each.value.labels
  managed_by = each.value.managed_by
  policies   = each.value.policies
}

resource "konnect_ai_gateway_consumer_group" "group" {
  for_each = var.groups

  gateway_id   = var.gateway_id
  name         = each.value.name
  display_name = each.value.display_name

  labels     = each.value.labels
  managed_by = each.value.managed_by
  policies   = each.value.policies
}

resource "konnect_ai_gateway_consumer_group_member" "member" {
  for_each = var.memberships

  gateway_id = var.gateway_id

  consumer_id = (
    konnect_ai_gateway_consumer.consumer[
      each.value.consumer_key
    ].id
  )

  consumer_group_id = (
    each.value.existing_group_id != null
    ? each.value.existing_group_id
    : konnect_ai_gateway_consumer_group.group[
        each.value.group_key
      ].id
  )
}

output "consumer_ids" {
  value = {
    for k, v in konnect_ai_gateway_consumer.consumer : k => v.id
  }
}

output "group_ids" {
  value = {
    for k, v in konnect_ai_gateway_consumer_group.group : k => v.id
  }
}
