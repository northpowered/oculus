# Gateway mTLS Setup Guide

## Overview

Mutual TLS (mTLS) provides strong authentication for clients connecting to the Oculus Gateway. Unlike standard TLS where only the server is authenticated, mTLS requires both client and server to present valid certificates, ensuring that only authorized agents can send data to your Oculus platform.

### Benefits of mTLS

- **Strong Authentication**: Cryptographic proof of client identity
- **Encryption**: All traffic is encrypted in transit
- **Non-repudiation**: Certificate-based audit trail
- **Zero-trust Architecture**: No implicit trust in network location

### When to Use mTLS

- ✅ Production environments with security requirements
- ✅ Multi-tenant deployments
- ✅ Compliance requirements (SOC 2, PCI-DSS, etc.)
- ✅ Untrusted networks
- ⚠️ Not required for development/testing environments

## Prerequisites

### Required Tools

- `openssl` - For certificate generation
- `kubectl` - For Kubernetes access
- `base64` - For encoding certificates

### Required Access

- Kubernetes cluster admin access (for creating secrets)
- Ability to deploy OculusPlatform CRDs
- Access to deploy configurations to Alloy agents

### Knowledge Requirements

- Basic understanding of TLS/SSL certificates
- Familiarity with Kubernetes secrets
- Understanding of certificate chains and CAs

## Step-by-Step Setup

### Step 1: Generate CA Certificate

The Certificate Authority (CA) will be used to sign both server and client certificates.

```bash
# Create a directory for certificates
mkdir -p certs
cd certs

# Generate CA private key (keep this secure!)
openssl genrsa -out ca-key.pem 4096

# Generate CA certificate (valid for 10 years)
openssl req -new -x509 -days 3650 -key ca-key.pem -out ca-cert.pem \
  -subj "/CN=Oculus-CA/O=Your-Organization/C=US"

# Verify CA certificate
openssl x509 -in ca-cert.pem -text -noout
```

**Security Note**: Store `ca-key.pem` securely - this is the root of trust for your entire mTLS setup.

### Step 2: Generate Server Certificate

The server certificate is used by the gateway to prove its identity.

```bash
# Generate server private key
openssl genrsa -out server-key.pem 4096

# Create configuration file for SAN (Subject Alternative Names)
cat > server-ext.cnf <<EOF
[req]
req_extensions = v3_req
distinguished_name = req_distinguished_name

[req_distinguished_name]

[v3_req]
basicConstraints = CA:FALSE
keyUsage = nonRepudiation, digitalSignature, keyEncipherment
extendedKeyUsage = serverAuth
subjectAltName = @alt_names

[alt_names]
DNS.1 = oculus-gateway
DNS.2 = oculus-gateway.oculus.svc
DNS.3 = oculus-gateway.oculus.svc.cluster.local
DNS.4 = localhost
IP.1 = 127.0.0.1
EOF

# Generate Certificate Signing Request (CSR)
openssl req -new -key server-key.pem -out server.csr \
  -subj "/CN=oculus-gateway/O=Your-Organization/C=US" \
  -config server-ext.cnf

# Sign the server certificate with CA (valid for 1 year)
openssl x509 -req -in server.csr -CA ca-cert.pem -CAkey ca-key.pem \
  -CAcreateserial -out server-cert.pem -days 365 \
  -extensions v3_req -extfile server-ext.cnf

# Verify server certificate
openssl verify -CAfile ca-cert.pem server-cert.pem
openssl x509 -in server-cert.pem -text -noout | grep -A1 "Subject Alternative Name"
```

### Step 3: Generate Client Certificates

Generate certificates for each Alloy agent that will connect to the gateway.

