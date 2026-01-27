---
title: Home
---

# Oculus Operator Documentation

Welcome to the Oculus Operator documentation. Oculus is a Kubernetes operator for deploying and managing a complete observability platform based on the Grafana stack.

## What is Oculus?

Oculus simplifies the deployment of an enterprise-grade observability stack including:

- **Grafana Mimir** - Scalable, long-term metrics storage
- **Grafana Loki** - Log aggregation system
- **Grafana Tempo** - Distributed tracing backend
- **Grafana** - Visualization and dashboards
- **Oculus Gateway** - Traefik-based API gateway

## Quick Links

<div class="grid cards" markdown>

-   :material-download:{ .lg .middle } __Installation__

    ---

    Get started with Oculus in your Kubernetes cluster

    [:octicons-arrow-right-24: Install](user-guide/installation.md)

-   :material-rocket-launch:{ .lg .middle } __Quickstart__

    ---

    Deploy your first observability platform in minutes

    [:octicons-arrow-right-24: Get started](user-guide/quickstart.md)

-   :material-cog:{ .lg .middle } __Configuration__

    ---

    Learn how to configure Oculus components

    [:octicons-arrow-right-24: Configure](user-guide/configuration.md)

-   :material-code-braces:{ .lg .middle } __Developer Guide__

    ---

    Understand the architecture and contribute

    [:octicons-arrow-right-24: Develop](developer-guide/index.md)

</div>

## Features

- :white_check_mark: **Single CRD deployment** - Deploy entire stack with one manifest
- :white_check_mark: **Multitenancy** - Built-in tenant isolation
- :white_check_mark: **Auto-scaling** - HPA support for all components
- :white_check_mark: **S3 storage** - Use any S3-compatible storage
- :white_check_mark: **mTLS Gateway** - Secure external access

## Getting Help

- [Troubleshooting Guide](user-guide/troubleshooting.md)
- [GitHub Issues](https://github.com/oculus/oculus-operator/issues)

