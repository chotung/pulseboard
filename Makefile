.PHONY: help build up down restart logs clean test dev dev-stop

help: ## Show this help message
	@echo 'Usage: make [target]'
	@echo ''
	@echo 'Available targets:'
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-15s\033[0m %s\n", $$1, $$2}'

build: ## Build all Docker images
	docker-compose build

up: ## Start all services
	docker-compose up -d

down: ## Stop all services
	docker-compose down

restart: down up ## Restart all services

logs: ## Show logs from all services
	docker-compose logs -f

logs-ingest: ## Show logs from Go ingestion service
	docker-compose logs -f ingest-go

logs-analytics: ## Show logs from Python analytics service
	docker-compose logs -f analytics-py

logs-redis: ## Show logs from Redis
	docker-compose logs -f redis

ps: ## Show running services
	docker-compose ps

clean: ## Remove all containers, volumes, and images
	docker-compose down -v --rmi all

test: ## Run tests in both services
	@echo "Running Go tests..."
	cd ingest-go && go test ./...
	@echo "Running Python tests..."
	cd analytics-py && pytest

dev-go: ## Run Go service locally (requires Redis)
	cd ingest-go && go run main.go

dev-py: ## Run Python service locally (requires Redis)
	cd analytics-py && python app.py

dev: ## Run both services locally with Redis (concurrent)
	@echo "Starting Redis..."
	@docker run -d -p 6379:6379 --name pulseboard-redis-dev redis:7-alpine 2>/dev/null || echo "Redis already running"
	@sleep 2
	@echo "Starting Go ingest service on :8080..."
	@cd ingest-go && go run main.go > /tmp/pulseboard-go.log 2>&1 & echo $$! > /tmp/pulseboard-go.pid
	@sleep 1
	@echo "Starting Python analytics service on :5001..."
	@cd analytics-py && PORT=5001 python3 app.py > /tmp/pulseboard-py.log 2>&1 & echo $$! > /tmp/pulseboard-py.pid
	@echo ""
	@echo "✓ All services started!"
	@echo "  - Go Ingest API:      http://localhost:8080/events"
	@echo "  - Python Dashboard:   http://localhost:5001"
	@echo "  - Analytics API:      http://localhost:5001/api/stats"
	@echo ""
	@echo "Logs:"
	@echo "  tail -f /tmp/pulseboard-go.log"
	@echo "  tail -f /tmp/pulseboard-py.log"
	@echo ""
	@echo "To stop: make dev-stop"

dev-stop: ## Stop locally running services
	@echo "Stopping services..."
	@if [ -f /tmp/pulseboard-go.pid ]; then kill $$(cat /tmp/pulseboard-go.pid) 2>/dev/null || true; rm /tmp/pulseboard-go.pid; fi
	@if [ -f /tmp/pulseboard-py.pid ]; then kill $$(cat /tmp/pulseboard-py.pid) 2>/dev/null || true; rm /tmp/pulseboard-py.pid; fi
	@docker stop pulseboard-redis-dev 2>/dev/null && docker rm pulseboard-redis-dev 2>/dev/null || true
	@echo "✓ All services stopped"

redis: ## Start only Redis for local development
	docker run -d -p 6379:6379 --name pulseboard-redis-dev redis:7-alpine

redis-stop: ## Stop local Redis container
	docker stop pulseboard-redis-dev && docker rm pulseboard-redis-dev

rebuild: ## Rebuild and restart all services
	docker-compose down
	docker-compose build --no-cache
	docker-compose up -d

health: ## Check health of all services
	@echo "Checking service health..."
	@curl -sf -X POST http://localhost:8080/events -H "Content-Type: application/json" -d '{"timestamp":"2024-01-01T00:00:00Z","level":"info","message":"health"}' > /dev/null && echo "✓ Ingest API is healthy" || echo "✗ Ingest API is down"
	@curl -sf http://localhost:5001/health && echo "✓ Analytics API is healthy" || echo "✗ Analytics API is down"

demo: ## Send a test event to the system
	@curl -X POST http://localhost:8080/events \
		-H "Content-Type: application/json" \
		-d '{"timestamp":"'$$(date -u +"%Y-%m-%dT%H:%M:%SZ")'","level":"info","message":"Demo event from Makefile"}' \
		&& echo "" && echo "✓ Event sent! View at http://localhost:5001"
