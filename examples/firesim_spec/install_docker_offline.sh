#!/usr/bin/env bash
# Run as ubuntu on the F2 after transferring the official Docker static archive.
# This installs the daemon and CLI, with a local Unix socket only.
set -euo pipefail

archive=${1:-/home/ubuntu/chia-setup/docker-29.9.0.tgz}
test "$(uname -m)" = x86_64
command -v iptables >/dev/null
command -v ps >/dev/null
test -f "$archive"
if command -v dockerd >/dev/null; then
    echo 'Docker is already installed; refusing to replace it.' >&2
    exit 1
fi
if [ -e /etc/systemd/system/docker.service ]; then
    echo 'A Docker service already exists; inspect it before installing.' >&2
    exit 1
fi
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
tar --no-same-owner -xzf "$archive" -C "$work"
"$work/docker/dockerd" --version
sudo install -m 0755 "$work"/docker/* /usr/local/bin/
getent group docker >/dev/null || sudo groupadd docker
sudo usermod -aG docker ubuntu
sudo tee /etc/systemd/system/docker.service >/dev/null <<'UNIT'
[Unit]
Description=Docker Engine for Chia
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
ExecStart=/usr/local/bin/dockerd --host=unix:///var/run/docker.sock
Restart=on-failure
LimitNOFILE=infinity
TasksMax=infinity
Delegate=yes
KillMode=process

[Install]
WantedBy=multi-user.target
UNIT
sudo systemctl daemon-reload
sudo systemctl enable --now docker
sudo docker info --format 'Docker server: {{.ServerVersion}}'
echo 'Reconnect over SSH so ubuntu picks up membership in the docker group.'
