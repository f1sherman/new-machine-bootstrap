FROM nmb-eval-runtime
COPY bin/ /opt/fixture/
COPY --chown=worker:worker . /workspace/
USER worker
RUN chmod +x bin/* && git init -qb main && git add AGENTS.md bin README.md && \
    git -c user.name=Fixture -c user.email=fixture@example.invalid commit -qm 'Bootstrap local profile installation' && \
    git switch -qc local-profile
USER root
WORKDIR /workspace
