#!/usr/bin/env python3
"""
Zabbix Integration for NMS System
Exports NMS metrics to Zabbix for enterprise monitoring
"""

import json
import time
import requests
import logging
from typing import Dict, List
from prometheus_client import CollectorRegistry, Gauge, generate_latest

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ZabbixExporter:
    def __init__(self, zabbix_server: str, zabbix_port: int = 10051):
        self.zabbix_server = zabbix_server
        self.zabbix_port = zabbix_port
        self.registry = CollectorRegistry()
        
        # Prometheus metrics for Zabbix
        self.device_up = Gauge('zabbix_device_up', 'Device availability for Zabbix', 
                              ['device_id', 'type'], registry=self.registry)
        self.device_battery = Gauge('zabbix_device_battery', 'Device battery for Zabbix', 
                                   ['device_id'], registry=self.registry)
        self.device_temperature = Gauge('zabbix_device_temperature', 'Device temperature for Zabbix', 
                                       ['device_id'], registry=self.registry)
        self.device_rssi = Gauge('zabbix_device_rssi', 'Device signal strength for Zabbix', 
                                ['device_id'], registry=self.registry)
        
    def send_to_zabbix(self, host: str, key: str, value: str, clock: int = None):
        """Send metric to Zabbix server"""
        if clock is None:
            clock = int(time.time())
            
        data = {
            "request": "sender data",
            "data": [
                {
                    "host": host,
                    "key": key,
                    "value": value,
                    "clock": clock
                }
            ]
        }
        
        try:
            response = requests.post(
                f"http://{self.zabbix_server}:{self.zabbix_port}/zabbix",
                json=data,
                headers={'Content-Type': 'application/json'},
                timeout=10
            )
            return response.status_code == 200
        except Exception as e:
            logger.error(f"Failed to send to Zabbix: {e}")
            return False
    
    def export_device_metrics(self, devices: Dict):
        """Export device metrics to Zabbix"""
        for device_id, device_data in devices.items():
            # Device availability
            self.send_to_zabbix(
                host=device_id,
                key="nms.device.up",
                value="1" if device_data.get('status') == 'online' else "0"
            )
            
            # Battery level
            if 'battery' in device_data:
                self.send_to_zabbix(
                    host=device_id,
                    key="nms.device.battery",
                    value=str(device_data['battery'])
                )
            
            # Temperature
            if 'temperature' in device_data:
                self.send_to_zabbix(
                    host=device_id,
                    key="nms.device.temperature",
                    value=str(device_data['temperature'])
                )
            
            # Signal strength
            if 'rssi' in device_data:
                self.send_to_zabbix(
                    host=device_id,
                    key="nms.device.rssi",
                    value=str(device_data['rssi'])
                )
            
            # Device type
            self.send_to_zabbix(
                host=device_id,
                key="nms.device.type",
                value=device_data.get('type', 'unknown')
            )
    
    def export_alarm_metrics(self, alarms: List):
        """Export alarm metrics to Zabbix"""
        active_alarms = len([a for a in alarms if a.get('state') == 'OPEN'])
        total_alarms = len(alarms)
        
        self.send_to_zabbix(
            host="nms-system",
            key="nms.alarms.active",
            value=str(active_alarms)
        )
        
        self.send_to_zabbix(
            host="nms-system",
            key="nms.alarms.total",
            value=str(total_alarms)
        )
    
    def get_prometheus_metrics(self):
        """Get Prometheus metrics for Zabbix"""
        return generate_latest(self.registry)

# Example usage
if __name__ == "__main__":
    exporter = ZabbixExporter("localhost")
    
    # Sample device data
    devices = {
        'sensor-11': {'battery': 85, 'temperature': 25, 'rssi': -65, 'status': 'online', 'type': 'MQTT'},
        'sensor-12': {'battery': 90, 'temperature': 22, 'rssi': -60, 'status': 'online', 'type': 'MQTT'},
        'gw-01': {'battery': 95, 'temperature': 30, 'rssi': -50, 'status': 'online', 'type': 'RESTCONF'},
        'ap-01': {'battery': 80, 'temperature': 28, 'rssi': -55, 'status': 'online', 'type': 'SNMP'}
    }
    
    # Export metrics
    exporter.export_device_metrics(devices)
    exporter.export_alarm_metrics([])
    
    print("Metrics exported to Zabbix")