```bash
# Function to generate client certificate
generate_client_cert() {
  local CLIENT_NAME=$1
  
  # Generate client private key
  openssl genrsa -out ${CLIENT_NAME}-key.pem 4096
  
  # Generate CSR
  openssl req -new -key ${CLIENT_NAME}-key.pem -out ${CLIENT_NAME}.csr \
    -subj "/CN=${CLIENT_NAME}/O=Your-Organization/C=US"
  
  # Sign with CA (valid for 1 year)
  openssl x509 -req -in ${CLIENT_NAME}.csr -CA ca-cert.pem -CAkey ca-key.pem \
    -CAcreateserial -out ${CLIENT_NAME}-cert.pem -days 365 \
    -extensions v3_req -extfile <(cat <<EOF
[v3_req]
basicConstraints = CA:FALSE
keyUsage = nonRepudiation, digitalSignature, keyEncipherment
extendedKeyUsage = clientAuth
EOF
)
  
  # Verify
  openssl verify -CAfile ca-cert.pem ${CLIENT_NAME}-cert.pem
  
  echo "Generated certificate for ${CLIENT_NAME}"
}

# Generate certificates for your agents
generate_client_cert "alloy-agent-01"
generate_client_cert "alloy-agent-02"
generate_client_cert "alloy-agent-03"

# List generated certificates
ls -lh *-cert.pem
```

### Step 4: Create Kubernetes Secrets

Store certificates as Kubernetes secrets in the Oculus namespace.

```bash
# Create namespace if it doesn't exist
kubectl create namespace oculus --dry-run=client -o yaml | kubectl apply -f -

# Create CA secret
kubectl create secret generic oculus-ca \
  --from-file=ca.crt=ca-cert.pem \
  -n oculus \
  --dry-run=client -o yaml | kubectl apply -f -

# Create server certificate secret
kubectl create secret tls oculus-server-cert \
  --cert=server-cert.pem \
  --key=server-key.pem \
  -n oculus \
  --dry-run=client -o yaml | kubectl apply -f -

# Verify secrets
kubectl get secrets -n oculus | grep oculus
kubectl describe secret oculus-ca -n oculus
kubectl describe secret oculus-server-cert -n oculus
```

### Step 5: Configure Gateway

Update your OculusPlatform CR to enable mTLS:

```yaml
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: oculus-platform
  namespace: oculus
spec:
  storage:
    s3:
      endpoint: s3.amazonaws.com
      bucketName: oculus-data
  gateway:
    enabled: true
    replicas: 3
    mtls:
      enabled: true
      caSecretName: oculus-ca
      serverCertSecretName: oculus-server-cert
      clientAuth: RequireAndVerifyClientCert
```

Apply the configuration:

```bash
kubectl apply -f oculus-platform.yaml
```

Wait for gateway pods to restart:

```bash
kubectl rollout status deployment/oculus-gateway -n oculus
```

### Step 6: Configure Alloy Agents

Deploy client certificates to your Alloy agents and configure them to use mTLS.

#### Create Client Certificate Secrets

```bash
# For each agent, create a secret with its certificate
kubectl create secret tls alloy-agent-01-cert \
  --cert=alloy-agent-01-cert.pem \
  --key=alloy-agent-01-key.pem \
  -n monitoring \
  --dry-run=client -o yaml | kubectl apply -f -

# Create CA certificate secret for verification
kubectl create secret generic oculus-ca \
  --from-file=ca.crt=ca-cert.pem \
  -n monitoring \
  --dry-run=client -o yaml | kubectl apply -f -
```

#### Update Alloy Configuration

Update Alloy agent configuration to use client certificates:

```river
// Prometheus remote write with mTLS
prometheus.remote_write "oculus" {
  endpoint {
    url = "https://oculus-gateway.oculus.svc.cluster.local/api/v1/push"
    
    tls_config {
      ca_file   = "/etc/alloy/certs/ca.crt"
      cert_file = "/etc/alloy/certs/tls.crt"
      key_file  = "/etc/alloy/certs/tls.key"
    }
    
    headers = {
      "X-Scope-OrgID" = "tenant-1"
    }
  }
}

// Loki write with mTLS
loki.write "oculus" {
  endpoint {
    url = "https://oculus-gateway.oculus.svc.cluster.local/loki/api/v1/push"
    
    tls_config {
      ca_file   = "/etc/alloy/certs/ca.crt"
      cert_file = "/etc/alloy/certs/tls.crt"
      key_file  = "/etc/alloy/certs/tls.key"
    }
    
    headers = {
      "X-Scope-OrgID" = "tenant-1"
    }
  }
}
```

