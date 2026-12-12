FROM node:26-bookworm-slim@sha256:4a5807762790d6e489c993634938788d597859e636be4c5219f4f3690119ba2f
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
