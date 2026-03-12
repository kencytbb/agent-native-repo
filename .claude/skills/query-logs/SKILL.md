---
name: query-logs
description: Query local Loki via LogQL HTTP API, format results
trigger: /query-logs
---

# Query Logs Skill

Query the local Loki instance for logs using LogQL.

## Prerequisites

Service must be booted with `--with-observability` flag:
```bash
bash scripts/dev/boot-service.sh <service-path> --with-observability
```

## Steps

1. **Build query**: Construct a LogQL query based on the user's request
2. **Execute**: Query Loki's HTTP API
3. **Format**: Parse and format the results for readability
4. **Analyze**: Identify errors, patterns, or relevant log entries

## API Endpoint

```
GET http://localhost:${LOKI_PORT:-3100}/loki/api/v1/query_range
```

## Common Queries

```bash
# All logs from service container
curl -sG 'http://localhost:3100/loki/api/v1/query_range' \
  --data-urlencode 'query={container="agent-service"}' \
  --data-urlencode 'limit=100' | python3 -m json.tool

# Error logs only
curl -sG 'http://localhost:3100/loki/api/v1/query_range' \
  --data-urlencode 'query={container="agent-service"} |= "ERROR"' \
  --data-urlencode 'limit=50' | python3 -m json.tool

# Logs matching a specific event type
curl -sG 'http://localhost:3100/loki/api/v1/query_range' \
  --data-urlencode 'query={container="agent-service"} | json | event_type="campaign.created"' \
  --data-urlencode 'limit=50' | python3 -m json.tool

# Logs from the last 5 minutes
curl -sG 'http://localhost:3100/loki/api/v1/query_range' \
  --data-urlencode 'query={container="agent-service"}' \
  --data-urlencode 'start='$(date -u -v-5M +%s 2>/dev/null || date -u -d '-5 minutes' +%s) \
  --data-urlencode 'limit=100' | python3 -m json.tool

# LocalStack logs
curl -sG 'http://localhost:3100/loki/api/v1/query_range' \
  --data-urlencode 'query={container="agent-localstack"}' \
  --data-urlencode 'limit=50' | python3 -m json.tool
```

## LogQL Cheat Sheet

| Pattern | Meaning |
|---------|---------|
| `{label="value"}` | Select streams by label |
| `\|= "text"` | Line contains text |
| `!= "text"` | Line does not contain text |
| `\|~ "regex"` | Line matches regex |
| `\| json` | Parse JSON log lines |
| `\| json \| field="value"` | Filter by parsed JSON field |
| `rate({...}[5m])` | Log rate over 5 minutes |
| `count_over_time({...}[1h])` | Count logs over 1 hour |

## Output Format

Format query results as:
```
## Log Query Results

Query: {query}
Time range: {start} to {end}
Results: {count} entries

### Entries
[timestamp] [level] message
[timestamp] [level] message
...

### Summary
- Total entries: N
- Errors: N
- Warnings: N
```
