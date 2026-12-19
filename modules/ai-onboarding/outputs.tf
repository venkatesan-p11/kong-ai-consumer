output "consumer_ids" { value={for k,v in konnect_ai_gateway_consumer.consumer:k=>v.id} }
output "group_ids" { value={for k,v in konnect_ai_gateway_consumer_group.group:k=>v.id} }
