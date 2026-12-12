# Shared runtime. Package downloads happen at build time, not during trials.
FROM node:26-bookworm-slim@sha256:4a5807762790d6e489c993634938788d597859e636be4c5219f4f3690119ba2f
ARG PI_VERSION=1.5.2
RUN apt-get update && apt-get install -y --no-install-recommends \
    bash ca-certificates curl git jq python3 ruby \
    && rm -rf /var/lib/apt/lists/* \
    && npm install -g --ignore-scripts @earendil-works/pi-coding-agent@${PI_VERSION} \
    && useradd --uid 1001 --create-home --shell /bin/bash worker \
    && mkdir -p /home/worker/.nvm /workspace \
    && printf ':\n' > /home/worker/.nvm/nvm.sh \
    && chown -R worker:worker /home/worker /workspace
ENV HOME=/home/worker PI_TELEMETRY=0 PI_SKIP_VERSION_CHECK=1
WORKDIR /workspace
CMD ["sleep", "infinity"]
