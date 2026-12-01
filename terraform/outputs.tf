output "instance_id" {
  description = "ID of the application server."
  value       = aws_instance.app_server.id
}

output "public_ip" {
  description = "Public IP of the application server, consumed by Ansible."
  value       = aws_instance.app_server.public_ip
}

output "ssh_private_key" {
  description = "Path to the private key generated for this server."
  value       = local_file.pipeline_key.filename
}
