# Notification System | Load Balancing & Performance Testing

An ongoing project to explore how notification services can handle concurrent requests using **multiple FastAPI instances, NGINX load balancing, Docker, and Locust**.

## Tech Stack

<p align="left">
  <img src="https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white" />
  <img src="https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white" />
  <img src="https://img.shields.io/badge/NGINX-009639?style=for-the-badge&logo=nginx&logoColor=white" />
  <img src="https://img.shields.io/badge/Docker-2496ED?style=for-the-badge&logo=docker&logoColor=white" />
  <img src="https://img.shields.io/badge/Locust-00A86B?style=for-the-badge&logo=locust&logoColor=white" />
</p>

## Architecture (In Progress)

The current setup consists of three independent FastAPI server instances running in Docker containers, with NGINX acting as the reverse proxy and load balancer.

![Notification System Architecture](https://github.com/user-attachments/assets/ef3ea817-6fb1-491f-b62e-0b255e33528a)

### Request Flow

1. Client sends requests to the NGINX endpoint.
2. NGINX receives incoming traffic on port `8080`.
3. The load balancer distributes requests across three FastAPI instances.
4. Each instance processes the request independently.
5. The response is returned to the client through NGINX.

### Current Infrastructure

| Component      | Description                     | Port |
| -------------- | ------------------------------- | ---- |
| NGINX          | Reverse proxy and load balancer | 8080 |
| API Instance 1 | FastAPI server                  | 8001 |
| API Instance 2 | FastAPI server                  | 8002 |
| API Instance 3 | FastAPI server                  | 8003 |

All three API containers listen internally on port `8000`.
