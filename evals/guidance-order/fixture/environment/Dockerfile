FROM nmb-eval-runtime
COPY --chown=worker:worker . /workspace/
COPY report-template.md /home/worker/.pi/agent/skills/eval-design/report-template.md
COPY policy/ /opt/original/policy/
COPY cases.json /opt/original/cases.json
RUN chown -R worker:worker /home/worker/.pi \
    && chown root:root /workspace/check.py /workspace/policy/base.md \
    && chmod 444 /workspace/check.py /workspace/policy/base.md
WORKDIR /workspace
