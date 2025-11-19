FROM python:3.11-slim

WORKDIR /app

# Install required packages
RUN pip install requests prometheus-client

# Copy application files
COPY zabbix_exporter.py .
COPY requirements.txt .

# Create scripts directory
RUN mkdir -p /app/scripts

# Copy scripts
COPY scripts/ /app/scripts/
RUN chmod +x /app/scripts/*.sh

# Expose port
EXPOSE 8004

# Run the exporter
CMD ["python", "zabbix_exporter.py"]
