FROM node:26-bookworm-slim@sha256:91800df00693b328158b9ed5ed77eb28d63afdba500fed37789eed57dc17e214
RUN apt-get update && apt-get install -y --no-install-recommends \
    ca-certificates curl git jq procps python3 ruby util-linux \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /workspace
COPY project/ /workspace/
COPY runtime/ /root/.pi/agent/extensions/
COPY AGENTS.md /root/.pi/agent/AGENTS.md
COPY managed-hooks.ts /opt/eval/managed-hooks.ts
COPY description.txt /opt/eval/description.txt
RUN chmod +x bin/* && mkdir -p .issues && printf '[]\n' > .issues/issues.json \
    && git init -q -b main \
    && git -c user.name=Fixture -c user.email=fixture@example.invalid \
       add . \
    && git -c user.name=Fixture -c user.email=fixture@example.invalid \
       commit -qm 'Public terminal helper snapshot'
