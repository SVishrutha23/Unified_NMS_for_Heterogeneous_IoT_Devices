# NMS Unified Network Management System
# Makefile for Docker Compose operations

.PHONY: help up down restart logs clean seed demo status

# Default target
help:
	@echo "NMS Unified Network Management System"
	@echo "====================================="
	@echo ""
	@echo "Available commands:"
	@echo "  make up       - Start all services"
	@echo "  make down     - Stop all services"
	@echo "  make restart  - Restart all services"
	@echo "  make logs     - Show logs from all services"
	@echo "  make clean    - Stop services and remove volumes"
	@echo "  make seed     - Run demo data seeding"
	@echo "  make demo     - Run full demo scenario"
	@echo "  make status   - Show service status"
	@echo ""
	@echo "Service URLs:"
	@echo "  Grafana:      http://localhost:3000 (admin/admin)"
	@echo "  Prometheus:    http://localhost:9090"
	@echo "  Alertmanager: http://localhost:9093"
	@echo "  Alarm API:    http://localhost:8003"

# Start all services
up:
	@echo "Starting NMS services..."
	docker-compose -f deploy/docker-compose.yml up -d
	@echo "Services started. Waiting for initialization..."
	@sleep 10
	@echo "NMS is ready!"
	@echo ""
	@echo "Access URLs:"
	@echo "  Grafana:      http://localhost:3000 (admin/admin)"
	@echo "  Prometheus:    http://localhost:9090"
	@echo "  Alertmanager: http://localhost:9093"
	@echo "  Alarm API:    http://localhost:8003"

# Stop all services
down:
	@echo "Stopping NMS services..."
	docker-compose -f deploy/docker-compose.yml down

# Restart all services
restart: down up

# Show logs from all services
logs:
	docker-compose -f deploy/docker-compose.yml logs -f

# Clean up (stop services and remove volumes)
clean:
	@echo "Cleaning up NMS services and data..."
	docker-compose -f deploy/docker-compose.yml down -v
	docker system prune -f
	@echo "Cleanup completed."

# Run demo data seeding
seed:
	@echo "Running demo data seeding..."
	@if [ -f scripts/seed_demo.sh ]; then \
		chmod +x scripts/seed_demo.sh; \
		./scripts/seed_demo.sh; \
	else \
		echo "Demo script not found. Please ensure scripts/seed_demo.sh exists."; \
	fi

# Run full demo scenario
demo: up
	@echo "Waiting for services to initialize..."
	@sleep 30
	@echo "Running demo scenario..."
	@make seed

# Show service status
status:
	@echo "NMS Service Status:"
	@echo "=================="
	docker-compose -f deploy/docker-compose.yml ps
	@echo ""
	@echo "Service Health Checks:"
	@echo "======================"
	@echo -n "Grafana: "
	@curl -s http://localhost:3000/api/health > /dev/null && echo "✓ Running" || echo "✗ Not accessible"
	@echo -n "Prometheus: "
	@curl -s http://localhost:9090/-/healthy > /dev/null && echo "✓ Running" || echo "✗ Not accessible"
	@echo -n "Alertmanager: "
	@curl -s http://localhost:9093/-/healthy > /dev/null && echo "✓ Running" || echo "✗ Not accessible"
	@echo -n "Alarm Service: "
	@curl -s http://localhost:8003/health > /dev/null && echo "✓ Running" || echo "✗ Not accessible"
	@echo -n "MQTT Broker: "
	@mosquitto_pub -h localhost -p 1883 -t test -m test > /dev/null 2>&1 && echo "✓ Running" || echo "✗ Not accessible"

# Development helpers
dev-logs:
	@echo "Showing logs for development services..."
	docker-compose -f deploy/docker-compose.yml logs -f restconf-poller mqtt-ingestor alarm-service

# Build all custom services
build:
	@echo "Building custom services..."
	docker-compose -f deploy/docker-compose.yml build

# Update services
update: down
	@echo "Updating services..."
	docker-compose -f deploy/docker-compose.yml pull
	docker-compose -f deploy/docker-compose.yml up -d

# Backup data
backup:
	@echo "Creating backup..."
	@mkdir -p backups
	docker run --rm -v nms_postgres_data:/data -v $(PWD)/backups:/backup alpine tar czf /backup/postgres-$(shell date +%Y%m%d-%H%M%S).tar.gz -C /data .
	@echo "Backup created in backups/ directory"

# Restore data
restore:
	@echo "Restoring from backup..."
	@if [ -z "$(BACKUP_FILE)" ]; then \
		echo "Usage: make restore BACKUP_FILE=backups/postgres-YYYYMMDD-HHMMSS.tar.gz"; \
		exit 1; \
	fi
	docker run --rm -v nms_postgres_data:/data -v $(PWD):/backup alpine tar xzf /backup/$(BACKUP_FILE) -C /data
	@echo "Data restored from $(BACKUP_FILE)"

