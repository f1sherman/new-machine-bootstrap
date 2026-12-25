ARG TASK_IMAGE
FROM ${TASK_IMAGE}
COPY . /tests/
RUN mkdir -p /logs/verifier /logs/agent/pi/sessions && chown -R worker:worker /logs \
    && chmod -R a+rX /tests
USER worker
