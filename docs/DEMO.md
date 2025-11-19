# NMS Demo Guide

This guide demonstrates the unified NMS system capabilities through a comprehensive demo scenario.

## Demo Overview

The demo showcases:
- Multi-protocol device monitoring (SNMP, RESTCONF, MQTT)
- Real-time telemetry ingestion
- Alarm lifecycle management (OPEN → ACKNOWLEDGED → RESOLVED)
- Deduplication across interfaces
- Grafana dashboards and visualization

## Prerequisites

1. **System Requirements:**
   - Ubuntu 20.04+ or compatible Linux
   - Docker 20.10+
   - Docker Compose 2.0+
   - 4GB RAM minimum
   - 10GB disk space

2. **Tools Required:**
   - `mosquitto_pub` and `mosquitto_sub` (mosquitto-clients)
   - `curl` for API testing
   - `jq` for JSON processing (optional)

## Quick Start Demo

### Step 1: Launch the System

```bash
# Start all services
make up

# Wait for services to initialize (30 seconds)
sleep 30

# Verify services are running
make status
```

### Step 2: Access the Interfaces

Open these URLs in your browser:

- **Grafana**: http://localhost:3000 (admin/admin)
- **Prometheus**: http://localhost:9090
- **Alertmanager**: http://localhost:9093
- **Alarm Service API**: http://localhost:8003

### Step 3: Run the Demo Scenario

```bash
# Run the automated demo
make demo

# Or run the demo script manually
./scripts/seed_demo.sh
```

## Demo Scenarios

### Scenario 1: Normal Operation

**Duration**: 2 minutes

**What happens**:
- MQTT sensors send normal telemetry
- RESTCONF gateway responds to polls
- SNMP access point reports status
- All devices show as "up" in Grafana

**Expected Results**:
- Fleet Overview dashboard shows all devices online
- Device Detail dashboard shows normal metrics
- No alarms generated

### Scenario 2: Low Battery Alert

**Duration**: 1 minute

**What happens**:
- Sensor-11 battery level decreases from 85% to 10%
- Low battery alarm is triggered
- Alarm appears in Grafana dashboard

**Expected Results**:
- Battery level drops below 20% threshold
- Alarm created in alarm service
- Alert appears in Alertmanager
- Grafana shows alarm in active alarms panel

### Scenario 3: High Temperature Alert

**Duration**: 1 minute

**What happens**:
- Sensor-12 temperature increases from 22°C to 85°C
- High temperature alarm is triggered
- Temperature exceeds 80°C threshold

**Expected Results**:
- Temperature metric shows increasing trend
- High temperature alarm created
- Alert notification sent to alarm service

### Scenario 4: Device Offline

**Duration**: 1 minute

**What happens**:
- Sensor-11 goes offline
- Device offline alarm is triggered
- Device comes back online after 30 seconds

**Expected Results**:
- Device status changes to "offline"
- Offline alarm created
- Device status returns to "online"
- Alarm remains open until acknowledged

### Scenario 5: Low Signal Strength

**Duration**: 1 minute

**What happens**:
- Sensor-12 signal strength decreases
- RSSI drops below -80 dBm threshold
- Low signal alarm is triggered

**Expected Results**:
- Signal strength metric shows decreasing trend
- Low signal alarm created
- Alert appears in monitoring interfaces

### Scenario 6: Stale Telemetry

**Duration**: 2 minutes

**What happens**:
- Sensor-11 stops sending telemetry
- Telemetry becomes stale (>60 seconds)
- Stale telemetry alarm is triggered

**Expected Results**:
- Last seen timestamp stops updating
- Stale telemetry alarm created
- Device appears as potentially offline

## Alarm Lifecycle Demo

### Step 1: View Active Alarms

```bash
# Get all active alarms
curl http://localhost:8003/alarms

# Get alarms by state
curl http://localhost:8003/alarms?state=OPEN
```

### Step 2: Acknowledge an Alarm

```bash
# Get alarm ID (replace 1 with actual ID)
ALARM_ID=1

# Acknowledge the alarm
curl -X POST http://localhost:8003/alarms/$ALARM_ID/acknowledge \
  -H "Content-Type: application/json" \
  -d '{
    "acknowledged_by": "demo_operator",
    "notes": "Investigating low battery issue"
  }'
```

### Step 3: Resolve the Alarm

```bash
# Resolve the alarm
curl -X POST http://localhost:8003/alarms/$ALARM_ID/resolve \
  -H "Content-Type: application/json" \
  -d '{
    "resolved_by": "demo_operator",
    "notes": "Battery replaced, issue resolved"
  }'
```

### Step 4: Verify Alarm State

```bash
# Check alarm state
curl http://localhost:8003/alarms/$ALARM_ID
```

## Grafana Dashboard Demo

### Fleet Overview Dashboard

1. **Navigate to**: http://localhost:3000/d/fleet-overview

2. **Observe**:
   - Total device count
   - Device status by type
   - Active alarms count
   - Response time metrics
   - Temperature trends

3. **Interact**:
   - Change time range
   - Zoom into specific time periods
   - Click on metrics for details

### Device Detail Dashboard

1. **Navigate to**: http://localhost:3000/d/device-detail

2. **Select Device**:
   - Use the "Device ID" dropdown
   - Choose "sensor-11" or "sensor-12"

