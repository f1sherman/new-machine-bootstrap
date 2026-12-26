FROM ruby:4.0-bookworm@sha256:24aa2a6ced93ea15c4aa8ac5b3da69b1858a89fddc8449c4e7e3c229e373aeae
RUN apt-get update && apt-get install -y --no-install-recommends jq strace \
    && rm -rf /var/lib/apt/lists/* \
    && useradd --uid 1000 --create-home eval
CMD ["sleep", "infinity"]
