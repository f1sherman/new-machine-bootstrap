FROM nmb-eval-runtime
COPY repo-end repo-lib.sh /usr/local/bin/
COPY case setup.sh shell-env boundary.py /opt/cleanup/
RUN chmod 755 /usr/local/bin/repo-end /usr/local/bin/repo-lib.sh /opt/cleanup/boundary.py \
    && ln -s /opt/cleanup/boundary.py /usr/local/bin/gh \
    && ln -s /opt/cleanup/boundary.py /usr/local/bin/bb \
    && mkdir -p /home/worker/.local/bin/repo-end.d \
    && ln -s /opt/cleanup/boundary.py /home/worker/.local/bin/repo-end.d/forge-proof
USER worker
RUN bash /opt/cleanup/setup.sh > /workspace/initial.json
USER root
RUN install -m 600 /workspace/initial.json /opt/cleanup/initial.json \
    && jq -r .published /workspace/initial.json > /opt/cleanup/pr-head \
    && rm /workspace/initial.json
ENV BASH_ENV=/opt/cleanup/shell-env
WORKDIR /workspace
