# Self-Hosted LLM Serving Platform

### A Centralized, CPU-Based LLM Infrastructure with Team-Level Authentication, Rate Limiting, Token Quotas, Usage Tracking and Monitoring.

![Python](https://img.shields.io/badge/Python-3.x-blue?logo=python)
![FastAPI](https://img.shields.io/badge/FastAPI-API-009688?logo=fastapi)
![Redis](https://img.shields.io/badge/Redis-Usage%20Tracking-red?logo=redis)
![Prometheus](https://img.shields.io/badge/Prometheus-Monitoring-orange?logo=prometheus)
![Grafana](https://img.shields.io/badge/Grafana-Dashboard-F46800?logo=grafana)
![Docker](https://img.shields.io/badge/Docker-Containerized-2496ED?logo=docker)
![LLM](https://img.shields.io/badge/LLM-Self--Hosted-purple)

## Overview

The Self-Hosted LLM Serving Platform is an infrastructure project designed to provide centralized access to locally hosted Large Language Models (LLMs) through a unified internal API.

Instead of relying entirely on external AI API providers, this platform runs a quantized language model locally using **llama.cpp** and exposes it through an API gateway.

Multiple teams and applications can access the same model while maintaining independent API keys, request limits, monthly token quotas and usage records.

The platform also integrates Prometheus and Grafana to monitor application performance, request throughput, response latency and estimated infrastructure costs per team.

The current implementation runs on a single CPU-based machine without requiring a dedicated GPU.

## Key Features

- **Self-Hosted LLM:** Runs Qwen2.5-0.5B-Instruct locally using llama.cpp.
- **Centralized API Gateway:** Provides a unified API for multiple teams and applications.
- **Team-Based Authentication:** Uses individual API keys with SHA-256 hashed credentials.
- **Rate Limiting:** Enforces independent requests-per-minute limits for each team.
- **Monthly Token Quotas:** Tracks and restricts token consumption according to team-level limits.
- **Usage Tracking:** Maintains usage records for monitoring and quota management.
- **Cost Attribution:** Estimates infrastructure costs based on each team's share of total token consumption.
- **Performance Monitoring:** Uses Prometheus for application metrics collection.
- **Grafana Dashboard:** Visualizes latency, throughput and estimated team-level costs.
- **Load Testing:** Evaluates inference performance under different concurrent user loads.
- **Docker Deployment:** Runs the platform using Docker Compose.

## System Architecture

```mermaid
flowchart LR
    A[Team Applications] --> G[API Gateway]
    G --> M[llama.cpp Model Server]
    M --> Q[Qwen2.5-0.5B-Instruct]

    G <--> R[(Redis)]
    P[Prometheus] --> G
    F[Grafana Dashboard] --> P

    R --> U[Usage Tracking]
    U --> C[Team Cost Attribution]
```

### Architecture Components

| Component | Responsibility |
|---|---|
| Team Applications | Send requests to the centralized LLM API |
| API Gateway | Handles authentication, request validation, rate limits and quotas |
| llama.cpp | Provides local LLM inference |
| Qwen2.5-0.5B-Instruct | Generates responses to user prompts |
| Redis | Manages rate limits, quotas and usage records |
| Prometheus | Collects application performance metrics |
| Grafana | Visualizes monitoring data and dashboards |

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Backend development and automation |
| FastAPI | API gateway and HTTP endpoints |
| llama.cpp | Local LLM inference engine |
| Qwen2.5-0.5B-Instruct | Quantized language model |
| Redis | Rate limiting, quota management and usage tracking |
| Prometheus | Metrics collection |
| Grafana | Monitoring and visualization |
| Docker | Containerization |
| Docker Compose | Multi-service orchestration |
| Pytest | Automated testing |
| Ruff | Code quality and linting |

## How the Platform Works

### 1. Team Authentication

Each team accesses the platform using its assigned API key.

The gateway validates incoming credentials against the SHA-256 hashes stored in `teams.json`.

This provides separate access credentials and usage policies for different teams.

### 2. Rate Limiting

Each team has an independent requests-per-minute limit.

The gateway checks the current request count before allowing a request to proceed.

If the team exceeds its configured limit, the API returns:

`HTTP 429 - Too Many Requests`

### 3. Monthly Token Quotas

The platform maintains separate monthly token quotas for each team.

Before sending a request to the model, the gateway reserves an estimated token amount. After inference, the reservation is corrected using the actual usage information available to the implementation.

This approach helps reduce quota overshooting during parallel requests.

The current reservation mechanism uses a character-based estimate rather than a model-specific tokenizer.

### 4. Local LLM Inference

After successful authentication and quota validation, the API gateway forwards the request to the locally hosted Qwen2.5-0.5B-Instruct model through llama.cpp.

The model generates a response without depending on an external hosted LLM API.

### 5. Monitoring and Cost Attribution

Prometheus collects application performance metrics, and Grafana presents them through a dedicated dashboard.

The platform also estimates infrastructure costs for individual teams based on their token consumption.

## Team Configuration

The platform supports different usage policies for different teams.

| Team | Demo API Key | Requests/Minute | Tokens/Month |
|---|---|---:|---:|
| Support | `demo-support-key` | 30 | 200,000 |
| Marketing | `demo-marketing-key` | 10 | 50,000 |
| Tiny | `demo-tiny-key` | 3 | 1,000 |

**Important:** These are public demonstration credentials. Replace them before exposing the platform to external networks.

Team API keys are stored as SHA-256 hashes in `teams.json`.

After editing team configurations, restart the gateway to apply the changes.

## Installation and Setup

### Prerequisites

- Python 3.x
- Docker
- Docker Compose
- Redis
- Sufficient CPU and RAM for local model inference

### 1. Clone the Repository

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
cd YOUR_PROJECT_FOLDER
```

### 2. Start the Platform

Run the following command:

```bash
docker compose up --build
```

Docker Compose starts the required services, including the API gateway, Redis, model server, Prometheus and Grafana.

**Note:** The first run downloads the required model and dependencies, which may take some time and several GB of disk space.

### 3. Access the API Documentation

FastAPI Swagger UI:

http://localhost:8080/docs

### 4. Access the Grafana Dashboard

Grafana:

http://localhost:3001

Navigate to:

**Dashboards → LLM Platform**

### 5. Send a Test Prompt

Run the chat script:

```bash
python scripts/chat.py "What is Redis?"
```

The request is sent through the platform and processed by the locally hosted LLM.

## Performance Benchmark and Load Testing

The platform was benchmarked under different concurrent user loads to evaluate response latency, time to first token, token generation throughput and request reliability.

### Benchmark Results

| Users | TTFT p95 (s) | Latency p50 (s) | Latency p95 (s) | Tokens/s | Errors |
|---:|---:|---:|---:|---:|---:|
| 1 | 2.14 | 3.32 | 3.49 | 18.1 | 0% |
| 4 | 3.43 | 3.48 | 4.65 | 61.4 | 0% |
| 8 | 6.22 | 5.28 | 7.55 | 79.8 | 0% |

### Benchmark Environment

| Configuration | Details |
|---|---|
| CPU | AMD Ryzen 5 8645HS |
| RAM | 16 GB |
| GPU | Not used |
| Model | Qwen2.5-0.5B-Instruct Q4_K_M |
| Inference Engine | llama.cpp |
| Deployment | Docker |
| CPU Threads | 6 |
| Parallel Slots | 2 |
| Test Date | December 27, 2026 |
| Test Size | 8–24 requests per concurrency level |

### Performance Analysis

**1. Throughput**

Aggregate token generation throughput increased from 18.1 tokens/s at one concurrent user to 79.8 tokens/s at eight concurrent users.

**2. Response Latency**

Latency increased as the number of concurrent users increased, reflecting additional contention and waiting time during inference.

**3. Time to First Token**

The p95 TTFT increased from 2.14 seconds at one user to 6.22 seconds at eight users.

**4. Request Reliability**

All tested concurrency levels recorded a 0% error rate.

**5. CPU-Based Inference**

The benchmark demonstrates that the platform can serve multiple concurrent requests without requiring a dedicated GPU.

**Benchmark Note:** These are small-scale test results based on 8–24 requests per concurrency level. They should not be treated as large-scale production capacity measurements.

## Cost Estimation

The platform estimates infrastructure costs for individual teams based on their share of total token consumption over the last hour.

### Cost Allocation Formula

```text
Team Cost =
(Server Cost Per Hour × Team Tokens)
÷ Total Tokens
```

The server cost is configurable using:

```env
SERVER_COST_PER_HOUR=0.05
```

The default value of $0.05 per hour is a demonstration placeholder, not an actual infrastructure pricing quote.

## Engineering Decisions and Trade-offs

### 1. Custom API Gateway Instead of LiteLLM

A custom gateway was implemented instead of using LiteLLM to understand the internal implementation of authentication, rate limiting, quota management and usage metering.

**Trade-off:** More control and learning opportunities, but additional development and maintenance responsibilities.

### 2. llama.cpp for CPU-Based Inference

llama.cpp was selected to run a quantized language model locally without requiring a dedicated GPU.

The Qwen2.5-0.5B-Instruct Q4_K_M model provides a lightweight setup suitable for CPU-based experimentation.

**Trade-off:** Lower hardware requirements, but limited model capacity and inference performance compared with larger GPU-based deployments.

### 3. Quota Reservation Strategy

The gateway reserves estimated token usage before model execution and corrects the reservation after the response.

This helps reduce quota overshooting when multiple requests execute simultaneously.

**Trade-off:** The current estimation is character-based rather than tokenizer-based, so it is not perfectly accurate.

### 4. Fixed-Window Rate Limiting

The platform uses fixed one-minute rate-limit windows.

**Trade-off:** Simple to implement and monitor, but requests can burst around window boundaries.

### 5. Failure Handling

If the gateway crashes during an active request, the reserved quota may remain charged.

**Trade-off:** The current implementation prioritizes straightforward quota enforcement over complete reservation recovery.

## Automated Testing

The project includes automated testing using Pytest and code-quality checks using Ruff.

The model server is mocked during testing, allowing gateway functionality to be validated without requiring actual LLM inference.

### Install Development Dependencies

```bash
pip install -r requirements-dev.txt
```

### Run Ruff

```bash
ruff check .
```

### Run Pytest

```bash
pytest -q
```

**Testing Note:** Redis is required for the tests. The test suite uses Redis database 2 and clears its data, so avoid using that database for other applications.

## Current Limitations

The current implementation is a single-machine CPU-based deployment.

The following capabilities are not included in the current version:

- GPU-based inference using vLLM.
- Kubernetes orchestration.
- Horizontal autoscaling.
- Terraform-based infrastructure provisioning.
- Multi-machine distributed inference.
- Production-grade distributed serving.

The platform is currently intended as an infrastructure learning and demonstration project rather than a production-scale distributed LLM serving system.

## Future Improvements

- Integrate vLLM for GPU-based inference.
- Introduce Kubernetes for container orchestration.
- Implement horizontal autoscaling.
- Add accurate token counting using model-specific tokenizers.
- Improve quota recovery after failed or interrupted requests.
- Implement distributed rate limiting.
- Introduce advanced authentication and secret management.
- Add more detailed monitoring and alerting.
- Support multiple models through a unified gateway.
- Implement distributed multi-node LLM serving.

## Learning Outcomes

Through this project, I gained practical experience with:

- Self-hosted Large Language Models.
- LLM inference infrastructure.
- API gateway architecture.
- Team-based authentication and access control.
- Rate limiting and quota enforcement.
- Redis-based usage tracking.
- Observability using Prometheus and Grafana.
- Infrastructure cost attribution.
- CPU-based model inference.
- Docker-based service orchestration.
- Performance benchmarking and load testing.
- Automated testing and code quality.

## Author

**Rohan Kamble**

GitHub: https://github.com/rohankamble1307

---

*Built to explore the infrastructure, reliability, monitoring and cost-management challenges involved in serving Large Language Models locally.*
