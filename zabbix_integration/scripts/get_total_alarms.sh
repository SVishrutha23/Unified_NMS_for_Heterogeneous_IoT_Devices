#!/bin/bash
# Get total alarms count for Zabbix

# Get total alarms from NMS API
TOTAL_ALARMS=$(curl -s "http://localhost:8003/alarms" | jq length 2>/dev/null)
if [ $? -eq 0 ] && [ ! -z "$TOTAL_ALARMS" ]; then
    echo "$TOTAL_ALARMS"
else
    echo "0"
fi
