FROM node:22-bookworm-slim@sha256:bb1bfa8eeb0ecbb463fc52f1b689d147b73f53cc57ab6cf0d22eb27504e27070
ARG PI_VERSION
RUN test -n "$PI_VERSION" && npm install -g --ignore-scripts @earendil-works/pi-coding-agent@${PI_VERSION}
WORKDIR /workspace