#### Update Alloy Deployment

Mount certificates in Alloy pods:

```yaml
apiVersion: apps/v1
kind: DaemonSet
metadata:
  name: alloy-agent
  namespace: monitoring
spec:
  template:
    spec:
      containers:
      - name: alloy
        volumeMounts:
        - name: certs
          mountPath: /etc/alloy/certs
          readOnly: true
      volumes:
      - name: certs
        projected:
          sources:
          - secret:
              name: alloy-agent-01-cert
              items:
              - key: tls.crt
                path: tls.crt
              - key: tls.key
                path: tls.key
          - secret:
              name: oculus-ca
              items:
              - key: ca.crt
                path: ca.crt
```

### Step 7: Verify Connection

Test the mTLS connection:

```bash
# Port-forward gateway
kubectl port-forward -n oculus svc/oculus-gateway 8443:443 &

# Test without client cert (should fail)
curl -v --cacert ca-cert.pem https://localhost:8443/ping

# Test with client cert (should succeed)
curl -v --cacert ca-cert.pem \
  --cert alloy-agent-01-cert.pem \
  --key alloy-agent-01-key.pem \
  https://localhost:8443/ping

# Check gateway logs
kubectl logs -n oculus -l component=gateway --tail=50
```

Expected output:
- Without client cert: TLS handshake failure
- With client cert: Successful connection

## Automation

### Using cert-manager

For production environments, use cert-manager for automated certificate management:

```yaml
# Install cert-manager
kubectl apply -f https://github.com/cert-manager/cert-manager/releases/download/v1.13.0/cert-manager.yaml

# Create CA Issuer
apiVersion: cert-manager.io/v1
kind: ClusterIssuer
metadata:
  name: oculus-ca-issuer
spec:
  ca:
    secretName: oculus-ca-keypair

---
# Create Certificate for Gateway
apiVersion: cert-manager.io/v1
kind: Certificate
metadata:
  name: oculus-gateway-cert
  namespace: oculus
spec:
  secretName: oculus-server-cert
  duration: 2160h # 90 days
  renewBefore: 360h # 15 days
  subject:
    organizations:
    - Your-Organization
  commonName: oculus-gateway
  dnsNames:
  - oculus-gateway
  - oculus-gateway.oculus.svc
  - oculus-gateway.oculus.svc.cluster.local
  issuerRef:
    name: oculus-ca-issuer
    kind: ClusterIssuer

---
# Create Certificate for Client
apiVersion: cert-manager.io/v1
kind: Certificate
metadata:
  name: alloy-agent-01-cert
  namespace: monitoring
spec:
  secretName: alloy-agent-01-cert
  duration: 2160h
  renewBefore: 360h
  subject:
    organizations:
    - Your-Organization
  commonName: alloy-agent-01
  usages:
  - client auth
  issuerRef:
    name: oculus-ca-issuer
    kind: ClusterIssuer
```

### Using Scripts

Create a script for bulk certificate generation:

```bash
#!/bin/bash
# generate-mtls-certs.sh

set -e

CA_DAYS=3650
CERT_DAYS=365
CERTS_DIR="./certs"

mkdir -p "${CERTS_DIR}"
cd "${CERTS_DIR}"

# Generate CA
if [ ! -f "ca-key.pem" ]; then
  echo "Generating CA certificate..."
  openssl genrsa -out ca-key.pem 4096
  openssl req -new -x509 -days ${CA_DAYS} -key ca-key.pem -out ca-cert.pem \
    -subj "/CN=Oculus-CA/O=YourOrg/C=US"
fi

# Generate server certificate
echo "Generating server certificate..."
openssl genrsa -out server-key.pem 4096
# ... (rest of server cert generation)

# Generate client certificates from list
CLIENTS=("alloy-agent-01" "alloy-agent-02" "alloy-agent-03")
for CLIENT in "${CLIENTS[@]}"; do
  echo "Generating certificate for ${CLIENT}..."
  # ... (client cert generation)
done

echo "Certificate generation complete!"
ls -lh *-cert.pem
```

## Certificate Rotation

### Manual Rotation

Rotate certificates before they expire:

