FROM node:26-bookworm-slim@sha256:91800df00693b328158b9ed5ed77eb28d63afdba500fed37789eed57dc17e214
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
