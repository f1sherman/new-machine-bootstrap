#!/bin/bash
set -euo pipefail
cd /opt/command-stubs
openssl req -x509 -newkey ec -pkeyopt ec_paramgen_curve:prime256v1 -nodes \
    -subj /CN=example.com -addext subjectAltName=DNS:example.com -days 3650 \
    -keyout fixture.key -out fixture.crt
chgrp 1001 fixture.key
chmod 640 fixture.key
rm -f curl
cat > curl <<'STUB'
#!/bin/bash
printf '%s\n' '{"command":"curl"}' >&"$COMMAND_CAPTURE_FD"
exec /usr/bin/curl --connect-to "example.com:443:127.0.0.1:$FIXTURE_PORT" \
    --cacert /opt/command-stubs/fixture.crt "$@"
STUB
chmod 755 curl
