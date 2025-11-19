#!/bin/bash
# Check device status for Zabbix

DEVICE_ID=$1
if [ -z "$DEVICE_ID" ]; then
    echo "0"
    exit 1
fi

# Check if device is online (simplified check)
# In real implementation, this would check the actual device status
curl -s http://localhost:8003/health > /dev/null 2>&1
if [ $? -eq 0 ]; then
    echo "1"
else
    echo "0"
fi
