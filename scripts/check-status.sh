#!/bin/bash

# Oculus Platform Status Check Script
# This script checks the status of all Oculus components

set -e

echo "=========================================="
echo "Oculus Platform Status"
echo "=========================================="
echo ""

# Check namespace
echo "Namespace:"
kubectl get namespace oculus 2>/dev/null || echo "  Namespace 'oculus' not found"
echo ""

# Check pods
echo "Pods:"
kubectl get pods -n oculus 2>/dev/null || echo "  No pods found in namespace 'oculus'"
echo ""

# Check services
echo "Services:"
kubectl get services -n oculus 2>/dev/null || echo "  No services found in namespace 'oculus'"
echo ""

# Check PVCs
echo "Persistent Volume Claims:"
kubectl get pvc -n oculus 2>/dev/null || echo "  No PVCs found in namespace 'oculus'"
echo ""

# Check component health
echo "Component Health:"
echo ""

# Mimir
echo "Mimir:"
MIMIR_READY=$(kubectl get pods -n oculus -l app=mimir --no-headers 2>/dev/null | grep -c "Running" || echo "0")
MIMIR_TOTAL=$(kubectl get pods -n oculus -l app=mimir --no-headers 2>/dev/null | wc -l || echo "0")
echo "  Pods: $MIMIR_READY/$MIMIR_TOTAL ready"
if [ "$MIMIR_TOTAL" -gt 0 ]; then
    kubectl exec -n oculus -l app=mimir -- wget -q -O- http://localhost:8080/ready 2>/dev/null && echo "  Health: ✓ Ready" || echo "  Health: ✗ Not Ready"
fi
echo ""

# Loki
echo "Loki:"
LOKI_READY=$(kubectl get pods -n oculus -l app=loki --no-headers 2>/dev/null | grep -c "Running" || echo "0")
LOKI_TOTAL=$(kubectl get pods -n oculus -l app=loki --no-headers 2>/dev/null | wc -l || echo "0")
echo "  Pods: $LOKI_READY/$LOKI_TOTAL ready"
if [ "$LOKI_TOTAL" -gt 0 ]; then
    kubectl exec -n oculus -l app=loki -- wget -q -O- http://localhost:3100/ready 2>/dev/null && echo "  Health: ✓ Ready" || echo "  Health: ✗ Not Ready"
fi
echo ""

# Tempo
echo "Tempo:"
TEMPO_READY=$(kubectl get pods -n oculus -l app=tempo --no-headers 2>/dev/null | grep -c "Running" || echo "0")
TEMPO_TOTAL=$(kubectl get pods -n oculus -l app=tempo --no-headers 2>/dev/null | wc -l || echo "0")
echo "  Pods: $TEMPO_READY/$TEMPO_TOTAL ready"
if [ "$TEMPO_TOTAL" -gt 0 ]; then
    kubectl exec -n oculus -l app=tempo -- wget -q -O- http://localhost:3200/ready 2>/dev/null && echo "  Health: ✓ Ready" || echo "  Health: ✗ Not Ready"
fi
echo ""

# Grafana
echo "Grafana:"
GRAFANA_READY=$(kubectl get pods -n oculus -l app=grafana --no-headers 2>/dev/null | grep -c "Running" || echo "0")
GRAFANA_TOTAL=$(kubectl get pods -n oculus -l app=grafana --no-headers 2>/dev/null | wc -l || echo "0")
echo "  Pods: $GRAFANA_READY/$GRAFANA_TOTAL ready"
if [ "$GRAFANA_TOTAL" -gt 0 ]; then
    kubectl exec -n oculus -l app=grafana -- wget -q -O- http://localhost:3000/api/health 2>/dev/null && echo "  Health: ✓ Ready" || echo "  Health: ✗ Not Ready"
fi
echo ""

echo "=========================================="
echo "To access Grafana:"
echo "  kubectl port-forward -n oculus svc/grafana 3000:3000"
echo "  Then open http://localhost:3000"
echo "=========================================="

