# Zabbix Integration for NMS System

## 🎯 **Overview**

This integration allows you to use Zabbix as an enterprise monitoring solution for the NMS system, providing:

- **Enterprise-grade monitoring** with Zabbix
- **NMS metrics integration** into Zabbix
- **Professional dashboards** and alerting
- **Scalable monitoring** for large deployments

## 🏗️ **Architecture**

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   NMS System    │    │  Zabbix Agent   │    │  Zabbix Server  │
│   (Prometheus)  │────│  (Exporter)     │────│  (MySQL)        │
└─────────────────┘    └─────────────────┘    └─────────────────┘
                                │
                    ┌─────────────▼─────────────┐
                    │     Zabbix Frontend       │
                    │     (Web UI)              │
                    └───────────────────────────┘
```

## 🚀 **Quick Start**

### **Option 1: Run Zabbix with NMS System**

```bash
# Start both NMS and Zabbix
docker-compose -f deploy/docker-compose.yml up -d
docker-compose -f zabbix_integration/docker-compose-zabbix.yml up -d

# Access services
# NMS Grafana: http://localhost:3000
# Zabbix Web: http://localhost:8080 (Admin/zabbix)
```

### **Option 2: Zabbix Only (Enterprise Monitoring)**

```bash
# Start only Zabbix with NMS integration
docker-compose -f zabbix_integration/docker-compose-zabbix.yml up -d

# Access Zabbix
# Web UI: http://localhost:8080 (Admin/zabbix)
```

## 📊 **Zabbix Features**

### **Enterprise Monitoring**
- **Scalable**: Handle thousands of devices
- **Professional**: Enterprise-grade monitoring
- **Flexible**: Custom dashboards and reports
- **Reliable**: Proven in production environments

### **NMS Integration**
- **Device Monitoring**: SNMP, RESTCONF, MQTT devices
- **Alarm Management**: NMS alarms in Zabbix
- **Metrics Collection**: Real-time telemetry
- **Custom Items**: NMS-specific metrics

## 🔧 **Configuration**

### **Zabbix Items (Metrics)**
- `nms.device.up[device_id]` - Device availability
- `nms.device.battery[device_id]` - Battery level
- `nms.device.temperature[device_id]` - Temperature
- `nms.device.rssi[device_id]` - Signal strength
- `nms.alarms.active` - Active alarms count
- `nms.alarms.total` - Total alarms count

### **Zabbix Triggers (Alerts)**
- Device down: `{nms-system:nms.device.up[device_id].last()}=0`
- Low battery: `{nms-system:nms.device.battery[device_id].last()}<20`
- High temperature: `{nms-system:nms.device.temperature[device_id].last()}>40`
- Low signal: `{nms-system:nms.device.rssi[device_id].last()}<-80`

## 📈 **Zabbix vs NMS Comparison**

| Feature | Zabbix | NMS System |
|---------|--------|------------|
| **Purpose** | Enterprise monitoring | IoT device monitoring |
| **Scalability** | High (1000s of devices) | Medium (100s of devices) |
| **Setup** | Complex | Simple |
| **Dashboards** | Zabbix frontend | Grafana |
| **Alerting** | Zabbix triggers | Alertmanager |
| **Storage** | MySQL/PostgreSQL | Prometheus TSDB |
| **Learning Curve** | Steep | Moderate |
| **Cost** | Open source | Open source |

## 🎯 **Use Cases**

### **Choose Zabbix When:**
- ✅ Large enterprise environment
- ✅ Need advanced reporting
- ✅ Complex alerting rules
- ✅ Integration with existing Zabbix
- ✅ Professional support required

### **Choose NMS System When:**
- ✅ IoT-focused monitoring
- ✅ Quick setup needed
- ✅ Modern visualization (Grafana)
- ✅ Prometheus ecosystem
- ✅ Container-based deployment

## 🔧 **Integration Steps**

### **Step 1: Configure Zabbix Host**
1. Access Zabbix Web UI: http://localhost:8080
2. Create host: `nms-system`
3. Add host groups: `NMS Devices`, `NMS Alarms`

### **Step 2: Import NMS Items**
1. Go to Configuration → Hosts
2. Select `nms-system` host
3. Add items for each device:
   - `nms.device.up[sensor-11]`
   - `nms.device.battery[sensor-11]`
   - `nms.device.temperature[sensor-11]`
   - `nms.device.rssi[sensor-11]`

### **Step 3: Create Triggers**
1. Go to Configuration → Hosts → Triggers
2. Create triggers for:
   - Device down
   - Low battery
   - High temperature
   - Low signal

### **Step 4: Create Dashboards**
1. Go to Monitoring → Dashboards
2. Create dashboard for NMS system
3. Add widgets for:
   - Device status
   - Battery levels
   - Temperature trends
   - Alarm counts

## 📊 **Sample Zabbix Dashboard**

### **NMS System Overview**
- **Device Status Map**: Visual device status
- **Battery Levels**: Gauge charts
- **Temperature Trends**: Line graphs
- **Alarm Summary**: Active alarms count
- **Signal Strength**: Radar charts

### **Device Detail View**
- **Individual Device**: Single device metrics
- **Historical Data**: Trends over time
- **Alarm History**: Device-specific alarms
- **Performance**: Response times

## 🚀 **Advanced Features**

### **Zabbix API Integration**
```python
# Get NMS metrics via Zabbix API
import requests

api_url = "http://localhost:8080/api_jsonrpc.php"
headers = {"Content-Type": "application/json"}

# Get device status
data = {
    "jsonrpc": "2.0",
    "method": "item.get",
    "params": {
        "output": "extend",
        "filter": {"key_": "nms.device.up"}
    },
    "id": 1
}
```

### **Custom Scripts**
- **Device Discovery**: Auto-discover NMS devices
- **Bulk Operations**: Mass device configuration
- **Custom Metrics**: NMS-specific measurements
- **Integration Scripts**: Connect with other systems

## 🔧 **Troubleshooting**

### **Common Issues**
1. **Zabbix Agent Not Responding**
   - Check agent configuration
   - Verify network connectivity
   - Check firewall settings

2. **Items Not Updating**
   - Check NMS API availability
   - Verify item configuration
   - Check agent logs

3. **Triggers Not Firing**
   - Verify trigger expressions
   - Check item data
   - Test trigger manually

### **Logs and Debugging**
```bash
# Check Zabbix server logs
docker logs nms-zabbix-server

# Check Zabbix agent logs
docker logs nms-zabbix-agent

# Check NMS exporter logs
docker logs nms-zabbix-exporter
```

## 📚 **Resources**

- **Zabbix Documentation**: https://www.zabbix.com/documentation
- **NMS Integration**: See `zabbix_integration/` directory
- **Sample Configurations**: Included in integration files
- **API Examples**: Python scripts for automation

This integration provides the best of both worlds: NMS system's IoT focus with Zabbix's enterprise capabilities!
