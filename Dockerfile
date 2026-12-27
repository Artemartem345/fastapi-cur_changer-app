FROM python:3.13-slim AS base
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /app
COPY requirements.txt ./
RUN --mount=type=secret,id=ca_bundle \
    if [ -f /run/secrets/ca_bundle ]; then export PIP_CERT=/run/secrets/ca_bundle; fi && \
    python -m pip install -r requirements.txt && python -m pip check && \
    install -d -m 700 -o 10001 -g 10001 /app/state
COPY --chown=10001:10001 . .
USER 10001:10001

FROM base AS tests
CMD ["python", "-m", "pytest", "-q", "-p", "no:cacheprovider"]

FROM base AS app
EXPOSE 8000
CMD ["python", "-m", "scripts.start"]
