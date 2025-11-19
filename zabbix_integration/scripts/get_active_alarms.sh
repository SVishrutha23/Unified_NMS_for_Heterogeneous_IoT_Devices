#!/bin/bash
# Get active alarms count for Zabbix

# Get active alarms from NMS API
ACTIVE_ALARMS=$(curl -s "http://localhost:8003/alarms?state=OPEN" | jq length 2>/dev/null)
if [ $? -eq 0 ] && [ ! -z "$ACTIVE_ALARMS" ]; then
    echo "$ACTIVE_ALARMS"
else
    echo "0"
fi
