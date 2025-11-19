#!/bin/bash
# Get device temperature for Zabbix

DEVICE_ID=$1
if [ -z "$DEVICE_ID" ]; then
    echo "0"
    exit 1
fi

# Get temperature from NMS API
TEMP=$(curl -s "http://localhost:8003/devices/$DEVICE_ID/temperature" 2>/dev/null)
if [ $? -eq 0 ] && [ ! -z "$TEMP" ]; then
    echo "$TEMP"
else
    echo "0"
fi
