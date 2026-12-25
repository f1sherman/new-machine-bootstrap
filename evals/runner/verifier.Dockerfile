ARG TASK_IMAGE
FROM ${TASK_IMAGE}
COPY . /tests/
RUN mkdir -p /logs/verifier /logs/agent/pi/sessions && chown -R worker:worker /logs \
    && chmod -R a+rX /tests
# Harbor empties artifact directories as capability-free root before upload.
# Let group 0 remove seeded files without granting the grader DAC_OVERRIDE.
RUN find /workspace /home/worker -type d -user worker -exec chgrp 0 {} + -exec chmod g+rwx {} +
USER worker