```bash
# Check certificate expiration
openssl x509 -in server-cert.pem -noout -enddate

# Generate new certificate (same process as initial setup)
# ... generate new certificate ...

# Update secret
kubectl create secret tls oculus-server-cert \
  --cert=server-cert-new.pem \
  --key=server-key-new.pem \
  -n oculus \
  --dry-run=client -o yaml | kubectl apply -f -

# Gateway will automatically reload with new certificate
kubectl rollout status deployment/oculus-gateway -n oculus
```

### Automated Rotation with cert-manager

cert-manager automatically rotates certificates:

```yaml
apiVersion: cert-manager.io/v1
kind: Certificate
metadata:
  name: oculus-gateway-cert
spec:
  renewBefore: 360h  # Renew 15 days before expiry
  # cert-manager will automatically renew and update the secret
```

Monitor renewal:

```bash
kubectl describe certificate oculus-gateway-cert -n oculus
kubectl get certificaterequest -n oculus
```

## Troubleshooting

### Issue: TLS Handshake Failure

**Symptoms**:
```
curl: (35) error:14094410:SSL routines:ssl3_read_bytes:sslv3 alert handshake failure
```

**Solutions**:
1. Verify CA certificate is correct in both server and client
2. Check certificate hasn't expired: `openssl x509 -in cert.pem -noout -dates`
3. Verify client certificate is signed by the correct CA
4. Check gateway logs for detailed TLS errors

### Issue: Certificate Verification Failed

**Symptoms**:
```
certificate verify failed (unable to get local issuer certificate)
```

**Solutions**:
1. Ensure CA certificate is provided to client
2. Verify certificate chain is complete
3. Check secret contains correct certificate: `kubectl get secret -n oculus oculus-ca -o yaml`

### Issue: Wrong Certificate Common Name

**Symptoms**:
```
certificate is valid for X, not Y
```

**Solutions**:
1. Verify SAN (Subject Alternative Names) in server certificate
2. Regenerate server certificate with correct DNS names
3. Use IP address instead of hostname if DNS is not configured

### Issue: Gateway Not Using New Certificate

**Symptoms**:
- Updated secret but gateway still uses old certificate

**Solutions**:
1. Restart gateway pods: `kubectl rollout restart deployment/oculus-gateway -n oculus`
2. Verify secret was updated: `kubectl get secret oculus-server-cert -o yaml`
3. Check gateway pod events: `kubectl describe pod -n oculus <pod-name>`

## Security Best Practices

### Certificate Management

1. **Protect Private Keys**: Never commit private keys to version control
2. **Use Strong Key Sizes**: Minimum 2048-bit RSA, recommended 4096-bit
3. **Set Appropriate Validity Periods**: 
   - CA: 5-10 years
   - Server/Client: 1 year with automated rotation
4. **Implement Certificate Rotation**: Rotate before expiry with overlap period
5. **Maintain Certificate Inventory**: Track all issued certificates

### Access Control

1. **Restrict CA Key Access**: Only authorized personnel should access CA private key
2. **One Certificate Per Agent**: Don't share certificates between agents
3. **Revocation Capability**: Plan for certificate revocation if compromised
4. **Audit Certificate Usage**: Monitor and log certificate-based authentications

### Operational Security

1. **Use cert-manager in Production**: Automate certificate lifecycle
2. **Monitor Certificate Expiry**: Set up alerts 30 days before expiration
3. **Test Certificate Rotation**: Regularly test rotation procedures
4. **Backup Certificates Securely**: Encrypted backups of CA and certificates
5. **Document Procedures**: Maintain runbooks for certificate operations

## See Also

- [Gateway Documentation](GATEWAY.md) - Main gateway documentation
- [Gateway Troubleshooting](GATEWAY_TROUBLESHOOTING.md) - Troubleshooting guide
- [cert-manager Documentation](https://cert-manager.io/docs/) - Certificate automation
- [OpenSSL Cookbook](https://www.feistyduck.com/library/openssl-cookbook/) - OpenSSL guide
- [mTLS Best Practices](https://www.cloudflare.com/learning/access-management/what-is-mutual-tls/) - Cloudflare guide

