#!/bin/bash

set -e

# Colors
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
BLUE='\033[0;34m'
NC='\033[0m'

echo -e "${BLUE}🧪 MIMIR END-TO-END TEST${NC}"
echo "========================"
echo ""

# Step 1: Port forward to distributor
echo "📡 Setting up port forward to distributor..."
kubectl -n oculus-01 port-forward svc/mimir-distributor 8080:8080 >/dev/null 2>&1 &
PF_DISTRIBUTOR_PID=$!
sleep 3

# Check if port forward worked
if ! nc -z localhost 8080 2>/dev/null; then
    echo -e "${RED}❌ Failed to establish port forward to distributor${NC}"
    kill $PF_DISTRIBUTOR_PID 2>/dev/null || true
    exit 1
fi

echo -e "${GREEN}✅ Port forward established${NC}"
echo ""

# Step 2: Send test metric
echo "📤 Sending test metric..."
TIMESTAMP=$(date +%s)000
TEST_ID=$(date +%s)

RESPONSE=$(curl -s -w "\n%{http_code}" -X POST http://localhost:8080/api/v1/push \
  -H "Content-Type: application/json" \
  -H "X-Scope-OrgID: test" \
  -d "{
    \"series\": [{
      \"labels\": [
        {\"name\":\"__name__\",\"value\":\"mimir_e2e_test\"},
        {\"name\":\"job\",\"value\":\"verification\"},
        {\"name\":\"test_id\",\"value\":\"$TEST_ID\"}
      ],
      \"samples\": [{\"timestamp\":$TIMESTAMP,\"value\":42.5}]
    }]
  }")

HTTP_CODE=$(echo "$RESPONSE" | tail -1)

if [ "$HTTP_CODE" = "200" ]; then
    echo -e "${GREEN}✅ Test metric sent successfully (HTTP 200)${NC}"
    echo "   Timestamp: $TIMESTAMP"
    echo "   Test ID: $TEST_ID"
else
    echo -e "${RED}❌ Failed to send metric (HTTP $HTTP_CODE)${NC}"
    echo "Response: $RESPONSE"
    kill $PF_DISTRIBUTOR_PID 2>/dev/null || true
    exit 1
fi

echo ""

# Step 3: Wait for ingestion
echo "⏳ Waiting 5 seconds for ingestion..."
sleep 5

# Step 4: Check ingester logs
echo "🔍 Checking ingester logs..."
INGESTER_LOGS=$(kubectl -n oculus-01 logs mimir-ingester-0 --tail=30 2>/dev/null | grep -i "sample\|series" || echo "")
if [ -n "$INGESTER_LOGS" ]; then
    echo -e "${GREEN}✅ Ingester shows activity${NC}"
    echo "$INGESTER_LOGS" | tail -3
else
    echo -e "${YELLOW}⚠️  No obvious ingester activity in recent logs${NC}"
fi

echo ""

# Step 5: Check data directory
echo "💾 Checking ingester data directory..."
DATA_DIR=$(kubectl -n oculus-01 exec mimir-ingester-0 -- ls -la /data/ 2>/dev/null || echo "")
if echo "$DATA_DIR" | grep -q "tsdb\|wal"; then
    echo -e "${GREEN}✅ TSDB/WAL directories exist${NC}"
else
    echo -e "${YELLOW}⚠️  TSDB directories not yet created (may take time)${NC}"
fi

echo ""

# Step 6: Switch to query frontend
echo "🔄 Switching port forward to query frontend..."
kill $PF_DISTRIBUTOR_PID 2>/dev/null || true
sleep 2

kubectl -n oculus-01 port-forward svc/mimir-query-frontend 8081:8080 >/dev/null 2>&1 &
PF_QUERY_PID=$!
sleep 3

if ! nc -z localhost 8081 2>/dev/null; then
    echo -e "${RED}❌ Failed to establish port forward to query frontend${NC}"
    exit 1
fi

echo -e "${GREEN}✅ Port forward to query frontend established${NC}"
echo ""

# Step 7: Query the metric
echo "🔍 Querying test metric..."
QUERY_RESPONSE=$(curl -s "http://localhost:8081/prometheus/api/v1/query?query=mimir_e2e_test")

# Pretty print the response
echo "$QUERY_RESPONSE" | jq '.' 2>/dev/null || echo "$QUERY_RESPONSE"

# Check if query was successful
STATUS=$(echo "$QUERY_RESPONSE" | jq -r '.status' 2>/dev/null || echo "unknown")
RESULT_COUNT=$(echo "$QUERY_RESPONSE" | jq -r '.data.result | length' 2>/dev/null || echo "0")

echo ""

if [ "$STATUS" = "success" ] && [ "$RESULT_COUNT" -gt 0 ]; then
    VALUE=$(echo "$QUERY_RESPONSE" | jq -r '.data.result[0].value[1]' 2>/dev/null || echo "unknown")
    echo -e "${GREEN}🎉 SUCCESS! Metric ingested and queried correctly${NC}"
    echo "   Status: $STATUS"
    echo "   Result count: $RESULT_COUNT"
    echo "   Value: $VALUE (expected: 42.5)"
    
    if [ "$VALUE" = "42.5" ]; then
        echo -e "${GREEN}   ✅ Value matches expected!${NC}"
        TEST_RESULT=0
    else
        echo -e "${YELLOW}   ⚠️  Value doesn't match exactly${NC}"
        TEST_RESULT=1
    fi
else
    echo -e "${RED}❌ Query did not return expected results${NC}"
    echo "   Status: $STATUS"
    echo "   Result count: $RESULT_COUNT"
    
    if [ "$RESULT_COUNT" -eq 0 ]; then
        echo ""
        echo "   Possible causes:"
        echo "   - Metric not yet indexed (wait longer)"
        echo "   - Multi-tenancy header mismatch"
        echo "   - Ingester not flushing to queryable storage"
    fi
    TEST_RESULT=1
fi

# Cleanup
kill $PF_QUERY_PID 2>/dev/null || true
pkill -f "port-forward.*mimir" 2>/dev/null || true

echo ""
echo "========================"
echo -e "${BLUE}📊 TEST SUMMARY${NC}"
echo "========================"

if [ $TEST_RESULT -eq 0 ]; then
    echo -e "${GREEN}✅ End-to-end test PASSED${NC}"
    echo ""
    echo "Next steps:"
    echo "  - Load test with realistic metric volume"
    echo "  - Set up Grafana dashboards"
    echo "  - Configure alerting"
else
    echo -e "${YELLOW}⚠️  End-to-end test completed with warnings${NC}"
    echo ""
    echo "Review:"
    echo "  - Check component logs for details"
    echo "  - Verify multi-tenancy settings"
    echo "  - Allow more time for data to be queryable"
fi

exit $TEST_RESULT

