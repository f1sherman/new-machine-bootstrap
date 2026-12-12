FROM node:26-bookworm-slim@sha256:4a5807762790d6e489c993634938788d597859e636be4c5219f4f3690119ba2f
ARG PI_VERSION
RUN test -n "$PI_VERSION" && npm install -g --ignore-scripts @earendil-works/pi-coding-agent@${PI_VERSION}
WORKDIR /workspace
