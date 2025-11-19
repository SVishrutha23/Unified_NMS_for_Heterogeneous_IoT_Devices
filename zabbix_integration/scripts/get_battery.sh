#!/bin/bash
# Get device battery level for Zabbix

DEVICE_ID=$1
if [ -z "$DEVICE_ID" ]; then
    echo "0"
    exit 1
fi

# Get battery level from NMS API
BATTERY=$(curl -s "http://localhost:8003/devices/$DEVICE_ID/battery" 2>/dev/null)
if [ $? -eq 0 ] && [ ! -z "$BATTERY" ]; then
    echo "$BATTERY"
else
    echo "0"
fi
