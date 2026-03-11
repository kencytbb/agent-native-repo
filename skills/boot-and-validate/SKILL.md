---
name: boot-and-validate
description: Boot a service with LocalStack, poll health endpoint, report status
trigger: /boot-service
---

# Boot and Validate Skill

Boot a service in an isolated Docker environment and validate it starts correctly.

## Steps

1. **Identify service**: Determine the service path from the user's request or current working directory
2. **Boot service**: Run `bash scripts/dev/boot-service.sh <service-path> --with-observability`
3. **Wait for health**: Poll the service health endpoint until it responds (max 60s)
4. **Validate**: Check that the service is responding correctly
5. **Report**: Print status with connection details

## Commands

```bash
# Boot a service
bash scripts/dev/boot-service.sh backend-services/tc-mx-growth-svc

# Boot with observability stack (Loki + Prometheus)
bash scripts/dev/boot-service.sh backend-services/tc-mx-growth-svc --with-observability

# Check service health
curl -s http://localhost:8080/health

# Check LocalStack health
curl -s http://localhost:4566/_localstack/health

# Teardown
bash scripts/dev/teardown-service.sh <project-name>
```

## Health Check

```bash
# Poll until healthy (timeout 60s)
for i in $(seq 1 12); do
  if curl -sf http://localhost:8080/health >/dev/null 2>&1; then
    echo "Service is healthy"
    break
  fi
  echo "Waiting for service... ($i/12)"
  sleep 5
done
```

## Report Format

```
## Boot Report — {service-path}

- Status: HEALTHY / UNHEALTHY / TIMEOUT
- Service URL: http://localhost:8080
- LocalStack URL: http://localhost:4566
- Loki URL: http://localhost:3100 (if --with-observability)
- Prometheus URL: http://localhost:9090 (if --with-observability)
- Project Name: {project-name}
- Teardown: bash scripts/dev/teardown-service.sh {project-name}
```

## Service Types

- **ECS/Docker**: Full service container + LocalStack
- **Serverless**: LocalStack only (use `sls invoke local` for function testing)

The service type is auto-detected from `repo-manifest.yaml`.
