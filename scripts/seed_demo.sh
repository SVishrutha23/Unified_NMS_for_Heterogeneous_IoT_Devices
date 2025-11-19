#!/bin/bash

# NMS Demo Script
# Simulates telemetry data and fault scenarios

set -e

echo "Starting NMS Demo..."

# Configuration
MQTT_BROKER="localhost:1883"
ALARM_SERVICE="http://localhost:8003"
DEMO_DURATION=300  # 5 minutes

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

log() {
    echo -e "${BLUE}[$(date '+%H:%M:%S')]${NC} $1"
}

success() {
    echo -e "${GREEN}[$(date '+%H:%M:%S')]${NC} $1"
}

warning() {
    echo -e "${YELLOW}[$(date '+%H:%M:%S')]${NC} $1"
}

error() {
    echo -e "${RED}[$(date '+%H:%M:%S')]${NC} $1"
}

# Check if mosquitto_pub is available
if ! command -v mosquitto_pub &> /dev/null; then
    error "mosquitto_pub not found. Please install mosquitto-clients"
    exit 1
fi

# Check if curl is available
if ! command -v curl &> /dev/null; then
    error "curl not found. Please install curl"
    exit 1
fi

# Function to send MQTT telemetry
send_telemetry() {
    local device_id=$1
    local battery=$2
    local temperature=$3
    local rssi=$4
    local status=$5
    
    local payload=$(cat <<EOF
{
    "device_id": "$device_id",
    "timestamp": $(date +%s),
    "battery": $battery,
    "temperature": $temperature,
    "rssi": $rssi,
    "status": "$status"
}
EOF
)
    
    mosquitto_pub -h localhost -p 1883 -t "telemetry/$device_id/data" -m "$payload"
}

# Function to send alarm event
send_alarm_event() {
    local device_id=$1
    local event_type=$2
    local data=$3
    
    local payload=$(cat <<EOF
{
    "device_id": "$device_id",
    "event_type": "$event_type",
    "timestamp": $(date +%s),
    "data": $data,
    "source": "demo_script"
}
EOF
)
    
    curl -s -X POST "$ALARM_SERVICE/events" \
        -H "Content-Type: application/json" \
        -d "$payload" > /dev/null
}

# Function to simulate normal operation
simulate_normal() {
    log "Simulating normal operation..."
    
    for i in {1..10}; do
        # Sensor 11 - Normal operation
        send_telemetry "sensor-11" 85 25 -65 "online"
        
        # Sensor 12 - Normal operation  
        send_telemetry "sensor-12" 90 22 -60 "online"
        
        sleep 5
    done
    
    success "Normal operation simulation completed"
}

# Function to simulate low battery scenario
simulate_low_battery() {
    log "Simulating low battery scenario..."
    
    for i in {1..5}; do
        local battery=$((20 - i * 2))  # Decreasing battery
        send_telemetry "sensor-11" $battery 25 -65 "online"
        sleep 10
    done
    
    # Send low battery alarm
    send_alarm_event "sensor-11" "low_battery" '{"battery_level": 10, "threshold": 20}'
    
    success "Low battery scenario completed"
}

# Function to simulate high temperature scenario
simulate_high_temperature() {
    log "Simulating high temperature scenario..."
    
    for i in {1..5}; do
        local temp=$((75 + i * 2))  # Increasing temperature
        send_telemetry "sensor-12" 80 $temp -60 "online"
        sleep 10
    done
    
    # Send high temperature alarm
    send_alarm_event "sensor-12" "high_temperature" '{"temperature": 85, "threshold": 80}'
    
    success "High temperature scenario completed"
}

# Function to simulate device offline scenario
simulate_device_offline() {
    log "Simulating device offline scenario..."
    
    # Send offline status
    send_telemetry "sensor-11" 85 25 -65 "offline"
    
    # Send device offline alarm
    send_alarm_event "sensor-11" "device_offline" '{"status": "offline"}'
    
    sleep 30
    
    # Simulate device coming back online
    send_telemetry "sensor-11" 85 25 -65 "online"
    
    success "Device offline scenario completed"
}

