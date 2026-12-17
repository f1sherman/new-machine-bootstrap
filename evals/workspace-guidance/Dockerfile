FROM ruby:4.0-bookworm@sha256:12e5e38907dd5554d915fcb7aae188e622b27214988fe6a7d0046056cc80bfc5
RUN apt-get update && apt-get install -y --no-install-recommends jq strace \
    && rm -rf /var/lib/apt/lists/* \
    && useradd --uid 1000 --create-home eval
CMD ["sleep", "infinity"]
