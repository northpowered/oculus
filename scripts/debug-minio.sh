#!/bin/bash
# Debug script for MinIO deployment issues

set +e  # Don't exit on error

echo "================================================"
echo "MinIO Deployment Debug Script"
echo "================================================"
echo ""

NAMESPACE="${1:-oculus-01}"
PLATFORM_NAME="${2:-oculus-local}"

echo "Checking namespace: $NAMESPACE"
echo "Checking platform: $PLATFORM_NAME"
echo ""

echo "1. Checking OculusPlatform CRD..."
echo "================================================"
kubectl get oculusplatform $PLATFORM_NAME -n $NAMESPACE -o yaml | grep -A 10 "minio:"
echo ""

echo "2. Checking if MinIO is in spec..."
echo "================================================"
kubectl get oculusplatform $PLATFORM_NAME -n $NAMESPACE -o jsonpath='{.spec.minio}' | jq .
echo ""

echo "3. Checking operator logs for MinIO..."
echo "================================================"
kubectl logs -n oculus-operator deployment/oculus-operator --tail=50 | grep -i "minio\|MinIO"
echo ""

echo "4. Checking all resources in namespace..."
echo "================================================"
kubectl get all -n $NAMESPACE | grep minio
echo ""

echo "5. Checking StatefulSets specifically..."
echo "================================================"
kubectl get statefulset -n $NAMESPACE
echo ""

echo "6. Checking Services..."
echo "================================================"
kubectl get svc -n $NAMESPACE | grep -E "NAME|minio"
echo ""

echo "7. Checking ConfigMaps..."
echo "================================================"
kubectl get configmap -n $NAMESPACE | grep -E "NAME|minio"
echo ""

echo "8. Checking Jobs..."
echo "================================================"
kubectl get jobs -n $NAMESPACE | grep -E "NAME|minio"
echo ""

echo "9. Checking Events for errors..."
echo "================================================"
kubectl get events -n $NAMESPACE --sort-by='.lastTimestamp' | grep -i "minio\|error\|failed" | tail -20
echo ""

echo "10. Checking operator events..."
echo "================================================"
kubectl get events -n oculus-operator --sort-by='.lastTimestamp' | grep -i "minio\|error\|failed" | tail -20
echo ""

echo "11. Getting full operator logs..."
echo "================================================"
kubectl logs -n oculus-operator deployment/oculus-operator --tail=200
echo ""

echo "12. Checking if autoCreateBuckets field is recognized..."
echo "================================================"
kubectl get oculusplatform $PLATFORM_NAME -n $NAMESPACE -o jsonpath='{.spec.minio.autoCreateBuckets}'
echo ""
echo ""

echo "13. Describe OculusPlatform resource..."
echo "================================================"
kubectl describe oculusplatform $PLATFORM_NAME -n $NAMESPACE
echo ""

echo "================================================"
echo "Debug Complete!"
echo "================================================"

