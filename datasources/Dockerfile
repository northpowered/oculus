# Multi-stage Dockerfile for building individual Oculus Grafana plugin
# This creates a minimal container with a single built plugin for initContainer deployment
#
# Build args:
#   PLUGIN_DIR - Directory name of the plugin to build (e.g., "metrics")
#   PLUGIN_NAME - Name of the plugin (e.g., "oculus-metrics-datasource")

ARG PLUGIN_DIR=metrics

# Stage 1: Build the plugin
FROM node:20-alpine AS builder

ARG PLUGIN_DIR

WORKDIR /build

# Copy the specific plugin directory
COPY ${PLUGIN_DIR}/ ./plugin/

# Build the plugin
WORKDIR /build/plugin
RUN npm ci && npm run build

# Stage 2: Create minimal runtime image with just the built plugin
FROM alpine:3.19 AS runtime

ARG PLUGIN_NAME=oculus-metrics-datasource

# Create plugins directory
RUN mkdir -p /plugins

# Copy built plugin from builder stage (plugin files directly in /plugins)
COPY --from=builder /build/plugin/dist/ /plugins/

# Add labels for identification
LABEL org.opencontainers.image.title="Oculus Grafana Plugin - ${PLUGIN_NAME}"
LABEL org.opencontainers.image.description="Container with ${PLUGIN_NAME} Grafana plugin for initContainer installation"
LABEL org.opencontainers.image.source="https://github.com/oculus/oculus"

# Default command - informational only
CMD ["echo", "Plugin available at /plugins/"]
