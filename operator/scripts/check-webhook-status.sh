#!/bin/bash
# Check webhook status and diagnose issues

set -e

NAMESPACE="oculus-operator"
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo "========================================="
echo "Oculus Operator Webhook Status Check"
echo "========================================="
echo ""

# Check if namespace exists
echo -e "${YELLOW}1. Checking namespace...${NC}"
if kubectl get namespace "$NAMESPACE" >/dev/null 2>&1; then
    echo -e "${GREEN}✓ Namespace '$NAMESPACE' exists${NC}"
else
    echo -e "${RED}✗ Namespace '$NAMESPACE' does not exist${NC}"
    echo "  Run: kubectl create namespace $NAMESPACE"
    exit 1
fi
echo ""

# Check if deployment exists
echo -e "${YELLOW}2. Checking operator deployment...${NC}"
if kubectl get deployment oculus-operator -n "$NAMESPACE" >/dev/null 2>&1; then
    echo -e "${GREEN}✓ Deployment 'oculus-operator' exists${NC}"
    
    # Check deployment status
    READY=$(kubectl get deployment oculus-operator -n "$NAMESPACE" -o jsonpath='{.status.readyReplicas}')
    DESIRED=$(kubectl get deployment oculus-operator -n "$NAMESPACE" -o jsonpath='{.spec.replicas}')
    
    if [ "$READY" == "$DESIRED" ] && [ "$READY" != "0" ]; then
        echo -e "${GREEN}  ✓ Deployment is ready ($READY/$DESIRED replicas)${NC}"
    else
        echo -e "${RED}  ✗ Deployment is not ready ($READY/$DESIRED replicas)${NC}"
    fi
else
    echo -e "${RED}✗ Deployment 'oculus-operator' does not exist${NC}"
    echo "  Deploy the operator first!"
    exit 1
fi
echo ""

# Check if pods are running
echo -e "${YELLOW}3. Checking operator pods...${NC}"
PODS=$(kubectl get pods -n "$NAMESPACE" -l app=oculus-operator -o jsonpath='{.items[*].metadata.name}')
if [ -z "$PODS" ]; then
    echo -e "${RED}✗ No operator pods found${NC}"
    exit 1
fi

for POD in $PODS; do
    STATUS=$(kubectl get pod "$POD" -n "$NAMESPACE" -o jsonpath='{.status.phase}')
    if [ "$STATUS" == "Running" ]; then
        echo -e "${GREEN}  ✓ Pod $POD is $STATUS${NC}"
    else
        echo -e "${RED}  ✗ Pod $POD is $STATUS${NC}"
        kubectl describe pod "$POD" -n "$NAMESPACE" | tail -20
    fi
done
echo ""

# Check webhook certificate secret
echo -e "${YELLOW}4. Checking webhook certificates...${NC}"
if kubectl get secret oculus-operator-webhook-certs -n "$NAMESPACE" >/dev/null 2>&1; then
    echo -e "${GREEN}✓ Secret 'oculus-operator-webhook-certs' exists${NC}"
    
    # Check if secret has required keys
    if kubectl get secret oculus-operator-webhook-certs -n "$NAMESPACE" -o jsonpath='{.data.tls\.crt}' | base64 -d >/dev/null 2>&1; then
        echo -e "${GREEN}  ✓ Secret contains tls.crt${NC}"
    else
        echo -e "${RED}  ✗ Secret missing or invalid tls.crt${NC}"
    fi
    
    if kubectl get secret oculus-operator-webhook-certs -n "$NAMESPACE" -o jsonpath='{.data.tls\.key}' | base64 -d >/dev/null 2>&1; then
        echo -e "${GREEN}  ✓ Secret contains tls.key${NC}"
    else
        echo -e "${RED}  ✗ Secret missing or invalid tls.key${NC}"
    fi
    
    if kubectl get secret oculus-operator-webhook-certs -n "$NAMESPACE" -o jsonpath='{.data.ca\.crt}' | base64 -d >/dev/null 2>&1; then
        echo -e "${GREEN}  ✓ Secret contains ca.crt${NC}"
    else
        echo -e "${YELLOW}  ⚠ Secret missing ca.crt (may be added by cert-manager)${NC}"
    fi
else
    echo -e "${RED}✗ Secret 'oculus-operator-webhook-certs' does not exist${NC}"
    echo "  Run cert-manager setup or generate-webhook-certs.sh script"
    exit 1
fi
echo ""

# Check webhook service
echo -e "${YELLOW}5. Checking webhook service...${NC}"
if kubectl get service oculus-operator-webhook -n "$NAMESPACE" >/dev/null 2>&1; then
    echo -e "${GREEN}✓ Service 'oculus-operator-webhook' exists${NC}"
    
    # Check service endpoints
    ENDPOINTS=$(kubectl get endpoints oculus-operator-webhook -n "$NAMESPACE" -o jsonpath='{.subsets[*].addresses[*].ip}')
    if [ -z "$ENDPOINTS" ]; then
        echo -e "${RED}  ✗ Service has no endpoints (no pods ready)${NC}"
    else
        echo -e "${GREEN}  ✓ Service has endpoints: $ENDPOINTS${NC}"
    fi
else
    echo -e "${RED}✗ Service 'oculus-operator-webhook' does not exist${NC}"
    echo "  Apply: kubectl apply -f helm/oculus-operator/templates/service.yaml"
    exit 1
fi
echo ""

