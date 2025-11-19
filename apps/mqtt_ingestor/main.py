#!/usr/bin/env python3
"""
MQTT Ingestor Service
Subscribes to MQTT topics and converts telemetry to Prometheus metrics
"""

import asyncio
import csv
import json
import logging
import os
import signal
import sys
from typing import Dict, List, Optional
from urllib.parse import urlparse

import aiohttp
import paho.mqtt.client as mqtt
from prometheus_client import Counter, Gauge, Histogram, start_http_server
from pydantic import BaseModel

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Prometheus metrics
device_up = Gauge('device_up', 'Device availability', ['device_id', 'type'])
device_battery = Gauge('device_battery_percent', 'Device battery level', ['device_id'])
device_temperature = Gauge('device_temperature_celsius', 'Device temperature', ['device_id'])
device_rssi = Gauge('device_rssi_dbm', 'Device signal strength', ['device_id'])
device_last_seen = Gauge('device_last_seen_timestamp', 'Last seen timestamp', ['device_id'])

mqtt_messages_received = Counter('mqtt_messages_total', 'Total MQTT messages received', ['device_id', 'topic'])
mqtt_processing_errors = Counter('mqtt_processing_errors_total', 'Total MQTT processing errors', ['device_id', 'error_type'])
alarm_events_sent = Counter('alarm_events_sent_total', 'Total alarm events sent', ['device_id', 'event_type'])


class DeviceConfig(BaseModel):
    device_id: str
    type: str
    address: str
    auth: str
    extra: str


