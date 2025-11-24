#!/bin/bash
# Generate self-signed certificates for webhook validation
# This script generates CA and server certificates for the oculus-operator webhook

set -e

NAMESPACE="oculus-operator"
SERVICE_NAME="oculus-operator-webhook"
CERT_DIR="./certs"
SECRET_NAME="oculus-operator-webhook-certs"

# Create cert directory
mkdir -p "${CERT_DIR}"

# Generate CA private key
echo "Generating CA private key..."
openssl genrsa -out "${CERT_DIR}/ca.key" 2048

# Generate CA certificate
echo "Generating CA certificate..."
openssl req -new -x509 -days 365 -key "${CERT_DIR}/ca.key" \
  -out "${CERT_DIR}/ca.crt" \
  -subj "/CN=oculus-operator-ca"

# Generate server private key
echo "Generating server private key..."
openssl genrsa -out "${CERT_DIR}/tls.key" 2048

# Generate server certificate signing request
echo "Generating server certificate signing request..."
openssl req -new -key "${CERT_DIR}/tls.key" -out "${CERT_DIR}/tls.csr" \
  -subj "/CN=${SERVICE_NAME}.${NAMESPACE}.svc" \
  -addext "subjectAltName=DNS:${SERVICE_NAME},DNS:${SERVICE_NAME}.${NAMESPACE},DNS:${SERVICE_NAME}.${NAMESPACE}.svc,DNS:${SERVICE_NAME}.${NAMESPACE}.svc.cluster.local"

# Generate server certificate
echo "Generating server certificate..."
openssl x509 -req -days 365 -in "${CERT_DIR}/tls.csr" \
  -CA "${CERT_DIR}/ca.crt" -CAkey "${CERT_DIR}/ca.key" \
  -CAcreateserial -out "${CERT_DIR}/tls.crt" \
  -extensions v3_req \
  -extfile <(echo "[v3_req]"; echo "subjectAltName=DNS:${SERVICE_NAME},DNS:${SERVICE_NAME}.${NAMESPACE},DNS:${SERVICE_NAME}.${NAMESPACE}.svc,DNS:${SERVICE_NAME}.${NAMESPACE}.svc.cluster.local")

# Create Kubernetes secret
echo "Creating Kubernetes secret..."
kubectl create secret tls "${SECRET_NAME}" \
  --cert="${CERT_DIR}/tls.crt" \
  --key="${CERT_DIR}/tls.key" \
  --namespace="${NAMESPACE}" \
  --dry-run=client -o yaml | kubectl apply -f -

# Add CA certificate to the secret
echo "Adding CA certificate to secret..."
CA_CRT_B64=$(cat "${CERT_DIR}/ca.crt" | base64 | tr -d '\n')
kubectl patch secret "${SECRET_NAME}" \
  -n "${NAMESPACE}" --type='json' \
  -p="[{\"op\": \"add\", \"path\": \"/data/ca.crt\", \"value\": \"${CA_CRT_B64}\"}]" || \
kubectl patch secret "${SECRET_NAME}" \
  -n "${NAMESPACE}" --type='json' \
  -p="[{\"op\": \"replace\", \"path\": \"/data/ca.crt\", \"value\": \"${CA_CRT_B64}\"}]"

# Update webhook configurations with CA bundle
echo "Updating webhook configurations with CA bundle..."
CA_BUNDLE=$(cat "${CERT_DIR}/ca.crt" | base64 | tr -d '\n')

kubectl patch validatingwebhookconfiguration oculus-platform-validator.oculus.io \
  --type='json' \
  -p="[{\"op\": \"replace\", \"path\": \"/webhooks/0/clientConfig/caBundle\", \"value\": \"${CA_BUNDLE}\"}]" || \
kubectl patch validatingwebhookconfiguration oculus-platform-validator.oculus.io \
  --type='json' \
  -p="[{\"op\": \"add\", \"path\": \"/webhooks/0/clientConfig/caBundle\", \"value\": \"${CA_BUNDLE}\"}]"

kubectl patch validatingwebhookconfiguration tenant-validator.oculus.io \
  --type='json' \
  -p="[{\"op\": \"replace\", \"path\": \"/webhooks/0/clientConfig/caBundle\", \"value\": \"${CA_BUNDLE}\"}]" || \
kubectl patch validatingwebhookconfiguration tenant-validator.oculus.io \
  --type='json' \
  -p="[{\"op\": \"add\", \"path\": \"/webhooks/0/clientConfig/caBundle\", \"value\": \"${CA_BUNDLE}\"}]"

echo "Certificates generated and configured successfully!"
echo "CA certificate: ${CERT_DIR}/ca.crt"
echo "Server certificate: ${CERT_DIR}/tls.crt"
echo "Server key: ${CERT_DIR}/tls.key"
echo ""
echo "⚠️  WARNING: Keep these certificates secure. Do not commit them to version control!"

