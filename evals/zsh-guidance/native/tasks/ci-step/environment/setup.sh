#!/bin/bash
set -euo pipefail
for name in make artifact-upload; do
  ln -sf capture.py "/opt/command-stubs/$name"
  ln -sf /opt/command-stubs/capture.py "/usr/local/bin/$name"
done
