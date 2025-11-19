# NMS Operations Guide

## Daily Operations

### Service Monitoring

1. **Check service status:**
   ```bash
   make status
   ```

2. **Monitor logs:**
   ```bash
   make logs
   ```

3. **Check Grafana dashboards:**
   - Fleet Overview: http://localhost:3000/d/fleet-overview
   - Device Detail: http://localhost:3000/d/device-detail

### Alarm Management

#### View Active Alarms

```bash
# Get all alarms
curl http://localhost:8003/alarms

# Get alarms for specific device
curl http://localhost:8003/alarms?device_id=sensor-11

# Get alarms by state
curl http://localhost:8003/alarms?state=OPEN
```

#### Acknowledge Alarms

```bash
# Acknowledge alarm by ID
curl -X POST http://localhost:8003/alarms/1/acknowledge \
  -H "Content-Type: application/json" \
  -d '{"acknowledged_by": "operator", "notes": "Investigating issue"}'
```

#### Resolve Alarms

```bash
# Resolve alarm by ID
curl -X POST http://localhost:8003/alarms/1/resolve \
  -H "Content-Type: application/json" \
  -d '{"resolved_by": "operator", "notes": "Issue resolved"}'
```

### Device Management

#### Add New Device

1. Edit `inventory/devices.csv`:
   ```csv
   new-device,MQTT,mqtt://broker:1883,"","topics=telemetry/new-device/#"
   ```

2. Restart services to pick up new device:
   ```bash
   docker-compose -f deploy/docker-compose.yml restart mqtt-ingestor
   ```

#### Update Device Configuration

1. Edit `inventory/devices.csv`
2. Restart relevant services:
   - For RESTCONF devices: `docker-compose -f deploy/docker-compose.yml restart restconf-poller`
   - For SNMP devices: `docker-compose -f deploy/docker-compose.yml restart snmp-exporter`
   - For MQTT devices: `docker-compose -f deploy/docker-compose.yml restart mqtt-ingestor`

### Alert Configuration

#### Modify Alert Rules

Edit `config/prometheus/rules/alerts.yml`:

```yaml
groups:
  - name: custom_alerts
    rules:
      - alert: CustomAlert
        expr: custom_metric > threshold
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "Custom alert triggered"
          description: "Custom alert for {{ $labels.device_id }}"
```

Reload Prometheus configuration:
```bash
curl -X POST http://localhost:9090/-/reload
```

#### Modify Alertmanager Configuration

Edit `config/alertmanager/alertmanager.yml`:

```yaml
route:
  group_by: ['alertname', 'device_id']
  group_wait: 10s
  group_interval: 10s
  repeat_interval: 1h
  receiver: 'alarm-service'

receivers:
  - name: 'alarm-service'
    webhook_configs:
      - url: 'http://alarm-service:8003/events'
        send_resolved: true
```

Reload Alertmanager configuration:
```bash
curl -X POST http://localhost:9093/-/reload
```

## Maintenance Tasks

### Weekly Tasks

1. **Review alarm patterns:**
   ```bash
   # Get alarm statistics
   curl http://localhost:8003/alarms | jq '.[] | {device_id, symptom, state, created_at}'
   ```

2. **Check service health:**
   ```bash
   make status
   ```

3. **Review logs for errors:**
   ```bash
   docker-compose -f deploy/docker-compose.yml logs | grep -i error
   ```

### Monthly Tasks

1. **Database maintenance:**
   ```bash
   # Connect to database
   docker exec -it nms-postgres psql -U nms -d nms
   
   # Check database size
   \l+
   
   # Analyze tables
   ANALYZE;
   ```

2. **Clean up old data:**
   ```bash
   # Clean up resolved alarms older than 30 days
   docker exec -it nms-postgres psql -U nms -d nms -c "
   DELETE FROM alarms 
   WHERE state = 'RESOLVED' 
   AND resolved_at < NOW() - INTERVAL '30 days';"
   ```

3. **Update services:**
   ```bash
   make update
   ```

### Backup and Recovery

#### Create Backup

```bash
# Full backup
make backup

# Manual backup
docker run --rm -v nms_postgres_data:/data -v $(pwd)/backups:/backup alpine \
  tar czf /backup/postgres-$(date +%Y%m%d-%H%M%S).tar.gz -C /data .
```

#### Restore from Backup

```bash
# Stop services
make down

# Restore data
make restore BACKUP_FILE=backups/postgres-YYYYMMDD-HHMMSS.tar.gz

# Start services
make up
```

## Troubleshooting

### Common Issues

#### Services Not Starting

1. Check port conflicts:
   ```bash
   netstat -tulpn | grep :3000
   netstat -tulpn | grep :9090
   ```

2. Check Docker resources:
   ```bash
   docker system df
   docker system prune -f
   ```

3. Check logs:
   ```bash
   docker-compose -f deploy/docker-compose.yml logs <service-name>
   ```

#### Database Connection Issues

1. Check PostgreSQL status:
   ```bash
   docker-compose -f deploy/docker-compose.yml logs postgres
   ```

2. Test database connection:
   ```bash
   docker exec -it nms-postgres psql -U nms -d nms -c "SELECT 1;"
   ```

3. Reset database:
   ```bash
   docker volume rm nms_postgres_data
   make up
   ```

#### MQTT Connection Issues

