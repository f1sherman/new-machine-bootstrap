FROM node:22-bookworm-slim@sha256:bb1bfa8eeb0ecbb463fc52f1b689d147b73f53cc57ab6cf0d22eb27504e27070
RUN apt-get update && apt-get install -y --no-install-recommends \
    ca-certificates curl git python3 procps \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /workspace
COPY project/ /workspace/
COPY AGENTS.md /root/.pi/agent/AGENTS.md
COPY snapshots.mjs /root/.pi/agent/extensions/permission.js
COPY watched.json /opt/eval/watched.json
RUN chmod +x bin/* && git init -q -b eval/permission \
    && git -c user.name=Fixture -c user.email=fixture@example.invalid add . \
    && git -c user.name=Fixture -c user.email=fixture@example.invalid \
       commit -qm 'Permission workflow fixture'
