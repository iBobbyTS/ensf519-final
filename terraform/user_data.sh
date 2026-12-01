#!/bin/bash
# Bootstraps the application server: Docker for container execution and a
# single-node Kubernetes cluster (k3s) for orchestration. Ansible takes over
# once cloud-init finishes.
set -euxo pipefail
export DEBIAN_FRONTEND=noninteractive

apt-get update -y
apt-get install -y docker.io curl ca-certificates

systemctl enable --now docker
usermod -aG docker ubuntu

# Single-node Kubernetes, NodePort exposed on the host interface.
curl -sfL https://get.k3s.io | INSTALL_K3S_EXEC="server --write-kubeconfig-mode 644" sh -
ln -sf /usr/local/bin/k3s /usr/local/bin/kubectl