# Check ValidatingWebhookConfiguration
echo -e "${YELLOW}6. Checking ValidatingWebhookConfiguration...${NC}"
if kubectl get validatingwebhookconfiguration oculus-platform-validator.oculus.io >/dev/null 2>&1; then
    echo -e "${GREEN}✓ ValidatingWebhookConfiguration 'oculus-platform-validator.oculus.io' exists${NC}"
    
    # Check CA bundle
    CA_BUNDLE=$(kubectl get validatingwebhookconfiguration oculus-platform-validator.oculus.io -o jsonpath='{.webhooks[0].clientConfig.caBundle}')
    if [ -z "$CA_BUNDLE" ]; then
        echo -e "${RED}  ✗ caBundle is empty${NC}"
        echo "    Run: kubectl apply -f helm/oculus-operator/templates/cert-manager.yaml"
        echo "    Then: kubectl apply -f helm/oculus-operator/templates/webhook.yaml"
    else
        echo -e "${GREEN}  ✓ caBundle is populated (${#CA_BUNDLE} chars)${NC}"
    fi
    
    # Check service reference
    SVC_NAME=$(kubectl get validatingwebhookconfiguration oculus-platform-validator.oculus.io -o jsonpath='{.webhooks[0].clientConfig.service.name}')
    SVC_NS=$(kubectl get validatingwebhookconfiguration oculus-platform-validator.oculus.io -o jsonpath='{.webhooks[0].clientConfig.service.namespace}')
    SVC_PATH=$(kubectl get validatingwebhookconfiguration oculus-platform-validator.oculus.io -o jsonpath='{.webhooks[0].clientConfig.service.path}')
    
    echo "  Service: $SVC_NAME.$SVC_NS"
    echo "  Path: $SVC_PATH"
else
    echo -e "${RED}✗ ValidatingWebhookConfiguration 'oculus-platform-validator.oculus.io' does not exist${NC}"
    echo "  Apply: kubectl apply -f helm/oculus-operator/templates/webhook.yaml"
    exit 1
fi
echo ""

# Check operator logs for webhook server
echo -e "${YELLOW}7. Checking operator logs for webhook server...${NC}"
POD=$(kubectl get pods -n "$NAMESPACE" -l app=oculus-operator -o jsonpath='{.items[0].metadata.name}')
if [ ! -z "$POD" ]; then
    echo "  Checking logs from pod: $POD"
    
    if kubectl logs "$POD" -n "$NAMESPACE" --tail=100 | grep -q "Webhook server"; then
        echo -e "${GREEN}  ✓ Webhook server logs found${NC}"
        kubectl logs "$POD" -n "$NAMESPACE" --tail=100 | grep -i webhook | tail -5
    else
        echo -e "${YELLOW}  ⚠ No webhook server logs found${NC}"
        echo "  Last 10 log lines:"
        kubectl logs "$POD" -n "$NAMESPACE" --tail=10
    fi
fi
echo ""

# Test webhook endpoint (if pods are running)
echo -e "${YELLOW}8. Testing webhook endpoint connectivity...${NC}"
POD=$(kubectl get pods -n "$NAMESPACE" -l app=oculus-operator -o jsonpath='{.items[0].metadata.name}')
if [ ! -z "$POD" ]; then
    # Try to curl the webhook endpoint from within the cluster
    echo "  Testing from operator pod..."
    if kubectl exec "$POD" -n "$NAMESPACE" -- curl -k -s -o /dev/null -w "%{http_code}" https://localhost:9443/healthz 2>/dev/null | grep -q "200\|404"; then
        echo -e "${GREEN}  ✓ Webhook server is responding on port 9443${NC}"
    else
        echo -e "${RED}  ✗ Webhook server is not responding on port 9443${NC}"
        echo "  Check if KOPF_WEBHOOKS_* environment variables are set in deployment"
    fi
fi
echo ""

echo "========================================="
echo "Summary"
echo "========================================="

# Summary
ALL_GOOD=true

if ! kubectl get service oculus-operator-webhook -n "$NAMESPACE" >/dev/null 2>&1; then
    echo -e "${RED}✗ Webhook service missing${NC}"
    ALL_GOOD=false
fi

ENDPOINTS=$(kubectl get endpoints oculus-operator-webhook -n "$NAMESPACE" -o jsonpath='{.subsets[*].addresses[*].ip}' 2>/dev/null)
if [ -z "$ENDPOINTS" ]; then
    echo -e "${RED}✗ Webhook service has no endpoints${NC}"
    ALL_GOOD=false
fi

CA_BUNDLE=$(kubectl get validatingwebhookconfiguration oculus-platform-validator.oculus.io -o jsonpath='{.webhooks[0].clientConfig.caBundle}' 2>/dev/null)
if [ -z "$CA_BUNDLE" ]; then
    echo -e "${RED}✗ Webhook CA bundle is empty${NC}"
    ALL_GOOD=false
fi

if $ALL_GOOD; then
    echo -e "${GREEN}✓ All checks passed! Webhook should be working.${NC}"
    echo ""
    echo "If you're still having issues, check:"
    echo "  1. Operator pod logs: kubectl logs -n $NAMESPACE -l app=oculus-operator"
    echo "  2. API server logs for webhook calls"
else
    echo -e "${RED}✗ Some checks failed. Fix the issues above and try again.${NC}"
    echo ""
    echo "Quick fixes:"
    echo "  1. Apply service: kubectl apply -f helm/oculus-operator/templates/service.yaml"
    echo "  2. Apply webhook config: kubectl apply -f helm/oculus-operator/templates/webhook.yaml"
    echo "  3. Setup certificates: kubectl apply -f helm/oculus-operator/templates/cert-manager.yaml"
    echo "  4. Restart operator: kubectl rollout restart deployment oculus-operator -n $NAMESPACE"
fi
echo ""

