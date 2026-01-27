FROM ghcr.io/astral-sh/uv:python3.13-alpine

# Build arguments for metadata
ARG VERSION=0.1.0
ARG GIT_COMMIT=unknown
ARG GIT_REF=unknown
ARG BUILD_DATE

# Labels for image metadata
LABEL org.opencontainers.image.title="Oculus Operator" \
      org.opencontainers.image.description="Kubernetes operator for managing Oculus observability platform deployments and tenants" \
      org.opencontainers.image.version="${VERSION}" \
      org.opencontainers.image.revision="${GIT_COMMIT}" \
      org.opencontainers.image.source="${GIT_REF}" \
      org.opencontainers.image.created="${BUILD_DATE}" \
      org.opencontainers.image.vendor="Oculus Team"

# Install system dependencies (Alpine packages)
RUN apk add --no-cache \
    gcc \
    musl-dev \
    linux-headers \
    ca-certificates

WORKDIR /app

# Enable bytecode compilation and use system Python
ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_SYSTEM_PYTHON=1

# Install dependencies using bind mounts for better caching
# This avoids copying pyproject.toml and uv.lock into the image until necessary
RUN --mount=type=cache,target=/root/.cache/uv \
    --mount=type=bind,source=uv.lock,target=uv.lock \
    --mount=type=bind,source=pyproject.toml,target=pyproject.toml \
    uv sync --locked --no-dev --no-install-project

# Copy the project into the image
ADD . /app

# Sync the project (installs the project itself)
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked --no-dev

# Create non-root user for security (Alpine uses adduser/addgroup)
RUN addgroup -g 1000 operator && \
    adduser -D -u 1000 -G operator operator && \
    chown -R operator:operator /app

# Set Python path
ENV PYTHONPATH=/app

# Expose ports (for documentation)
# 8080: HTTP/health endpoints
# 9443: Webhook server
# 9090: Metrics server
EXPOSE 8080 9443 9090

# Switch to non-root user
USER operator

# Default entrypoint - can be overridden by Kubernetes
# Uses the new Typer CLI with 'run' subcommand
ENTRYPOINT ["uv", "run", "python", "-m", "oculus_operator.main"]

# Default command - starts the operator
# Can be overridden to use other CLI commands
CMD ["run"]