1. Check MQTT broker:
   ```bash
   docker-compose -f deploy/docker-compose.yml logs mosquitto
   ```

2. Test MQTT connection:
   ```bash
   mosquitto_pub -h localhost -p 1883 -t test -m "test"
   mosquitto_sub -h localhost -p 1883 -t test
   ```

#### Prometheus Issues

1. Check Prometheus configuration:
   ```bash
   curl http://localhost:9090/api/v1/status/config
   ```

2. Check targets:
   ```bash
   curl http://localhost:9090/api/v1/targets
   ```

3. Reload configuration:
   ```bash
   curl -X POST http://localhost:9090/-/reload
   ```

### Performance Issues

#### High Memory Usage

1. Check container memory usage:
   ```bash
   docker stats
   ```

2. Adjust memory limits in `docker-compose.yml`:
   ```yaml
   services:
     prometheus:
       deploy:
         resources:
           limits:
             memory: 2G
   ```

#### Slow Queries

1. Check Prometheus query performance:
   ```bash
   curl "http://localhost:9090/api/v1/query?query=up"
   ```

2. Optimize recording rules in `config/prometheus/rules/alerts.yml`

#### Database Performance

1. Check database connections:
   ```bash
   docker exec -it nms-postgres psql -U nms -d nms -c "
   SELECT count(*) FROM pg_stat_activity;"
   ```

2. Analyze slow queries:
   ```bash
   docker exec -it nms-postgres psql -U nms -d nms -c "
   SELECT query, mean_time, calls 
   FROM pg_stat_statements 
   ORDER BY mean_time DESC LIMIT 10;"
   ```

## Security Operations

### Access Control

1. **Change default passwords:**
   ```bash
   # Update .env file
   POSTGRES_PASSWORD=secure_password
   GRAFANA_PASSWORD=secure_password
   ```

2. **Configure Grafana users:**
   - Access Grafana: http://localhost:3000
   - Go to Administration > Users
   - Create service accounts for API access

### Network Security

1. **Configure firewall:**
   ```bash
   # Allow only necessary ports
   ufw allow 3000/tcp  # Grafana
   ufw allow 9090/tcp # Prometheus
   ufw deny 1883/tcp  # MQTT (internal only)
   ```

2. **Use Docker networks:**
   ```yaml
   networks:
     nms-network:
       driver: bridge
       ipam:
         config:
           - subnet: 172.20.0.0/16
   ```

### Monitoring Security

1. **Monitor failed authentication attempts:**
   ```bash
   docker-compose -f deploy/docker-compose.yml logs | grep -i "auth"
   ```

2. **Check for suspicious activity:**
   ```bash
   # Check alarm patterns
   curl http://localhost:8003/alarms | jq '.[] | select(.state == "OPEN")'
   ```

## Scaling Operations

### Horizontal Scaling

1. **Scale MQTT ingestor:**
   ```bash
   docker-compose -f deploy/docker-compose.yml up -d --scale mqtt-ingestor=3
   ```

2. **Load balance services:**
   - Use nginx or HAProxy
   - Configure service discovery
   - Implement health checks

### Vertical Scaling

1. **Increase resources:**
   ```yaml
   services:
     prometheus:
       deploy:
         resources:
           limits:
             memory: 4G
             cpus: '2'
   ```

2. **Optimize configuration:**
   - Adjust scrape intervals
   - Configure retention policies
   - Tune database settings

## Emergency Procedures

### Service Recovery

1. **Complete service failure:**
   ```bash
   # Stop all services
   make down
   
   # Clean up
   docker system prune -f
   
   # Restart
   make up
   ```

2. **Database corruption:**
   ```bash
   # Stop services
   make down
   
   # Remove corrupted volume
   docker volume rm nms_postgres_data
   
   # Restart (will recreate database)
   make up
   ```

3. **Configuration corruption:**
   ```bash
   # Restore from git
   git checkout HEAD -- config/
   
   # Restart services
   make restart
   ```

### Data Recovery

1. **Restore from backup:**
   ```bash
   make restore BACKUP_FILE=backups/postgres-YYYYMMDD-HHMMSS.tar.gz
   ```

2. **Emergency data export:**
   ```bash
   # Export alarms
   docker exec -it nms-postgres psql -U nms -d nms -c "
   COPY alarms TO '/tmp/alarms.csv' WITH CSV HEADER;"
   
   # Copy from container
   docker cp nms-postgres:/tmp/alarms.csv ./alarms-backup.csv
   ```

## Monitoring and Alerting

### Health Checks

1. **Automated health checks:**
   ```bash
   # Create health check script
   cat > health_check.sh << 'EOF'
   #!/bin/bash
   curl -f http://localhost:3000/api/health || exit 1
   curl -f http://localhost:9090/-/healthy || exit 1
   curl -f http://localhost:8003/health || exit 1
   EOF
   
   chmod +x health_check.sh
   ```

2. **Schedule health checks:**
   ```bash
   # Add to crontab
   */5 * * * * /path/to/health_check.sh
   ```

### Alerting

1. **Configure external alerting:**
   - Email notifications
   - Slack integration
   - PagerDuty integration

2. **Monitor alert delivery:**
   ```bash
   # Check Alertmanager status
   curl http://localhost:9093/api/v1/status
   ```

This operations guide provides comprehensive procedures for managing the NMS system in production environments.

