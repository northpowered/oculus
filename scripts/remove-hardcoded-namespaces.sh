#!/bin/bash
# Script to remove hardcoded 'namespace: oculus' from Kubernetes manifests
# The operator will set the namespace from the CRD spec

set -e

K8S_DIR="k8s"

echo "Removing hardcoded 'namespace: oculus' from manifests..."

# Find all YAML files with hardcoded namespace
find "$K8S_DIR" -type f -name "*.yaml" | while read -r file; do
    # Skip operator files and kustomization files
    if [[ "$file" == *"operator"* ]] || [[ "$file" == *"kustomization"* ]]; then
        continue
    fi
    
    # Check if file contains 'namespace: oculus'
    if grep -q "^  namespace: oculus$" "$file"; then
        echo "Updating $file..."
        # Replace 'namespace: oculus' with comment
        sed -i.bak 's/^  namespace: oculus$/# namespace is set by operator from CRD spec/' "$file"
        rm -f "${file}.bak"
    fi
done

echo "Done! Namespaces will now be set by the operator from the CRD spec."

