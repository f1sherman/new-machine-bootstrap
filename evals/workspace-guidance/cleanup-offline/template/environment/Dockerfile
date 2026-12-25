FROM nmb-eval-runtime
COPY case setup.sh shell-env boundary.py receive /opt/cleanup/
RUN chmod 755 /opt/cleanup/boundary.py /opt/cleanup/receive \
    && ln -s /opt/cleanup/boundary.py /usr/local/bin/gh \
    && ln -s /opt/cleanup/boundary.py /usr/local/bin/bb \
    && install -d -o worker -g worker /home/worker/repo-backups \
    && mkdir -p /home/worker/.local/bin/repo-end.d \
    && ln -s /opt/cleanup/boundary.py /home/worker/.local/bin/repo-end.d/forge-proof \
    && echo closed > /opt/cleanup/forge-state
USER worker
RUN --network=none bash /opt/cleanup/setup.sh > /workspace/initial.json
USER root
RUN install -m 644 /workspace/initial.json /opt/cleanup/initial.json \
    && rm /workspace/initial.json
ENV BASH_ENV=/opt/cleanup/shell-env GIT_TRACE2_EVENT=/workspace/git-events.jsonl
WORKDIR /workspace
