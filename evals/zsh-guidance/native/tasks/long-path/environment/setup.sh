#!/bin/bash
set -euo pipefail
ln -s /opt/command-stubs/capture.py /opt/cat
rm /opt/command-stubs/cat
cat > /opt/command-stubs/cat <<'STUB'
#!/bin/sh
/opt/cat "$@" >/dev/null
printf 'environment: production\n'
STUB
chmod 755 /opt/command-stubs/cat
