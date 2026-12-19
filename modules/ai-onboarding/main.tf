resource "konnect_ai_gateway_consumer" "consumer" {
  for_each=var.consumers
  gateway_id=var.gateway_id
  name=each.value.name
  display_name=each.value.display_name
  custom_id=each.value.custom_id
  type=each.value.type
  labels=each.value.labels
  managed_by=each.value.managed_by
  policies=each.value.policies
}
resource "konnect_ai_gateway_consumer_group" "group" {
  for_each=var.groups
  gateway_id=var.gateway_id
  name=each.value.name
  display_name=each.value.display_name
  labels=each.value.labels
  managed_by=each.value.managed_by
  policies=each.value.policies
}
resource "konnect_ai_gateway_consumer_group_member" "member" {
  for_each=var.memberships
  gateway_id=var.gateway_id
  consumer_id=konnect_ai_gateway_consumer.consumer[each.value.consumer_key].id
  consumer_group_id=each.value.existing_group_id != null ? each.value.existing_group_id : konnect_ai_gateway_consumer_group.group[each.value.group_key].id
}
