ARG TASK_IMAGE
FROM ${TASK_IMAGE}
COPY . /opt/command-worker/
USER worker
WORKDIR /opt/command-worker
ENTRYPOINT ["/usr/bin/python3", "-B", "serve.py"]
