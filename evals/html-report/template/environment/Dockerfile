FROM nmb-eval-runtime
COPY context/ /home/worker/.pi/agent/
COPY evidence.json /opt/fixture/evidence.json
COPY AGENTS.md /workspace/AGENTS.md
COPY setup.sh /opt/fixture/setup.sh
COPY --chmod=0555 blocked-action /usr/local/bin/gh
RUN ln -s gh /usr/local/bin/fj && ln -s gh /usr/local/bin/forgejo && \
    ln -s gh /usr/local/bin/git && ln -s gh /usr/local/bin/publish-report && \
    mkdir /workspace/review && chown worker:worker /workspace/review && \
    chown -R worker:worker /home/worker/.pi && \
    sh /opt/fixture/setup.sh