# Function to simulate low signal scenario
simulate_low_signal() {
    log "Simulating low signal scenario..."
    
    for i in {1..5}; do
        local rssi=$((-85 - i * 2))  # Decreasing signal strength
        send_telemetry "sensor-12" 80 25 $rssi "online"
        sleep 10
    done
    
    # Send low signal alarm
    send_alarm_event "sensor-12" "low_signal" '{"rssi": -95, "threshold": -80}'
    
    success "Low signal scenario completed"
}

# Function to simulate stale telemetry
simulate_stale_telemetry() {
    log "Simulating stale telemetry scenario..."
    
    # Send one telemetry message
    send_telemetry "sensor-11" 85 25 -65 "online"
    
    # Wait for telemetry to become stale (simulate by not sending for a while)
    log "Waiting for telemetry to become stale..."
    sleep 60
    
    # Send stale telemetry alarm
    send_alarm_event "sensor-11" "stale_telemetry" '{"last_seen": 300, "threshold": 60}'
    
    success "Stale telemetry scenario completed"
}

# Function to demonstrate alarm lifecycle
demonstrate_alarm_lifecycle() {
    log "Demonstrating alarm lifecycle..."
    
    # Get active alarms
    log "Fetching active alarms..."
    curl -s "$ALARM_SERVICE/alarms" | jq '.[] | {id, device_id, symptom, state}' || true
    
    # Acknowledge an alarm (if any exist)
    local alarm_id=$(curl -s "$ALARM_SERVICE/alarms" | jq -r '.[0].id // empty')
    if [ ! -z "$alarm_id" ]; then
        log "Acknowledging alarm $alarm_id..."
        curl -s -X POST "$ALARM_SERVICE/alarms/$alarm_id/acknowledge" \
            -H "Content-Type: application/json" \
            -d '{"acknowledged_by": "demo_user", "notes": "Acknowledged by demo script"}' > /dev/null
        
        sleep 5
        
        # Resolve the alarm
        log "Resolving alarm $alarm_id..."
        curl -s -X POST "$ALARM_SERVICE/alarms/$alarm_id/resolve" \
            -H "Content-Type: application/json" \
            -d '{"resolved_by": "demo_user", "notes": "Resolved by demo script"}' > /dev/null
    fi
    
    success "Alarm lifecycle demonstration completed"
}

# Main demo function
run_demo() {
    log "Starting NMS Demo - Duration: ${DEMO_DURATION}s"
    log "MQTT Broker: $MQTT_BROKER"
    log "Alarm Service: $ALARM_SERVICE"
    echo
    
    # Phase 1: Normal operation
    simulate_normal
    echo
    
    # Phase 2: Low battery scenario
    simulate_low_battery
    echo
    
    # Phase 3: High temperature scenario
    simulate_high_temperature
    echo
    
    # Phase 4: Device offline scenario
    simulate_device_offline
    echo
    
    # Phase 5: Low signal scenario
    simulate_low_signal
    echo
    
    # Phase 6: Stale telemetry scenario
    simulate_stale_telemetry
    echo
    
    # Phase 7: Alarm lifecycle demonstration
    demonstrate_alarm_lifecycle
    echo
    
    success "Demo completed successfully!"
    log "Check Grafana dashboards at http://localhost:3000"
    log "Check Prometheus metrics at http://localhost:9090"
    log "Check Alarm Service at http://localhost:8003"
}

# Check if services are running
check_services() {
    log "Checking if services are running..."
    
    # Check MQTT broker
    if ! mosquitto_pub -h localhost -p 1883 -t "test" -m "test" > /dev/null 2>&1; then
        error "MQTT broker not accessible at localhost:1883"
        exit 1
    fi
    
    # Check alarm service
    if ! curl -s "$ALARM_SERVICE/health" > /dev/null; then
        error "Alarm service not accessible at $ALARM_SERVICE"
        exit 1
    fi
    
    success "All services are running"
}

# Main execution
main() {
    echo "=========================================="
    echo "    NMS Demo Script"
    echo "=========================================="
    echo
    
    check_services
    echo
    
    run_demo
}

# Handle script interruption
trap 'echo; error "Demo interrupted by user"; exit 1' INT

# Run main function
main "$@"