class MQTTIngestor:
    def __init__(self, inventory_file: str, mqtt_broker: str, alarm_service_url: str):
        self.inventory_file = inventory_file
        self.mqtt_broker = mqtt_broker
        self.alarm_service_url = alarm_service_url
        self.devices: List[DeviceConfig] = []
        self.client: Optional[mqtt.Client] = None
        self.session: Optional[aiohttp.ClientSession] = None
        self.running = True
        
        # Setup signal handlers
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)

    def _signal_handler(self, signum, frame):
        logger.info(f"Received signal {signum}, shutting down...")
        self.running = False
        if self.client:
            self.client.disconnect()

    async def load_inventory(self):
        """Load device inventory from CSV file"""
        try:
            with open(self.inventory_file, 'r') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    if row['type'] == 'MQTT':
                        device = DeviceConfig(**row)
                        self.devices.append(device)
                        logger.info(f"Loaded MQTT device: {device.device_id}")
        except Exception as e:
            logger.error(f"Failed to load inventory: {e}")
            raise

    def parse_topics(self, extra: str) -> List[str]:
        """Parse MQTT topics from extra field"""
        try:
            topics = []
            for item in extra.split(';'):
                if item.startswith('topics='):
                    topic_list = item.split('=', 1)[1]
                    topics = topic_list.split(',')
                    break
            return topics
        except Exception as e:
            logger.warning(f"Failed to parse topics: {e}")
            return []

    def on_connect(self, client, userdata, flags, rc):
        """MQTT connection callback"""
        if rc == 0:
            logger.info("Connected to MQTT broker")
            # Subscribe to all device topics
            for device in self.devices:
                topics = self.parse_topics(device.extra)
                for topic in topics:
                    client.subscribe(topic)
                    logger.info(f"Subscribed to topic: {topic}")
        else:
            logger.error(f"Failed to connect to MQTT broker: {rc}")

    def on_disconnect(self, client, userdata, rc):
        """MQTT disconnection callback"""
        logger.warning(f"Disconnected from MQTT broker: {rc}")

    def on_message(self, client, userdata, msg):
        """MQTT message callback"""
        try:
            topic = msg.topic
            payload = msg.payload.decode('utf-8')
            
            # Extract device_id from topic (assuming format: telemetry/device_id/...)
            topic_parts = topic.split('/')
            if len(topic_parts) >= 2:
                device_id = topic_parts[1]
            else:
                device_id = 'unknown'
            
            # Update metrics
            mqtt_messages_received.labels(device_id=device_id, topic=topic).inc()
            device_up.labels(device_id=device_id, type='MQTT').set(1)
            device_last_seen.labels(device_id=device_id).set_to_current_time()
            
            # Process telemetry data
            asyncio.create_task(self.process_telemetry(device_id, topic, payload))
            
        except Exception as e:
            logger.error(f"Error processing MQTT message: {e}")
            mqtt_processing_errors.labels(device_id='unknown', error_type=type(e).__name__).inc()

    async def process_telemetry(self, device_id: str, topic: str, payload: str):
        """Process telemetry data and update metrics"""
        try:
            data = json.loads(payload)
            
            # Extract common telemetry fields
            if 'battery' in data:
                battery_level = float(data['battery'])
                device_battery.labels(device_id=device_id).set(battery_level)
                
                # Check for low battery alarm
                if battery_level < 20:
                    await self.send_alarm_event(device_id, 'low_battery', {
                        'battery_level': battery_level,
                        'threshold': 20
                    })
            
            if 'temperature' in data:
                temperature = float(data['temperature'])
                device_temperature.labels(device_id=device_id).set(temperature)
                
                # Check for high temperature alarm
                if temperature > 80:
                    await self.send_alarm_event(device_id, 'high_temperature', {
                        'temperature': temperature,
                        'threshold': 80
                    })
            
            if 'rssi' in data:
                rssi = float(data['rssi'])
                device_rssi.labels(device_id=device_id).set(rssi)
                
                # Check for low signal alarm
                if rssi < -80:
                    await self.send_alarm_event(device_id, 'low_signal', {
                        'rssi': rssi,
                        'threshold': -80
                    })
            
            # Check for device status
            if 'status' in data:
                status = data['status']
                if status == 'offline':
                    device_up.labels(device_id=device_id, type='MQTT').set(0)
                    await self.send_alarm_event(device_id, 'device_offline', {
                        'status': status
                    })
            
        except json.JSONDecodeError as e:
            logger.error(f"Invalid JSON in telemetry from {device_id}: {e}")
            mqtt_processing_errors.labels(device_id=device_id, error_type='JSONDecodeError').inc()
        except Exception as e:
            logger.error(f"Error processing telemetry from {device_id}: {e}")
            mqtt_processing_errors.labels(device_id=device_id, error_type=type(e).__name__).inc()

    async def send_alarm_event(self, device_id: str, event_type: str, data: dict):
        """Send alarm event to alarm service"""
        try:
            if not self.session:
                return
                
            event = {
                'device_id': device_id,
                'event_type': event_type,
                'timestamp': asyncio.get_event_loop().time(),
                'data': data,
                'source': 'mqtt_ingestor'
            }
            
            async with self.session.post(
                f"{self.alarm_service_url}/events",
                json=event,
                headers={'Content-Type': 'application/json'}
            ) as response:
                if response.status == 200:
                    alarm_events_sent.labels(device_id=device_id, event_type=event_type).inc()
                    logger.info(f"Sent alarm event for {device_id}: {event_type}")
                else:
                    logger.warning(f"Failed to send alarm event: {response.status}")
                    
        except Exception as e:
            logger.error(f"Error sending alarm event: {e}")

    async def create_session(self):
        """Create aiohttp session"""
        self.session = aiohttp.ClientSession()

    async def close_session(self):
        """Close aiohttp session"""
        if self.session:
            await self.session.close()

    def setup_mqtt_client(self):
        """Setup MQTT client"""
        self.client = mqtt.Client()
        self.client.on_connect = self.on_connect
        self.client.on_disconnect = self.on_disconnect
        self.client.on_message = self.on_message
        
        # Parse broker URL
        broker_url = urlparse(self.mqtt_broker)
        host = broker_url.hostname or 'localhost'
        port = broker_url.port or 1883
        
        try:
            self.client.connect(host, port, 60)
            logger.info(f"Connecting to MQTT broker at {host}:{port}")
        except Exception as e:
            logger.error(f"Failed to connect to MQTT broker: {e}")
            raise

    async def run(self):
        """Main run loop"""
        try:
            # Load inventory
            await self.load_inventory()
            logger.info(f"Loaded {len(self.devices)} MQTT devices")

            # Create HTTP session for alarm service
            await self.create_session()

            # Start Prometheus metrics server
            start_http_server(int(os.getenv('PROMETHEUS_PORT', '8002')))
            logger.info("Started Prometheus metrics server on port 8002")

            # Setup and start MQTT client
            self.setup_mqtt_client()
            self.client.loop_start()

            # Keep running until interrupted
            while self.running:
                await asyncio.sleep(1)

        except Exception as e:
            logger.error(f"Fatal error: {e}")
            sys.exit(1)
        finally:
            if self.client:
                self.client.loop_stop()
                self.client.disconnect()
            await self.close_session()


async def main():
    """Main entry point"""
    inventory_file = os.getenv('INVENTORY_FILE', '/app/inventory/devices.csv')
    mqtt_broker = os.getenv('MQTT_BROKER', 'mqtt://localhost:1883')
    alarm_service_url = os.getenv('ALARM_SERVICE_URL', 'http://localhost:8003')
    
    ingestor = MQTTIngestor(inventory_file, mqtt_broker, alarm_service_url)
    await ingestor.run()


if __name__ == '__main__':
    asyncio.run(main())

