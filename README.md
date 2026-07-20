Log & Metrics Analytics Platform

- **Go service (Ingest API):** Accepts log/metric events over HTTP, validates them, and stores them fast using goroutines and batched writes.
- **Python service (Analytics + Dashboard):** Reads the stored data, computes stats and anomaly detection, and serves a dashboard.
- **Glue:** Docker Compose, a shared database (PostgreSQL), and optionally Redis or gRPC for service-to-service communication.