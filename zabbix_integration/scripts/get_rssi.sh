#!/bin/bash
# Get device signal strength for Zabbix

DEVICE_ID=$1
if [ -z "$DEVICE_ID" ]; then
    echo "0"
    exit 1
fi

# Get RSSI from NMS API
RSSI=$(curl -s "http://localhost:8003/devices/$DEVICE_ID/rssi" 2>/dev/null)
if [ $? -eq 0 ] && [ ! -z "$RSSI" ]; then
    echo "$RSSI"
else
    echo "0"
fi
