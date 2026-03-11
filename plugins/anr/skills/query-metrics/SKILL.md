---
name: query-metrics
description: Query local Prometheus via PromQL HTTP API, format results
trigger: /query-metrics
---

# Query Metrics Skill

Query the local Prometheus instance for metrics using PromQL.

## Prerequisites

Service must be booted with `--with-observability` flag:
```bash
bash scripts/dev/boot-service.sh <service-path> --with-observability
```

## Steps

1. **Build query**: Construct a PromQL query based on the user's request
2. **Execute**: Query Prometheus's HTTP API
3. **Format**: Parse and format the results for readability
4. **Analyze**: Identify trends, anomalies, or threshold violations

## API Endpoint

```
GET http://localhost:${PROMETHEUS_PORT:-9090}/api/v1/query
GET http://localhost:${PROMETHEUS_PORT:-9090}/api/v1/query_range
```

## Common Queries

```bash
# Instant query — current value of a metric
curl -sG 'http://localhost:9090/api/v1/query' \
  --data-urlencode 'query=up' | python3 -m json.tool

# Range query — metric over time
curl -sG 'http://localhost:9090/api/v1/query_range' \
  --data-urlencode 'query=up' \
  --data-urlencode 'start='$(date -u -v-1H +%s 2>/dev/null || date -u -d '-1 hour' +%s) \
  --data-urlencode 'end='$(date -u +%s) \
  --data-urlencode 'step=15s' | python3 -m json.tool

# Request rate (if service exposes HTTP metrics)
curl -sG 'http://localhost:9090/api/v1/query' \
  --data-urlencode 'query=rate(http_requests_total[5m])' | python3 -m json.tool

# Request latency percentiles
curl -sG 'http://localhost:9090/api/v1/query' \
  --data-urlencode 'query=histogram_quantile(0.95, rate(http_request_duration_seconds_bucket[5m]))' | python3 -m json.tool

# Available metrics (all metric names)
curl -sG 'http://localhost:9090/api/v1/label/__name__/values' | python3 -m json.tool

# Service health over time
curl -sG 'http://localhost:9090/api/v1/query_range' \
  --data-urlencode 'query=up{job="service"}' \
  --data-urlencode 'start='$(date -u -v-30M +%s 2>/dev/null || date -u -d '-30 minutes' +%s) \
  --data-urlencode 'end='$(date -u +%s) \
  --data-urlencode 'step=30s' | python3 -m json.tool
```

## PromQL Cheat Sheet

| Pattern | Meaning |
|---------|---------|
| `metric_name` | Instant value |
| `metric_name{label="value"}` | Filter by label |
| `rate(metric[5m])` | Per-second rate over 5 minutes |
| `increase(metric[1h])` | Total increase over 1 hour |
| `sum(metric) by (label)` | Aggregate by label |
| `histogram_quantile(0.95, ...)` | 95th percentile |
| `avg_over_time(metric[5m])` | Average over time window |
| `max_over_time(metric[5m])` | Maximum over time window |

## Output Format

Format query results as:
```
## Metric Query Results

Query: {query}
Time range: {start} to {end}

### Values
| Timestamp | Value |
|-----------|-------|
| ...       | ...   |

### Summary
- Current: {value}
- Min: {min}
- Max: {max}
- Avg: {avg}
```
