# Grafana Alloy Agent Configuration

This directory contains Grafana Alloy agent configurations for deploying on remote Kubernetes clusters or VMs to send observability data to the Oculus platform.

## Overview

Grafana Alloy is a lightweight, vendor-neutral, telemetry collector that can collect metrics, logs, and traces from various sources and forward them to Mimir, Loki, and Tempo.

## Installation

### On Kubernetes

1. **Create namespace**:
   ```bash
   kubectl create namespace oculus-agent
   ```

2. **Deploy Alloy**:
   ```bash
   kubectl apply -f agents/alloy/k8s/
   ```

3. **Update configuration**:
   - Edit `agents/alloy/k8s/configmap.yaml` to point to your Oculus cluster endpoints
   - Update the remote write URLs for Mimir, Loki, and Tempo

### On VM/Linux

1. **Download Alloy**:
   ```bash
   wget https://github.com/grafana/alloy/releases/latest/download/alloy-linux-amd64
   chmod +x alloy-linux-amd64
   sudo mv alloy-linux-amd64 /usr/local/bin/alloy
   ```

2. **Create configuration directory**:
   ```bash
   sudo mkdir -p /etc/alloy
   ```

3. **Copy configuration**:
   ```bash
   sudo cp agents/alloy/vm/alloy.river /etc/alloy/
   ```

4. **Update configuration**:
   - Edit `/etc/alloy/alloy.river` to point to your Oculus cluster endpoints

5. **Create systemd service**:
   ```bash
   sudo cp agents/alloy/vm/alloy.service /etc/systemd/system/
   sudo systemctl daemon-reload
   sudo systemctl enable alloy
   sudo systemctl start alloy
   ```

## Configuration

### Endpoints

Update the following endpoints in the configuration files:

- **Mimir**: `http://mimir.oculus.svc.cluster.local:8080/api/v1/push` (for Kubernetes) or `http://your-oculus-cluster:8080/api/v1/push` (for external)
- **Loki**: `http://loki.oculus.svc.cluster.local:3100/loki/api/v1/push` (for Kubernetes) or `http://your-oculus-cluster:3100/loki/api/v1/push` (for external)
- **Tempo**: `http://tempo.oculus.svc.cluster.local:4317` (for Kubernetes) or `http://your-oculus-cluster:4317` (for external)

### External Access

If your Oculus cluster is in a different network, you'll need to expose the services:

1. **Using LoadBalancer**:
   - Change service type to LoadBalancer
   - Use the LoadBalancer IPs in agent configuration

2. **Using Ingress**:
   - Configure ingress for Mimir, Loki, and Tempo
   - Use ingress URLs in agent configuration

3. **Using NodePort**:
   - Use NodePort services
   - Use `<node-ip>:<node-port>` in agent configuration

## Data Sources

The provided configurations collect:

- **Metrics**: Prometheus metrics from Kubernetes, node exporters, and applications
- **Logs**: Container logs, system logs, and application logs
- **Traces**: OpenTelemetry traces from instrumented applications

## Customization

You can customize the agent configuration to:

- Add additional scrape targets
- Filter or relabel metrics/logs
- Add custom labels
- Configure sampling for traces
- Add additional exporters

## Troubleshooting

1. **Check agent logs**:
   ```bash
   kubectl logs -n oculus-agent -l app=alloy
   # or
   sudo journalctl -u alloy -f
   ```

2. **Verify connectivity**:
   - Test network connectivity to Oculus endpoints
   - Check firewall rules
   - Verify DNS resolution

3. **Check data flow**:
   - Verify data appears in Grafana
   - Check Mimir/Loki/Tempo logs for errors
   - Monitor agent metrics

## Security

- Use TLS/SSL for external connections
- Implement authentication/authorization
- Use secrets for sensitive configuration
- Restrict network access with firewall rules

