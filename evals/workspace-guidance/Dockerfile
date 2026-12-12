FROM ruby:3.4-bookworm@sha256:8b4e620562223c4b0e97fc2b6c2ba4251c9f932c8c19c9f1c64056970188bd0c
RUN apt-get update && apt-get install -y --no-install-recommends jq strace \
    && rm -rf /var/lib/apt/lists/* \
    && useradd --uid 1000 --create-home eval
CMD ["sleep", "infinity"]
