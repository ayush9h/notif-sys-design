# Notification System

An ongoing project to explore how notification services handle concurrent requests and asynchronous workloads using **FastAPI, NGINX, Docker, RabbitMQ, Dramatiq, and Locust**.

## Tech Stack

<p align="left">
  <img src="https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white" />
  <img src="https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white" />
  <img src="https://img.shields.io/badge/NGINX-009639?style=for-the-badge&logo=nginx&logoColor=white" />
  <img src="https://img.shields.io/badge/Docker-2496ED?style=for-the-badge&logo=docker&logoColor=white" />
  <img src="https://img.shields.io/badge/RabbitMQ-FF6600?style=for-the-badge&logo=rabbitmq&logoColor=white" />
  <img src="https://img.shields.io/badge/Dramatiq-333333?style=for-the-badge" />
  <img src="https://img.shields.io/badge/Locust-00A86B?style=for-the-badge&logo=locust&logoColor=white" />
</p>

## Architecture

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

## Infrastructure

| Component | Description | Port |
|---|---|---|
| NGINX | Reverse proxy and load balancer | 8080 |
| API Instance 1 | FastAPI server | 8001 |
| API Instance 2 | FastAPI server | 8002 |
| API Instance 3 | FastAPI server | 8003 |
| RabbitMQ | Message broker | 5672 |
| Dramatiq Worker | Background task processing | Internal |

All three API containers listen internally on port `8000`.

## Asynchronous Notification Processing

Notification events are routed to separate RabbitMQ queues based on delivery channel.

| Queue | Example events | Consumer |
|---|---|---|
| `email` | User signup, welcome email | Dramatiq |
| `sms` | Subscription alerts, OTP | Dramatiq |

Dramatiq workers process these messages independently of the FastAPI request lifecycle.

## Running the Project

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
curl -X POST http://localhost:8080/sign_up
```

Subscription notification:

```bash
curl -X POST http://localhost:8080/subscribe
```

## Load Testing

Locust is used to simulate concurrent users and evaluate how the API infrastructure handles incoming requests.

The initial experiments focus on:

- Concurrent request handling.
- Request throughput (RPS).
- Response latency (P50, P95, P99).
- Failure rates.
- Load distribution across API instances.



<!-- BENCHMARK-RESULTS:START -->

## Performance & Load Testing

Latest automated Locust benchmark.

**Last run:** 2026-12-27 11:51 UTC

### Test configuration

| Parameter | Value |
|---|---:|
| Endpoint | `POST /sign_up` |
| Target | `http://localhost:8080` |
| Concurrent users | 350 |
| Spawn rate | 10.0 users/sec |
| Duration | 5m |

### Results

| Metric | Result |
|---|---:|
| Total requests | 96,757 |
| Failed requests | 0 |
| Failure rate | 0.00% |
| Requests/sec | 322.29 |
| Average latency | 16.39 ms |
| Median latency | 13.00 ms |
| P50 latency | 13.00 ms |
| P95 latency | 36.00 ms |
| P99 latency | 61.00 ms |
| Maximum latency | 491.79 ms |

### Performance graphs

**P95 Response Time**

![Response time](notif/docs/benchmarks/response-time.png)

**Requests Per Second**

![Requests per second](notif/docs/benchmarks/requests-per-second.png)

**Failures Per Second**

![Failures per second](notif/docs/benchmarks/failures.png)

*Results depend on the machine, network, infrastructure and workload. They represent this specific test run.*

<!-- BENCHMARK-RESULTS:END -->
