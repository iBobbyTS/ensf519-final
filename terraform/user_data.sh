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

# The k3s installer downloads its binaries from GitHub, which occasionally
# fails; retry before letting cloud-init report an error.
for attempt in 1 2 3 4 5; do
  if curl -sfL https://get.k3s.io | INSTALL_K3S_EXEC="server --write-kubeconfig-mode 644" sh -; then
    ln -sf /usr/local/bin/k3s /usr/local/bin/kubectl
    exit 0
  fi
  echo "k3s install failed (attempt ${attempt}), retrying in 10s" >&2
  sleep 10
done

echo "k3s install failed after 5 attempts" >&2
exit 1
