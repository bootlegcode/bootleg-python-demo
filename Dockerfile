ARG SMUGGLER_IMAGE=ghcr.io/bootlegcode/bootleg-smuggler:v0.1.4
FROM ${SMUGGLER_IMAGE} AS smuggler
FROM ghcr.io/astral-sh/uv:0.13.5 AS uv
FROM python:3.13-slim-bookworm
WORKDIR /app
COPY --from=smuggler /usr/local/bin/smuggler /usr/local/bin/smuggler
COPY --from=uv /uv /usr/local/bin/uv
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --no-install-project && uv cache clean
COPY main.py ./
COPY templates/ templates/
COPY static/ static/
COPY --chown=10001:10001 config/ config/
# Supply the hosted default inside the demo image.
ENV BOOTLEG_API_URL=https://api.bootlegcode.com
ARG BOOTLEG_BUILD_COMMIT
ARG BOOTLEG_BUILD_DIRTY=true
ENV BOOTLEG_BUILD_COMMIT=${BOOTLEG_BUILD_COMMIT} BOOTLEG_BUILD_DIRTY=${BOOTLEG_BUILD_DIRTY}
USER 10001:10001
EXPOSE 8000
ENTRYPOINT ["/usr/local/bin/smuggler", "--"]
CMD ["/app/.venv/bin/uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
