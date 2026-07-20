.PHONY: help build up down restart logs clean test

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
	@curl -sf http://localhost:8080/health && echo "✓ Ingest API is healthy" || echo "✗ Ingest API is down"
	@curl -sf http://localhost:5000/health && echo "✓ Analytics API is healthy" || echo "✗ Analytics API is down"

demo: ## Send a test event to the system
	curl -X POST http://localhost:8080/events \
		-H "Content-Type: application/json" \
		-d '{"user_id":"demo_user","event_type":"page_view","page":"/demo","timestamp":"'$$(date -u +"%Y-%m-%dT%H:%M:%SZ")'"}' \
		&& echo ""
