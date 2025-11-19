#!/usr/bin/env python3
"""
NMS System - Run without Docker
This script simulates the NMS system functionality without Docker
"""

import asyncio
import json
import logging
import time
import random
from datetime import datetime
from typing import Dict, List
import requests
import threading
import http.server
import socketserver
from prometheus_client import Counter, Gauge, Histogram, start_http_server

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Prometheus metrics
device_up = Gauge('device_up', 'Device availability', ['device_id', 'type'])
device_battery = Gauge('device_battery_percent', 'Device battery level', ['device_id'])
device_temperature = Gauge('device_temperature_celsius', 'Device temperature', ['device_id'])
device_rssi = Gauge('device_rssi_dbm', 'Device signal strength', ['device_id'])
active_alarms = Gauge('active_alarms_total', 'Total active alarms', ['state'])
alarms_created = Counter('alarms_created_total', 'Total alarms created', ['device_id', 'symptom'])

class NMSSimulator:
    def __init__(self):
        self.devices = [
            {'id': 'sensor-11', 'type': 'MQTT', 'battery': 85, 'temperature': 25, 'rssi': -65, 'status': 'online'},
            {'id': 'sensor-12', 'type': 'MQTT', 'battery': 90, 'temperature': 22, 'rssi': -60, 'status': 'online'},
            {'id': 'gw-01', 'type': 'RESTCONF', 'battery': 95, 'temperature': 30, 'rssi': -50, 'status': 'online'},
            {'id': 'ap-01', 'type': 'SNMP', 'battery': 80, 'temperature': 28, 'rssi': -55, 'status': 'online'},
        ]
        self.alarms = []
        self.running = True
        
    def start_prometheus_server(self):
        """Start Prometheus metrics server"""
        start_http_server(8000)
        logger.info("Started Prometheus metrics server on port 8000")
        
    def start_web_interface(self):
        """Start simple web interface"""
        class NMSHandler(http.server.SimpleHTTPRequestHandler):
            def do_GET(self):
                if self.path == '/':
                    self.send_response(200)
                    self.send_header('Content-type', 'text/html')
                    self.end_headers()
                    html = self.get_dashboard_html()
                    self.wfile.write(html.encode())
                elif self.path == '/api/alarms':
                    self.send_response(200)
                    self.send_header('Content-type', 'application/json')
                    self.end_headers()
                    self.wfile.write(json.dumps(self.get_alarms()).encode())
                else:
                    super().do_GET()
                    
            def get_dashboard_html(self):
                return f"""
                <!DOCTYPE html>
                <html>
                <head>
                    <title>NMS Dashboard</title>
                    <meta http-equiv="refresh" content="5">
                    <style>
                        body {{ font-family: Arial, sans-serif; margin: 20px; }}
                        .device {{ border: 1px solid #ccc; margin: 10px; padding: 10px; }}
                        .online {{ background-color: #d4edda; }}
                        .offline {{ background-color: #f8d7da; }}
                        .alarm {{ background-color: #fff3cd; }}
                    </style>
                </head>
                <body>
                    <h1>NMS System Dashboard</h1>
                    <h2>Devices</h2>
                    {self.get_devices_html()}
                    <h2>Active Alarms</h2>
                    {self.get_alarms_html()}
                    <h2>Metrics</h2>
                    <p><a href="http://localhost:8000">Prometheus Metrics</a></p>
                </body>
                </html>
                """
                
            def get_devices_html(self):
                html = ""
                for device in self.devices:
                    status_class = "online" if device['status'] == 'online' else "offline"
                    html += f"""
                    <div class="device {status_class}">
                        <h3>{device['id']} ({device['type']})</h3>
                        <p>Status: {device['status']}</p>
                        <p>Battery: {device['battery']}%</p>
                        <p>Temperature: {device['temperature']}°C</p>
                        <p>Signal: {device['rssi']} dBm</p>
                    </div>
                    """
                return html
                
            def get_alarms_html(self):
                if not self.alarms:
                    return "<p>No active alarms</p>"
                html = ""
                for alarm in self.alarms:
                    html += f"""
                    <div class="alarm">
                        <h4>{alarm['device_id']} - {alarm['symptom']}</h4>
                        <p>State: {alarm['state']}</p>
                        <p>Created: {alarm['created_at']}</p>
                    </div>
                    """
                return html
                
            def get_alarms(self):
                return self.alarms
                
        with socketserver.TCPServer(("", 3000), NMSHandler) as httpd:
            logger.info("Started web interface on port 3000")
            httpd.serve_forever()
    
    def simulate_telemetry(self):
        """Simulate device telemetry"""
        while self.running:
            for device in self.devices:
                # Simulate normal variations
                device['battery'] += random.uniform(-2, 1)
                device['temperature'] += random.uniform(-1, 2)
                device['rssi'] += random.uniform(-3, 1)
                
                # Keep values in reasonable ranges
                device['battery'] = max(0, min(100, device['battery']))
                device['temperature'] = max(15, min(50, device['temperature']))
                device['rssi'] = max(-100, min(-30, device['rssi']))
                
                # Update Prometheus metrics
                device_up.labels(device_id=device['id'], type=device['type']).set(1 if device['status'] == 'online' else 0)
                device_battery.labels(device_id=device['id']).set(device['battery'])
                device_temperature.labels(device_id=device['id']).set(device['temperature'])
                device_rssi.labels(device_id=device['id']).set(device['rssi'])
                
                # Check for alarm conditions
                self.check_alarm_conditions(device)
                
            time.sleep(5)  # Update every 5 seconds
    
    def check_alarm_conditions(self, device):
        """Check for alarm conditions"""
        # Low battery alarm
        if device['battery'] < 20 and not self.has_alarm(device['id'], 'Low Battery'):
            self.create_alarm(device['id'], 'Low Battery', {'battery': device['battery']})
            
        # High temperature alarm
        if device['temperature'] > 40 and not self.has_alarm(device['id'], 'High Temperature'):
            self.create_alarm(device['id'], 'High Temperature', {'temperature': device['temperature']})
            
        # Low signal alarm
        if device['rssi'] < -80 and not self.has_alarm(device['id'], 'Low Signal'):
            self.create_alarm(device['id'], 'Low Signal', {'rssi': device['rssi']})
            
        # Device offline alarm
        if device['status'] == 'offline' and not self.has_alarm(device['id'], 'Device Offline'):
            self.create_alarm(device['id'], 'Device Offline', {'status': device['status']})
    
    def has_alarm(self, device_id, symptom):
        """Check if device already has this alarm"""
        for alarm in self.alarms:
            if alarm['device_id'] == device_id and alarm['symptom'] == symptom and alarm['state'] != 'RESOLVED':
                return True
        return False
    
    def create_alarm(self, device_id, symptom, data):
        """Create a new alarm"""
        alarm = {
            'id': len(self.alarms) + 1,
            'device_id': device_id,
            'symptom': symptom,
            'state': 'OPEN',
            'created_at': datetime.now().isoformat(),
            'data': data
        }
        self.alarms.append(alarm)
        alarms_created.labels(device_id=device_id, symptom=symptom).inc()
        logger.info(f"Created alarm: {device_id} - {symptom}")
    
    def simulate_scenarios(self):
        """Simulate various scenarios"""
        scenarios = [
            ("Low Battery", lambda: self.set_device_battery('sensor-11', 15)),
            ("High Temperature", lambda: self.set_device_temperature('sensor-12', 45)),
            ("Device Offline", lambda: self.set_device_status('sensor-11', 'offline')),
            ("Low Signal", lambda: self.set_device_rssi('sensor-12', -85)),
        ]
        
        for scenario_name, scenario_func in scenarios:
            logger.info(f"Running scenario: {scenario_name}")
            scenario_func()
            time.sleep(10)  # Wait 10 seconds between scenarios
    
    def set_device_battery(self, device_id, battery):
        """Set device battery level"""
        for device in self.devices:
            if device['id'] == device_id:
                device['battery'] = battery
                break
    
    def set_device_temperature(self, device_id, temperature):
        """Set device temperature"""
        for device in self.devices:
            if device['id'] == device_id:
                device['temperature'] = temperature
                break
    
    def set_device_status(self, device_id, status):
        """Set device status"""
        for device in self.devices:
            if device['id'] == device_id:
                device['status'] = status
                break
    
    def set_device_rssi(self, device_id, rssi):
        """Set device signal strength"""
        for device in self.devices:
            if device['id'] == device_id:
                device['rssi'] = rssi
                break
    
    def run(self):
        """Main run loop"""
        logger.info("Starting NMS Simulator...")
        
        # Start Prometheus server
        self.start_prometheus_server()
        
        # Start web interface in separate thread
        web_thread = threading.Thread(target=self.start_web_interface)
        web_thread.daemon = True
        web_thread.start()
        
        # Start telemetry simulation in separate thread
        telemetry_thread = threading.Thread(target=self.simulate_telemetry)
        telemetry_thread.daemon = True
        telemetry_thread.start()
        
        # Run scenarios
        self.simulate_scenarios()
        
        logger.info("NMS Simulator started successfully!")
        logger.info("Access the dashboard at: http://localhost:3000")
        logger.info("Access Prometheus metrics at: http://localhost:8000")
        logger.info("Press Ctrl+C to stop")
        
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            logger.info("Stopping NMS Simulator...")
            self.running = False

if __name__ == "__main__":
    simulator = NMSSimulator()
    simulator.run()

