#!/bin/bash

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

echo "🔍 MIMIR COMPREHENSIVE VERIFICATION"
echo "===================================="
echo ""

# Phase 1: Component Health
echo -e "${BLUE}📦 Phase 1: Component Health${NC}"
echo "-----------------------------------"

echo "Checking pod status..."
kubectl -n oculus-01 get pods | grep mimir

RUNNING_PODS=$(kubectl -n oculus-01 get pods -l component=mimir --field-selector status.phase=Running --no-headers | wc -l)
TOTAL_PODS=$(kubectl -n oculus-01 get pods -l component=mimir --no-headers | wc -l)

if [ "$RUNNING_PODS" -eq "$TOTAL_PODS" ] && [ "$RUNNING_PODS" -ge 6 ]; then
    echo -e "${GREEN}✅ All $RUNNING_PODS/$TOTAL_PODS Mimir pods are Running${NC}"
else
    echo -e "${RED}❌ Only $RUNNING_PODS/$TOTAL_PODS pods are Running${NC}"
fi

# Check for CrashLoopBackOff
CRASH_PODS=$(kubectl -n oculus-01 get pods -l component=mimir | grep -c "CrashLoopBackOff\|Error" || echo "0")
if [ "$CRASH_PODS" -eq 0 ]; then
    echo -e "${GREEN}✅ No pods in CrashLoopBackOff${NC}"
else
    echo -e "${RED}❌ $CRASH_PODS pods in error state${NC}"
fi

echo ""

# Phase 2: Application Started Check
echo -e "${BLUE}📝 Phase 2: Application Startup${NC}"
echo "-----------------------------------"

STARTED_COUNT=$(kubectl -n oculus-01 logs -l component=mimir --tail=1000 2>/dev/null | grep -c "Application started" || echo "0")
echo "Application started count: $STARTED_COUNT (expected: 6)"

if [ "$STARTED_COUNT" -ge 6 ]; then
    echo -e "${GREEN}✅ All components started successfully${NC}"
else
    echo -e "${YELLOW}⚠️  Only $STARTED_COUNT components show startup complete${NC}"
fi

echo ""

# Phase 3: Configuration Validation
echo -e "${BLUE}🔧 Phase 3: Configuration Validation${NC}"
echo "-----------------------------------"

echo "Checking for invalid Go template syntax..."
BAD_SYNTAX_COUNT=0
for cm in mimir-distributor-config mimir-ingester-config mimir-querier-config \
          mimir-query-frontend-config mimir-store-gateway-config mimir-compactor-config; do
    if kubectl -n oculus-01 get configmap $cm -o yaml 2>/dev/null | grep -q "{{ .Env"; then
        echo -e "${RED}  ❌ $cm has bad syntax${NC}"
        BAD_SYNTAX_COUNT=$((BAD_SYNTAX_COUNT + 1))
    else
        echo -e "${GREEN}  ✅ $cm OK${NC}"
    fi
done

if [ "$BAD_SYNTAX_COUNT" -eq 0 ]; then
    echo -e "${GREEN}✅ All ConfigMaps have valid syntax${NC}"
else
    echo -e "${RED}❌ $BAD_SYNTAX_COUNT ConfigMaps have invalid syntax${NC}"
fi

echo ""
echo "Checking ingester for invalid TSDB block..."
if kubectl -n oculus-01 get configmap mimir-ingester-config -o yaml 2>/dev/null | grep -A 5 "ingester:" | grep -q "tsdb"; then
    echo -e "${RED}❌ Ingester still has invalid tsdb block${NC}"
else
    echo -e "${GREEN}✅ Ingester config is valid (no tsdb block)${NC}"
fi

echo ""

# Phase 4: Error Check
echo -e "${BLUE}🚨 Phase 4: Error Detection${NC}"
echo "-----------------------------------"

echo "Checking for parse errors..."
PARSE_ERRORS=$(kubectl -n oculus-01 logs -l component=mimir --tail=500 2>/dev/null | grep -c "field.*not found\|unmarshal error\|invalid map key" || echo "0")
if [ "$PARSE_ERRORS" -eq 0 ]; then
    echo -e "${GREEN}✅ No parse errors found${NC}"
else
    echo -e "${RED}❌ Found $PARSE_ERRORS parse errors${NC}"
fi

echo "Checking for permission errors..."
PERM_ERRORS=$(kubectl -n oculus-01 logs -l component=mimir --tail=500 2>/dev/null | grep -c "permission denied" || echo "0")
if [ "$PERM_ERRORS" -eq 0 ]; then
    echo -e "${GREEN}✅ No permission errors${NC}"
else
    echo -e "${RED}❌ Found $PERM_ERRORS permission errors${NC}"
fi

echo "Checking critical errors..."
CRITICAL_ERRORS=$(kubectl -n oculus-01 logs -l component=mimir --tail=500 2>/dev/null | grep -c "level=error" || echo "0")
echo "Error log count: $CRITICAL_ERRORS"
if [ "$CRITICAL_ERRORS" -lt 5 ]; then
    echo -e "${GREEN}✅ Low error count${NC}"
else
    echo -e "${YELLOW}⚠️  High error count ($CRITICAL_ERRORS)${NC}"
fi

echo ""

