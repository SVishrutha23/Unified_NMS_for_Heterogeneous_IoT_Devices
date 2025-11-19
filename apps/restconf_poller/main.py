#!/usr/bin/env python3
"""
RESTCONF Poller Service
Polls RESTCONF endpoints and exposes metrics to Prometheus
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
from aiohttp import BasicAuth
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
device_response_time = Histogram('device_response_time_seconds', 'Device response time', ['device_id'])
device_cpu_usage = Gauge('device_cpu_percent', 'Device CPU usage', ['device_id'])
device_memory_usage = Gauge('device_memory_percent', 'Device memory usage', ['device_id'])
device_temperature = Gauge('device_temperature_celsius', 'Device temperature', ['device_id'])
device_interface_status = Gauge('device_interface_status', 'Interface status', ['device_id', 'interface'])
device_last_seen = Gauge('device_last_seen_timestamp', 'Last seen timestamp', ['device_id'])

poll_errors = Counter('restconf_poll_errors_total', 'Total polling errors', ['device_id', 'error_type'])
poll_success = Counter('restconf_poll_success_total', 'Total successful polls', ['device_id'])


class DeviceConfig(BaseModel):
    device_id: str
    type: str
    address: str
    auth: str
    extra: str


class RESTCONFPoller:
    def __init__(self, inventory_file: str):
        self.inventory_file = inventory_file
        self.devices: List[DeviceConfig] = []
        self.session: Optional[aiohttp.ClientSession] = None
        self.running = True
        
        # Setup signal handlers
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)

    def _signal_handler(self, signum, frame):
        logger.info(f"Received signal {signum}, shutting down...")
        self.running = False

    async def load_inventory(self):
        """Load device inventory from CSV file"""
        try:
            with open(self.inventory_file, 'r') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    if row['type'] == 'RESTCONF':
                        device = DeviceConfig(**row)
                        self.devices.append(device)
                        logger.info(f"Loaded RESTCONF device: {device.device_id}")
        except Exception as e:
            logger.error(f"Failed to load inventory: {e}")
            raise

    async def create_session(self):
        """Create aiohttp session with SSL context"""
        connector = aiohttp.TCPConnector(ssl=False)  # For demo purposes
        timeout = aiohttp.ClientTimeout(total=30)
        self.session = aiohttp.ClientSession(connector=connector, timeout=timeout)

    async def close_session(self):
        """Close aiohttp session"""
        if self.session:
            await self.session.close()

    def parse_auth(self, auth_string: str) -> Optional[BasicAuth]:
        """Parse authentication string"""
        if not auth_string:
            return None
        try:
            user, password = auth_string.split(':', 1)
            return BasicAuth(user, password)
        except ValueError:
            logger.warning(f"Invalid auth format: {auth_string}")
            return None

    def parse_yang_paths(self, extra: str) -> List[str]:
        """Parse YANG paths from extra field"""
        try:
            yang_paths = []
            for item in extra.split(';'):
                if item.startswith('yang_paths='):
                    paths = item.split('=', 1)[1]
                    yang_paths = paths.split(',')
                    break
            return yang_paths
        except Exception as e:
            logger.warning(f"Failed to parse YANG paths: {e}")
            return []

    async def poll_device(self, device: DeviceConfig):
        """Poll a single RESTCONF device"""
        start_time = asyncio.get_event_loop().time()
        
        try:
            auth = self.parse_auth(device.auth)
            yang_paths = self.parse_yang_paths(device.extra)
            
            if not yang_paths:
                logger.warning(f"No YANG paths configured for {device.device_id}")
                return

            for path in yang_paths:
                url = f"{device.address}/restconf/data/{path}"
                
                try:
                    async with self.session.get(url, auth=auth) as response:
                        if response.status == 200:
                            data = await response.json()
                            await self.process_device_data(device, data)
                            poll_success.labels(device_id=device.device_id).inc()
                        else:
                            logger.warning(f"HTTP {response.status} for {device.device_id} at {path}")
                            device_up.labels(device_id=device.device_id, type=device.type).set(0)
                            
                except Exception as e:
                    logger.error(f"Error polling {device.device_id}: {e}")
                    poll_errors.labels(device_id=device.device_id, error_type=type(e).__name__).inc()
                    device_up.labels(device_id=device.device_id, type=device.type).set(0)

            # Update device status
            response_time = asyncio.get_event_loop().time() - start_time
            device_up.labels(device_id=device.device_id, type=device.type).set(1)
            device_response_time.labels(device_id=device.device_id).observe(response_time)
            device_last_seen.labels(device_id=device.device_id).set_to_current_time()

        except Exception as e:
            logger.error(f"Failed to poll {device.device_id}: {e}")
            poll_errors.labels(device_id=device.device_id, error_type=type(e).__name__).inc()
            device_up.labels(device_id=device.device_id, type=device.type).set(0)

    async def process_device_data(self, device: DeviceConfig, data: dict):
        """Process RESTCONF response data and update metrics"""
        try:
            # Extract system information
            if 'ietf-system:system' in str(data):
                system_data = data.get('ietf-system:system', {})
                
                # CPU usage (if available)
                if 'cpu-usage' in system_data:
                    cpu_data = system_data['cpu-usage']
                    if isinstance(cpu_data, dict) and 'cpu-utilization' in cpu_data:
                        cpu_usage = cpu_data['cpu-utilization']
                        device_cpu_usage.labels(device_id=device.device_id).set(cpu_usage)

                # Memory usage (if available)
                if 'memory-usage' in system_data:
                    memory_data = system_data['memory-usage']
                    if isinstance(memory_data, dict) and 'memory-utilization' in memory_data:
                        memory_usage = memory_data['memory-utilization']
                        device_memory_usage.labels(device_id=device.device_id).set(memory_usage)

            # Extract interface information
            if 'ietf-interfaces:interfaces' in str(data):
                interfaces_data = data.get('ietf-interfaces:interfaces', {})
                if 'interface' in interfaces_data:
                    for interface in interfaces_data['interface']:
                        if isinstance(interface, dict):
                            interface_name = interface.get('name', 'unknown')
                            admin_status = interface.get('admin-status', 'unknown')
                            oper_status = interface.get('oper-status', 'unknown')
                            
                            # Convert status to numeric
                            status_value = 1 if oper_status == 'up' else 0
                            device_interface_status.labels(
                                device_id=device.device_id,
                                interface=interface_name
                            ).set(status_value)

            # Temperature (if available in system data)
            if 'temperature' in str(data):
                temp_data = data.get('temperature', {})
                if isinstance(temp_data, dict) and 'value' in temp_data:
                    temperature = temp_data['value']
                    device_temperature.labels(device_id=device.device_id).set(temperature)

        except Exception as e:
            logger.error(f"Error processing data for {device.device_id}: {e}")

    async def poll_all_devices(self):
        """Poll all RESTCONF devices"""
        while self.running:
            try:
                tasks = [self.poll_device(device) for device in self.devices]
                await asyncio.gather(*tasks, return_exceptions=True)
                
                # Wait before next poll cycle
                await asyncio.sleep(30)  # Poll every 30 seconds
                
            except Exception as e:
                logger.error(f"Error in poll cycle: {e}")
                await asyncio.sleep(10)

    async def run(self):
        """Main run loop"""
        try:
            # Load inventory
            await self.load_inventory()
            logger.info(f"Loaded {len(self.devices)} RESTCONF devices")

            # Create HTTP session
            await self.create_session()

            # Start Prometheus metrics server
            start_http_server(int(os.getenv('PROMETHEUS_PORT', '8001')))
            logger.info("Started Prometheus metrics server on port 8001")

            # Start polling
            await self.poll_all_devices()

        except Exception as e:
            logger.error(f"Fatal error: {e}")
            sys.exit(1)
        finally:
            await self.close_session()


async def main():
    """Main entry point"""
    inventory_file = os.getenv('INVENTORY_FILE', '/app/inventory/devices.csv')
    poller = RESTCONFPoller(inventory_file)
    await poller.run()


if __name__ == '__main__':
    asyncio.run(main())

