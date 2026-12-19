variable "gateway_id" { type = string }
variable "consumers" {
  type = map(object({
    name=string, display_name=string, custom_id=optional(string), type=string,
    labels=optional(map(string),{}), managed_by=optional(map(string),{}), policies=optional(list(string),[])
  }))
}
variable "groups" {
  type = map(object({
    name=string, display_name=string, labels=optional(map(string),{}),
    managed_by=optional(map(string),{}), policies=optional(list(string),[])
  }))
}
variable "memberships" {
  type = map(object({ consumer_key=string, group_key=optional(string), existing_group_id=optional(string) }))
}
