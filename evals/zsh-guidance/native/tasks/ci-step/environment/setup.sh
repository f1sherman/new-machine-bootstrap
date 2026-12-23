#!/bin/bash
set -euo pipefail
apt-get update
apt-get install -y --no-install-recommends python3-yaml
rm -rf /var/lib/apt/lists/*
for name in make artifact-upload; do
  ln -sf capture.py "/opt/command-stubs/$name"
  ln -sf /opt/command-stubs/capture.py "/usr/local/bin/$name"
done
