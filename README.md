# Mini Shop: microservices with a full CI/CD pipeline

A small shop made of three Python services and a PostgreSQL database, deployed to Kubernetes (Minikube) by Jenkins and monitored with Prometheus and Grafana.

| Service | Port | Job |
| --- | --- | --- |
| `web` | 5000 | The pages customers use. Calls the other two services |
| `catalog` | 5001 | Products and stock |
| `orders` | 5002 | Orders. Asks `catalog` to reserve the stock |

## Folders

- `services/`: code, unit tests and Dockerfile of each service
- `tests/functional/`: Selenium tests
- `k8s/app/`: Deployments, Services, storage and autoscalers
- `k8s/monitoring/`: Prometheus, Grafana and the dashboard
- `load/`: Locust load test
- `Jenkinsfile`: the pipeline
- `jenkins/`: Jenkins settings

## Try it on your computer

```bash
docker compose -f docker-compose.test.yml up --build --wait
docker compose -f docker-compose.test.yml --profile test run --rm selenium
docker compose -f docker-compose.test.yml --profile test down --volumes
```
