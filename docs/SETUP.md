# NMS Setup Guide

## Prerequisites

- Ubuntu 20.04+ (or compatible Linux distribution)
- Docker 20.10+
- Docker Compose 2.0+
- Make (optional, for convenience commands)
- Git

## Quick Start

1. **Clone the repository:**
   ```bash
   git clone <repository-url>
   cd nms
   ```

2. **Start the services:**
   ```bash
   make up
   ```
   Or manually:
   ```bash
   docker-compose -f deploy/docker-compose.yml up -d
   ```

3. **Access the services:**
   - Grafana: http://localhost:3000 (admin/admin)
   - Prometheus: http://localhost:9090
   - Alertmanager: http://localhost:9093
   - Alarm Service API: http://localhost:8003

## Configuration

### Environment Variables

Create a `.env` file in the project root:

```bash
# Database
POSTGRES_PASSWORD=nms_password

# Grafana
GRAFANA_PASSWORD=admin

# Service URLs (for development)
MQTT_BROKER=mqtt://localhost:1883
ALARM_SERVICE_URL=http://localhost:8003
```

### Device Inventory

Edit `inventory/devices.csv` to add your devices:

```csv
device_id,type,address,auth,extra
my-gateway,RESTCONF,https://10.0.0.5:443,"user:pass","yang_paths=/ietf-interfaces:interfaces/interface;/ietf-system:system"
my-ap,SNMP,10.0.0.20,"v2c:public","oids=1.3.6.1.2.1.1.3.0;1.3.6.1.2.1.2.2.1.8.1"
my-sensor,MQTT,mqtt://broker:1883,"","topics=telemetry/my-sensor/#"
```

### Prometheus Configuration

The system automatically generates Prometheus targets from the inventory. Customize alert rules in `config/prometheus/rules/alerts.yml`.

### Grafana Dashboards

Dashboards are automatically provisioned from the `dashboards/` directory. Customize or add new dashboards as needed.

## Service Architecture

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   RESTCONF      │    │      SNMP       │    │      MQTT       │
│   Poller        │    │   Exporter      │    │   Ingestor      │
│   (Port 8001)   │    │   (Port 9116)   │    │   (Port 8002)   │
└─────────┬───────┘    └─────────┬───────┘    └─────────┬───────┘
          │                      │                      │
          └──────────────────────┼──────────────────────┘
                                 │
                    ┌─────────────▼─────────────┐
                    │      Prometheus          │
                    │      (Port 9090)         │
                    └─────────────┬─────────────┘
                                  │
                    ┌─────────────▼─────────────┐
                    │     Alertmanager           │
                    │     (Port 9093)            │
                    └─────────────┬─────────────┘
                                  │
                    ┌─────────────▼─────────────┐
                    │     Alarm Service         │
                    │     (Port 8003)            │
                    └─────────────┬─────────────┘
                                  │
                    ┌─────────────▼─────────────┐
                    │       Grafana             │
                    │       (Port 3000)         │
                    └───────────────────────────┘
```

## Troubleshooting

### Services Not Starting

1. Check Docker and Docker Compose versions:
   ```bash
   docker --version
   docker-compose --version
   ```

2. Check service logs:
   ```bash
   make logs
   ```

3. Check individual service logs:
   ```bash
   docker-compose -f deploy/docker-compose.yml logs <service-name>
   ```

### Port Conflicts

If you have port conflicts, modify the port mappings in `deploy/docker-compose.yml`:

```yaml
ports:
  - "3001:3000"  # Change 3000 to 3001
```

### Database Issues

If the database fails to start:

1. Check if PostgreSQL is already running on port 5432
2. Clear the database volume:
   ```bash
   docker volume rm nms_postgres_data
   ```

### MQTT Connection Issues

1. Check if MQTT broker is accessible:
   ```bash
   mosquitto_pub -h localhost -p 1883 -t test -m "test"
   ```

2. Check MQTT broker logs:
   ```bash
   docker-compose -f deploy/docker-compose.yml logs mosquitto
   ```

## Security Considerations

### Production Deployment

1. **Change default passwords:**
   - Update `POSTGRES_PASSWORD` in `.env`
   - Update `GRAFANA_PASSWORD` in `.env`

2. **Enable TLS:**
   - Configure TLS for RESTCONF connections
   - Use secure MQTT (MQTTS) with certificates
   - Enable HTTPS for Grafana

3. **Network security:**
   - Use Docker networks to isolate services
   - Configure firewall rules
   - Limit exposed ports

4. **Authentication:**
   - Configure SNMPv3 with authentication
   - Use API keys for service communication
   - Implement proper user management in Grafana

## Monitoring and Maintenance

### Health Checks

Check service health:
```bash
make status
```

### Logs

View logs for all services:
```bash
make logs
```

View logs for specific services:
```bash
docker-compose -f deploy/docker-compose.yml logs <service-name>
```

### Backup

Create backup:
```bash
make backup
```

Restore from backup:
```bash
make restore BACKUP_FILE=backups/postgres-YYYYMMDD-HHMMSS.tar.gz
```

### Updates

Update services:
```bash
make update
```

## Performance Tuning

### Prometheus

- Adjust scrape intervals in `config/prometheus/prometheus.yml`
- Configure retention policies
- Set up recording rules for complex queries

### Database

- Tune PostgreSQL settings for your workload
- Configure connection pooling
- Set up database monitoring

### Memory Usage

- Monitor container memory usage: `docker stats`
- Adjust memory limits in `docker-compose.yml`
- Configure swap if needed

## Support

For issues and questions:

1. Check the logs first: `make logs`
2. Verify service status: `make status`
3. Review configuration files
4. Check Docker and system resources
5. Create issue with logs and configuration details

