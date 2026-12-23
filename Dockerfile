FROM python:3.13-slim AS base
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /app
COPY requirements-docker.txt ./
RUN --mount=type=secret,id=ca_bundle \
    if [ -f /run/secrets/ca_bundle ]; then export PIP_CERT=/run/secrets/ca_bundle; fi && \
    python -m pip install -r requirements-docker.txt && python -m pip check
RUN install -d -m 700 -o 10001 -g 10001 /app/state
COPY --chown=10001:10001 pyproject.toml alembic.ini ./
COPY --chown=10001:10001 alembic ./alembic
COPY --chown=10001:10001 scripts ./scripts
COPY --chown=10001:10001 app ./app

FROM base AS tests
RUN --mount=type=secret,id=ca_bundle \
    if [ -f /run/secrets/ca_bundle ]; then export PIP_CERT=/run/secrets/ca_bundle; fi && \
    python -m pip install pytest==9.2.0 iniconfig==2.3.1 packaging==26.4 \
        pluggy==1.7.0 pygments==2.21.1
COPY --chown=10001:10001 tests ./tests
USER 10001:10001
CMD ["python", "-m", "pytest", "-q", "-p", "no:cacheprovider"]

FROM base AS app
USER 10001:10001
EXPOSE 8000
CMD ["python", "-m", "scripts.start"]
