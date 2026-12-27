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

![Notification System Architecture](https://github.com/user-attachments/assets/283c3808-daf3-4ed9-a3c5-98049deaae55)

### Request Flow

1. Client sends a notification request to the NGINX endpoint.
2. NGINX receives incoming traffic on port `8080`.
3. NGINX distributes requests across three FastAPI instances.
4. FastAPI validates the request and publishes a notification task to RabbitMQ.
5. RabbitMQ routes the task to the appropriate queue.
6. Dramatiq workers consume messages and process notification tasks asynchronously.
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

### Load Testing

Locust is used to simulate concurrent users and evaluate how the API infrastructure handles incoming requests.

The initial experiments focus on:

- Concurrent request handling.
- Request throughput (RPS).
- Response latency (P50, P95, P99).
- Failure rates.
- Load distribution across API instances.



<!-- BENCHMARK-RESULTS:START -->

### Performance & Load Testing

Automated load testing using [Locust](https://locust.io/).

**Last benchmark:** 2026-12-27 17:01 UTC

### Test Configuration

| Parameter | Value |
|---|---:|
| Endpoints | `POST /v1/signup`, `POST /v1/subscribe` |
| Target | `http://localhost:8080` |
| Concurrent users | 250 |
| Spawn rate | 10 users/sec |
| Duration per test | 5m |
| Load testing tool | Locust |

### Performance Comparison

| Users | Requests | Failures | Failure Rate | Req/sec | Avg Latency | P50 | P95 | P99 |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 250 | 129,040 | 0 | 0.00% | 430.66 | 43.82 ms | 39.00 ms | 100.00 ms | 140.00 ms |

### Performance Graphs


### 250 Concurrent Users

| Performance Metric | Graph |
|---|---|
| P95 Response Time | ![P95 Response Time](notif/docs/benchmarks/response-time-250-users.png) |
| Requests Per Second | ![Requests Per Second](notif/docs/benchmarks/requests-per-second-250-users.png) |
| Failures Per Second | ![Failures Per Second](notif/docs/benchmarks/failures-250-users.png) |


*These benchmarks are measurements of a specific environment and should not be treated as universal performance guarantees.*

<!-- BENCHMARK-RESULTS:END -->