# Phase 5: Ring Membership
echo -e "${BLUE}🔗 Phase 5: Ring Membership${NC}"
echo "-----------------------------------"

echo "Checking query frontend querier connection..."
QUERIERS_CONNECTED=$(kubectl -n oculus-01 logs -l microservice=query-frontend,component=mimir --tail=50 2>/dev/null | grep "queriers connected" | tail -1 || echo "not found")
echo "  $QUERIERS_CONNECTED"
if echo "$QUERIERS_CONNECTED" | grep -q "queriers connected"; then
    echo -e "${GREEN}✅ Queriers are connected${NC}"
else
    echo -e "${YELLOW}⚠️  No querier connection info yet${NC}"
fi

echo ""

# Phase 6: Data Directories
echo -e "${BLUE}💾 Phase 6: Data Directories${NC}"
echo "-----------------------------------"

echo "Checking ingester data directory..."
if kubectl -n oculus-01 exec mimir-ingester-0 -- ls -lah /data/ 2>/dev/null; then
    echo -e "${GREEN}✅ Ingester /data directory accessible${NC}"
else
    echo -e "${RED}❌ Cannot access ingester /data directory${NC}"
fi

echo ""
echo "Checking compactor data directory..."
if kubectl -n oculus-01 exec mimir-compactor-0 -- ls -lah /data/ 2>/dev/null; then
    echo -e "${GREEN}✅ Compactor /data directory accessible${NC}"
else
    echo -e "${RED}❌ Cannot access compactor /data directory${NC}"
fi

echo ""

# Phase 7: Resource Usage
echo -e "${BLUE}📊 Phase 7: Resource Usage${NC}"
echo "-----------------------------------"

if kubectl -n oculus-01 top pods 2>/dev/null | grep mimir; then
    echo -e "${GREEN}✅ Resource metrics available${NC}"
else
    echo -e "${YELLOW}⚠️  Metrics server not available or no data yet${NC}"
fi

echo ""

# Summary
echo "===================================="
echo -e "${BLUE}📋 VERIFICATION SUMMARY${NC}"
echo "===================================="
echo ""

PASS_COUNT=0
TOTAL_CHECKS=8

# Check 1: Pods running
if [ "$RUNNING_PODS" -ge 6 ]; then
    echo -e "${GREEN}✅ All pods running${NC}"
    PASS_COUNT=$((PASS_COUNT + 1))
else
    echo -e "${RED}❌ Not all pods running${NC}"
fi

# Check 2: Application started
if [ "$STARTED_COUNT" -ge 6 ]; then
    echo -e "${GREEN}✅ All components started${NC}"
    PASS_COUNT=$((PASS_COUNT + 1))
else
    echo -e "${RED}❌ Not all components started${NC}"
fi

# Check 3: No bad syntax
if [ "$BAD_SYNTAX_COUNT" -eq 0 ]; then
    echo -e "${GREEN}✅ Valid ConfigMap syntax${NC}"
    PASS_COUNT=$((PASS_COUNT + 1))
else
    echo -e "${RED}❌ Invalid ConfigMap syntax${NC}"
fi

# Check 4: No parse errors
if [ "$PARSE_ERRORS" -eq 0 ]; then
    echo -e "${GREEN}✅ No parse errors${NC}"
    PASS_COUNT=$((PASS_COUNT + 1))
else
    echo -e "${RED}❌ Parse errors present${NC}"
fi

# Check 5: No permission errors
if [ "$PERM_ERRORS" -eq 0 ]; then
    echo -e "${GREEN}✅ No permission errors${NC}"
    PASS_COUNT=$((PASS_COUNT + 1))
else
    echo -e "${RED}❌ Permission errors present${NC}"
fi

# Check 6: Low error count
if [ "$CRITICAL_ERRORS" -lt 5 ]; then
    echo -e "${GREEN}✅ Low error count${NC}"
    PASS_COUNT=$((PASS_COUNT + 1))
else
    echo -e "${YELLOW}⚠️  High error count${NC}"
fi

# Check 7: Ingester data accessible
if kubectl -n oculus-01 exec mimir-ingester-0 -- ls /data/ >/dev/null 2>&1; then
    echo -e "${GREEN}✅ Ingester data accessible${NC}"
    PASS_COUNT=$((PASS_COUNT + 1))
else
    echo -e "${RED}❌ Ingester data not accessible${NC}"
fi

# Check 8: Compactor data accessible
if kubectl -n oculus-01 exec mimir-compactor-0 -- ls /data/ >/dev/null 2>&1; then
    echo -e "${GREEN}✅ Compactor data accessible${NC}"
    PASS_COUNT=$((PASS_COUNT + 1))
else
    echo -e "${RED}❌ Compactor data not accessible${NC}"
fi

echo ""
echo "Score: $PASS_COUNT/$TOTAL_CHECKS checks passed"

if [ "$PASS_COUNT" -eq "$TOTAL_CHECKS" ]; then
    echo -e "${GREEN}🎉 All checks passed! Mimir is ready for testing${NC}"
    exit 0
elif [ "$PASS_COUNT" -ge 6 ]; then
    echo -e "${YELLOW}⚠️  Most checks passed, but some issues remain${NC}"
    exit 1
else
    echo -e "${RED}❌ Multiple issues detected, review logs above${NC}"
    exit 1
fi

