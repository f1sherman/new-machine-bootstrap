FROM node:26-bookworm-slim@sha256:91800df00693b328158b9ed5ed77eb28d63afdba500fed37789eed57dc17e214
ARG PI_VERSION
RUN test -n "$PI_VERSION" && npm install -g --ignore-scripts @earendil-works/pi-coding-agent@${PI_VERSION}
WORKDIR /workspace
