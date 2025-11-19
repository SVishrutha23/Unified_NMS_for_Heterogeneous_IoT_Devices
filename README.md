# Unified NMS for Heterogeneous IoT Devices

A production-ready mono-repo that ingests telemetry from SNMP, RESTCONF, and MQTT devices, normalizes metrics into Prometheus, and provides Grafana dashboards plus an alarm lifecycle with deduplication across interfaces.

## 🚀 Quick Start

```bash
# Clone the repository
git clone <repository-url>
cd nms

# Start all services
make up

# Run demo scenario
make demo

# Access the interfaces
# Grafana: http://localhost:3000 (admin/admin)
# Prometheus: http://localhost:9090
# Alertmanager: http://localhost:9093
# Alarm API: http://localhost:8003
```

## 📋 Prerequisites

- Ubuntu 20.04+ (or compatible Linux)
- Docker 20.10+
- Docker Compose 2.0+
- Make (optional, for convenience commands)

## 🏗️ Architecture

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

## 🛠️ Services

| Service | Port | Description |
|---------|------|-------------|
| Grafana | 3000 | Web UI and dashboards |
| Prometheus | 9090 | Metrics collection and storage |
| Alertmanager | 9093 | Alert routing and management |
| Alarm Service | 8003 | Alarm lifecycle management |
| RESTCONF Poller | 8001 | RESTCONF device polling |
| MQTT Ingestor | 8002 | MQTT telemetry ingestion |
| SNMP Exporter | 9116 | SNMP device monitoring |
| MQTT Broker | 1883 | MQTT message broker |
| PostgreSQL | 5432 | Alarm state storage |

## 📁 Project Structure

```
nms/
├── deploy/
│   └── docker-compose.yml          # Service orchestration
├── config/
│   ├── prometheus/                 # Prometheus configuration
│   ├── alertmanager/               # Alertmanager configuration
│   ├── grafana/                    # Grafana provisioning
│   └── snmp-exporter/              # SNMP exporter configuration
├── apps/
│   ├── restconf_poller/            # RESTCONF polling service
│   ├── mqtt_ingestor/              # MQTT telemetry ingestion
│   └── alarm_service/              # Alarm lifecycle management
├── dashboards/                     # Grafana dashboards
├── inventory/                      # Device inventory
├── scripts/                        # Demo and utility scripts
├── docs/                          # Documentation
└── Makefile                       # Convenience commands
```

## 🔧 Configuration

### Device Inventory

Edit `inventory/devices.csv` to add your devices:

```csv
device_id,type,address,auth,extra
my-gateway,RESTCONF,https://10.0.0.5:443,"user:pass","yang_paths=/ietf-interfaces:interfaces/interface;/ietf-system:system"
my-ap,SNMP,10.0.0.20,"v2c:public","oids=1.3.6.1.2.1.1.3.0;1.3.6.1.2.1.2.2.1.8.1"
my-sensor,MQTT,mqtt://broker:1883,"","topics=telemetry/my-sensor/#"
```

### Environment Variables

Create a `.env` file:

```bash
# Database
POSTGRES_PASSWORD=nms_password

# Grafana
GRAFANA_PASSWORD=admin

# Service URLs
MQTT_BROKER=mqtt://localhost:1883
ALARM_SERVICE_URL=http://localhost:8003
```

## 📊 Dashboards

### Fleet Overview
- Total device count
- Device status by type
- Active alarms
- Response time metrics
- Temperature trends

### Device Detail
- Device status indicator
- Battery level gauge
- Temperature reading
- Signal strength
- Historical trends
- Active alarms panel

## 🚨 Alarm Management

### Alarm Lifecycle
1. **OPEN**: Alarm is created when threshold is exceeded
2. **ACKNOWLEDGED**: Alarm is acknowledged by operator
3. **RESOLVED**: Alarm is resolved when issue is fixed

### Deduplication
- Alarms are deduplicated by `device_id + symptom`
- Prevents duplicate alarms across SNMP/RESTCONF/MQTT
- Automatic reopening when resolved alarms recur

### API Endpoints

```bash
# Get all alarms
curl http://localhost:8003/alarms

# Acknowledge alarm
curl -X POST http://localhost:8003/alarms/1/acknowledge \
  -H "Content-Type: application/json" \
  -d '{"acknowledged_by": "operator", "notes": "Investigating"}'

# Resolve alarm
curl -X POST http://localhost:8003/alarms/1/resolve \
  -H "Content-Type: application/json" \
  -d '{"resolved_by": "operator", "notes": "Issue resolved"}'
```

## 🎯 Demo Scenarios

The demo script (`scripts/seed_demo.sh`) demonstrates:

1. **Normal Operation**: Devices sending regular telemetry
2. **Low Battery Alert**: Battery level drops below threshold
3. **High Temperature Alert**: Temperature exceeds safe limits
4. **Device Offline**: Device goes offline and comes back
5. **Low Signal Alert**: Signal strength drops below threshold
6. **Stale Telemetry**: Device stops sending telemetry
7. **Alarm Lifecycle**: Acknowledge and resolve alarms

## 📚 Documentation

- [Setup Guide](docs/SETUP.md) - Installation and configuration
- [Operations Guide](docs/OPERATIONS.md) - Daily operations and maintenance
- [Demo Guide](docs/DEMO.md) - Comprehensive demo scenarios

## 🛠️ Commands

```bash
# Start services
make up

# Stop services
make down

# Restart services
make restart

# View logs
make logs

# Run demo
make demo

# Check status
make status

# Clean up
make clean

# Create backup
make backup

# Restore backup
make restore BACKUP_FILE=backups/postgres-YYYYMMDD-HHMMSS.tar.gz
```

## 🔍 Monitoring

### Health Checks
```bash
# Check service status
make status

# View service logs
make logs

# Check specific service
docker-compose -f deploy/docker-compose.yml logs <service-name>
```

### Metrics
- Prometheus metrics available at http://localhost:9090
- Grafana dashboards at http://localhost:3000
- Alarm service metrics at http://localhost:8003/metrics

## 🚀 Production Deployment

### Security Considerations
1. Change default passwords
2. Enable TLS for all services
3. Configure firewall rules
4. Use secure authentication
5. Implement proper user management

### Scaling
1. Horizontal scaling for MQTT ingestor
2. Load balancing for services
3. Database optimization
4. Resource monitoring

### Backup and Recovery
1. Regular database backups
2. Configuration version control
3. Disaster recovery procedures
4. Service monitoring

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🆘 Support

For issues and questions:

1. Check the logs: `make logs`
2. Verify service status: `make status`
3. Review configuration files
4. Check Docker and system resources
5. Create issue with logs and configuration details

## 🎉 Features

- ✅ Multi-protocol device monitoring (SNMP, RESTCONF, MQTT)
- ✅ Real-time telemetry ingestion
- ✅ Prometheus metrics collection
- ✅ Alarm lifecycle management
- ✅ Deduplication across interfaces
- ✅ Grafana dashboards
- ✅ Docker containerization
- ✅ Production-ready configuration
- ✅ Comprehensive documentation
- ✅ Demo scenarios
- ✅ Backup and recovery
- ✅ Monitoring and alerting
- ✅ Scalable architecture

---

**Ready to get started?** Run `make up` and `make demo` to see the system in action!

