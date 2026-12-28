<h2 align="center">Notification System</h2>

<p align="center">An ongoing project to explore how notification services handle concurrent requests and asynchronous workloads.
</p>
<p align="center">

  <img src="https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white" />
  <img src="https://img.shields.io/badge/NGINX-009639?style=for-the-badge&logo=nginx&logoColor=white" />
  <img src="https://img.shields.io/badge/Docker-2496ED?style=for-the-badge&logo=docker&logoColor=white" />
  <img src="https://img.shields.io/badge/RabbitMQ-FF6600?style=for-the-badge&logo=rabbitmq&logoColor=white" />
  <img src="https://img.shields.io/badge/Locust-00A86B?style=for-the-badge&logo=locust&logoColor=white" />
</p>

### Architecture

The system currently uses three independent FastAPI instances behind an NGINX load balancer. RabbitMQ handles asynchronous notification events, while Dramatiq workers consume and process queued tasks.

![Notification System Architecture](https://github.com/user-attachments/assets/0c3f0957-fa09-497c-9d37-594a4079ec65)

### Request Flow

1. Client sends a notification request to the NGINX endpoint.
2. NGINX receives incoming traffic on port `8080`.
3. NGINX distributes requests across three FastAPI instances.
4. FastAPI validates the request, saves the notification in PostgreSQL as `pending`, and publishes a task to RabbitMQ.
5. RabbitMQ routes the task to the appropriate queue.
6. Dramatiq workers lock the notification's row, send it, and mark it `sent`. A duplicate message waits for the lock, then is skipped.
7. The API returns an HTTP `202 Accepted` response without waiting for notification processing to finish.



### Prerequisites

- Docker Desktop
- Docker Compose

### Start services

```bash
docker compose up -d --build
```

### Test notification endpoints

Signup notification:

```bash
curl -X POST http://localhost:8080/v1/user/signup \
  -H 'Content-Type: application/json' \
  -d '{"user_id": "dummy-1234", "email": "test@example.com"}'
```

Subscription notification:

```bash
curl -X POST http://localhost:8080/v1/user/subscribe \
  -H 'Content-Type: application/json' \
  -d '{"user_id": "dummy-1234", "phone": "+91 999999999"}'
```

A repeated request for the same event, user and recipient is accepted but sent only once.

### Monitoring

Connection pool, open connections, lock waits and notification counts (blocked on the public NGINX port):

```bash
curl http://localhost:8001/health/db
```

### Tests

With the services running, from `notif/`:

```bash
uv run pytest tests
```

### Load Testing

Locust is used to simulate concurrent users and evaluate how the API infrastructure handles incoming requests.

The initial experiments focus on:

- Concurrent request handling.
- Request throughput (RPS).
- Response latency (P50, P95, P99).
- Failure rates.
- Load distribution across API instances.



<!-- BENCHMARK-RESULTS:START -->

## Performance & Load Testing

Automated load testing using [Locust](https://locust.io/).

**Last benchmark:** 2026-12-28 16:51 UTC

### Test Configuration

| Parameter | Value |
|---|---:|
| Endpoints | `POST /v1/signup`, `POST /v1/subscribe` |
| Target | `http://localhost:8080` |
| Concurrent users | 100, 175, 250 |
| Spawn rate | 10 users/sec |
| Duration per test | 5m |
| Load testing tool | Locust |

### Performance Comparison

| Users | Requests | Failures | Failure Rate | Req/sec | Avg Latency | P50 | P95 | P99 |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 100 | 56,394 | 0 | 0.00% | 188.94 | 20.05 ms | 17.00 ms | 40.00 ms | 55.00 ms |
| 175 | 94,755 | 1 | 0.00% | 316.07 | 37.57 ms | 26.00 ms | 94.00 ms | 190.00 ms |
| 250 | 99,401 | 0 | 0.00% | 331.58 | 221.74 ms | 220.00 ms | 340.00 ms | 430.00 ms |

### Performance Graph

![P95 response time, requests per second and failures per second for each user level](notif/docs/benchmarks/benchmark.png)

*These benchmarks are measurements of a specific environment and should not be treated as universal performance guarantees.*

<!-- BENCHMARK-RESULTS:END -->
