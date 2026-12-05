FROM nmb-eval-runtime
COPY --chown=worker:worker . /workspace/
RUN install -D -o worker -g worker /workspace/report-template.md \
    /home/worker/.pi/agent/skills/eval-design/report-template.md && \
    rm /workspace/report-template.md && \
    chown -R worker:worker /home/worker/.pi
WORKDIR /workspace