3. **Observe**:
   - Device status indicator
   - Battery level gauge
   - Temperature reading
   - Signal strength
   - Historical trends

4. **Interact**:
   - Switch between devices
   - Adjust time range
   - View interface status

## Manual Testing

### Test MQTT Telemetry

```bash
# Send test telemetry
mosquitto_pub -h localhost -p 1883 -t "telemetry/test-device/data" -m '{
  "device_id": "test-device",
  "timestamp": '$(date +%s)',
  "battery": 75,
  "temperature": 30,
  "rssi": -70,
  "status": "online"
}'

# Subscribe to telemetry
mosquitto_sub -h localhost -p 1883 -t "telemetry/+/data"
```

### Test Alarm Service

```bash
# Send test alarm event
curl -X POST http://localhost:8003/events \
  -H "Content-Type: application/json" \
  -d '{
    "device_id": "test-device",
    "event_type": "test_alarm",
    "timestamp": '$(date +%s)',
    "data": {"test": "value"},
    "source": "manual_test"
  }'
```

### Test Prometheus Metrics

```bash
# Check device metrics
curl "http://localhost:9090/api/v1/query?query=device_up"

# Check alarm metrics
curl "http://localhost:9090/api/v1/query?query=active_alarms_total"
```

## Demo Troubleshooting

### Services Not Starting

```bash
# Check Docker status
docker ps

# Check service logs
make logs

# Check specific service
docker-compose -f deploy/docker-compose.yml logs <service-name>
```

### Demo Script Issues

```bash
# Check if mosquitto_pub is available
which mosquitto_pub

# Install if missing
sudo apt-get install mosquitto-clients

# Check if curl is available
which curl

# Install if missing
sudo apt-get install curl
```

### MQTT Connection Issues

```bash
# Test MQTT connection
mosquitto_pub -h localhost -p 1883 -t test -m "test"

# Check MQTT broker logs
docker-compose -f deploy/docker-compose.yml logs mosquitto
```

### API Connection Issues

```bash
# Test alarm service
curl http://localhost:8003/health

# Test Prometheus
curl http://localhost:9090/-/healthy

# Test Grafana
curl http://localhost:3000/api/health
```

## Advanced Demo Scenarios

### Custom Device Simulation

1. **Add custom device to inventory**:
   ```bash
   echo "custom-sensor,MQTT,mqtt://broker:1883,\"\",\"topics=telemetry/custom-sensor/#\"" >> inventory/devices.csv
   ```

2. **Restart MQTT ingestor**:
   ```bash
   docker-compose -f deploy/docker-compose.yml restart mqtt-ingestor
   ```

3. **Send custom telemetry**:
   ```bash
   mosquitto_pub -h localhost -p 1883 -t "telemetry/custom-sensor/data" -m '{
     "device_id": "custom-sensor",
     "timestamp": '$(date +%s)',
     "battery": 50,
     "temperature": 35,
     "rssi": -75,
     "status": "online"
   }'
   ```

### Custom Alert Rules

1. **Edit alert rules**:
   ```bash
   nano config/prometheus/rules/alerts.yml
   ```

2. **Add custom rule**:
   ```yaml
   - alert: CustomAlert
     expr: device_temperature_celsius > 90
     for: 1m
     labels:
       severity: critical
     annotations:
       summary: "Critical temperature alert"
       description: "Device {{ $labels.device_id }} temperature is {{ $value }}°C"
   ```

3. **Reload Prometheus**:
   ```bash
   curl -X POST http://localhost:9090/-/reload
   ```

### Custom Dashboard

1. **Create custom dashboard**:
   - Go to Grafana: http://localhost:3000
   - Click "+" → "Dashboard"
   - Add panels for your metrics
   - Save dashboard

2. **Export dashboard**:
   - Go to Dashboard Settings
   - Click "JSON Model"
   - Copy JSON to file in `dashboards/` directory

## Demo Cleanup

### Stop Demo

```bash
# Stop all services
make down

# Clean up volumes (removes all data)
make clean
```

### Reset Demo Data

```bash
# Stop services
make down

# Remove database volume
docker volume rm nms_postgres_data

# Restart services
make up
```

## Demo Success Criteria

A successful demo should demonstrate:

1. **Multi-protocol Support**:
   - SNMP device monitoring
   - RESTCONF gateway polling
   - MQTT telemetry ingestion

2. **Alarm Management**:
   - Automatic alarm creation
   - Alarm lifecycle (OPEN → ACK → RESOLVED)
   - Deduplication across interfaces

3. **Visualization**:
   - Real-time dashboards
   - Historical trends
   - Alarm status display

4. **Integration**:
   - Prometheus metrics collection
   - Alertmanager notification routing
   - Grafana dashboard provisioning

5. **Operational Readiness**:
   - Service health monitoring
   - Log aggregation
   - Configuration management

## Next Steps

After completing the demo:

1. **Review the codebase**:
   - Understand the architecture
   - Examine configuration files
   - Study the Python applications

2. **Customize for your environment**:
   - Update device inventory
   - Modify alert rules
   - Create custom dashboards

3. **Deploy to production**:
   - Follow security guidelines
   - Configure monitoring
   - Set up backup procedures

4. **Extend functionality**:
   - Add new device types
   - Implement custom metrics
   - Create additional dashboards

This demo provides a comprehensive overview of the NMS system capabilities and serves as a foundation for production deployment.

