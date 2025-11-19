"""
Alarm Service FastAPI Application
Handles alarm lifecycle and deduplication
"""

import hashlib
import json
import logging
from datetime import datetime
from typing import List, Optional

from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from prometheus_client import Counter, Gauge, Histogram, start_http_server
from sqlalchemy.orm import Session

from database import get_db
from models import (
    Alarm, AlarmCreate, AlarmResponse, AlarmState, AlarmUpdate,
    EventCreate, EventResponse
)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Prometheus metrics
alarms_created = Counter('alarms_created_total', 'Total alarms created', ['device_id', 'symptom'])
alarms_acknowledged = Counter('alarms_acknowledged_total', 'Total alarms acknowledged', ['device_id'])
alarms_resolved = Counter('alarms_resolved_total', 'Total alarms resolved', ['device_id'])
events_received = Counter('events_received_total', 'Total events received', ['device_id', 'event_type'])
active_alarms = Gauge('active_alarms_total', 'Total active alarms', ['state'])
alarm_processing_time = Histogram('alarm_processing_seconds', 'Alarm processing time')

# Create FastAPI app
app = FastAPI(
    title="NMS Alarm Service",
    description="Alarm lifecycle management with deduplication",
    version="1.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def generate_deduplication_key(device_id: str, symptom: str) -> str:
    """Generate deduplication key for alarm"""
    key_string = f"{device_id}:{symptom}"
    return hashlib.md5(key_string.encode()).hexdigest()


def create_or_update_alarm(
    db: Session,
    device_id: str,
    symptom: str,
    source: str = None,
    data: dict = None
) -> Alarm:
    """Create new alarm or update existing one"""
    deduplication_key = generate_deduplication_key(device_id, symptom)
    
    # Check if alarm already exists
    existing_alarm = db.query(Alarm).filter(
        Alarm.deduplication_key == deduplication_key
    ).first()
    
    if existing_alarm:
        # Update existing alarm if it's resolved
        if existing_alarm.state == AlarmState.RESOLVED:
            existing_alarm.state = AlarmState.OPEN
            existing_alarm.created_at = datetime.utcnow()
            existing_alarm.acknowledged_at = None
            existing_alarm.resolved_at = None
            existing_alarm.acknowledged_by = None
            existing_alarm.notes = None
            if data:
                existing_alarm.data = json.dumps(data)
            if source:
                existing_alarm.source = source
            db.commit()
            db.refresh(existing_alarm)
            logger.info(f"Reopened alarm {existing_alarm.id} for {device_id}")
        return existing_alarm
    else:
        # Create new alarm
        alarm_data = {
            "device_id": device_id,
            "symptom": symptom,
            "deduplication_key": deduplication_key,
            "state": AlarmState.OPEN,
            "source": source,
            "data": json.dumps(data) if data else None
        }
        
        alarm = Alarm(**alarm_data)
        db.add(alarm)
        db.commit()
        db.refresh(alarm)
        
        alarms_created.labels(device_id=device_id, symptom=symptom).inc()
        logger.info(f"Created new alarm {alarm.id} for {device_id}: {symptom}")
        return alarm


@app.on_event("startup")
async def startup_event():
    """Initialize database and start metrics server"""
    from database import create_tables
    create_tables()
    
    # Start Prometheus metrics server
    start_http_server(8003)
    logger.info("Started Prometheus metrics server on port 8003")


@app.post("/events", response_model=dict)
async def receive_event(
    event: EventCreate,
    db: Session = Depends(get_db)
):
    """Receive event and create/update alarm"""
    start_time = datetime.utcnow()
    
    try:
        events_received.labels(
            device_id=event.device_id,
            event_type=event.event_type
        ).inc()
        
        # Map event types to symptoms
        symptom_mapping = {
            'device_down': 'Device Down',
            'device_offline': 'Device Offline',
            'low_battery': 'Low Battery',
            'high_temperature': 'High Temperature',
            'low_signal': 'Low Signal',
            'stale_telemetry': 'Stale Telemetry'
        }
        
        symptom = symptom_mapping.get(event.event_type, event.event_type)
        
        # Create or update alarm
        alarm = create_or_update_alarm(
            db=db,
            device_id=event.device_id,
            symptom=symptom,
            source=event.source,
            data=event.data
        )
        
        # Update metrics
        processing_time = (datetime.utcnow() - start_time).total_seconds()
        alarm_processing_time.observe(processing_time)
        
        return {
            "status": "success",
            "alarm_id": alarm.id,
            "deduplication_key": alarm.deduplication_key
        }
        
    except Exception as e:
        logger.error(f"Error processing event: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to process event"
        )


@app.get("/alarms", response_model=List[AlarmResponse])
async def get_alarms(
    device_id: Optional[str] = None,
    state: Optional[AlarmState] = None,
    limit: int = 100,
    db: Session = Depends(get_db)
):
    """Get alarms with optional filtering"""
    query = db.query(Alarm)
    
    if device_id:
        query = query.filter(Alarm.device_id == device_id)
    if state:
        query = query.filter(Alarm.state == state)
    
    alarms = query.order_by(Alarm.created_at.desc()).limit(limit).all()
    
    # Update active alarms metric
    active_alarms.labels(state=AlarmState.OPEN).set(
        db.query(Alarm).filter(Alarm.state == AlarmState.OPEN).count()
    )
    active_alarms.labels(state=AlarmState.ACKNOWLEDGED).set(
        db.query(Alarm).filter(Alarm.state == AlarmState.ACKNOWLEDGED).count()
    )
    
    return alarms


@app.get("/alarms/{alarm_id}", response_model=AlarmResponse)
async def get_alarm(
    alarm_id: int,
    db: Session = Depends(get_db)
):
    """Get specific alarm by ID"""
    alarm = db.query(Alarm).filter(Alarm.id == alarm_id).first()
    if not alarm:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Alarm not found"
        )
    return alarm


@app.post("/alarms/{alarm_id}/acknowledge", response_model=AlarmResponse)
async def acknowledge_alarm(
    alarm_id: int,
    acknowledged_by: str,
    notes: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """Acknowledge an alarm"""
    alarm = db.query(Alarm).filter(Alarm.id == alarm_id).first()
    if not alarm:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Alarm not found"
        )
    
    if alarm.state == AlarmState.RESOLVED:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot acknowledge resolved alarm"
        )
    
    alarm.state = AlarmState.ACKNOWLEDGED
    alarm.acknowledged_at = datetime.utcnow()
    alarm.acknowledged_by = acknowledged_by
    alarm.notes = notes
    
    db.commit()
    db.refresh(alarm)
    
    alarms_acknowledged.labels(device_id=alarm.device_id).inc()
    logger.info(f"Alarm {alarm_id} acknowledged by {acknowledged_by}")
    
    return alarm


@app.post("/alarms/{alarm_id}/resolve", response_model=AlarmResponse)
async def resolve_alarm(
    alarm_id: int,
    resolved_by: str,
    notes: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """Resolve an alarm"""
    alarm = db.query(Alarm).filter(Alarm.id == alarm_id).first()
    if not alarm:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Alarm not found"
        )
    
    alarm.state = AlarmState.RESOLVED
    alarm.resolved_at = datetime.utcnow()
    alarm.acknowledged_by = resolved_by
    if notes:
        alarm.notes = notes
    
    db.commit()
    db.refresh(alarm)
    
    alarms_resolved.labels(device_id=alarm.device_id).inc()
    logger.info(f"Alarm {alarm_id} resolved by {resolved_by}")
    
    return alarm


@app.put("/alarms/{alarm_id}", response_model=AlarmResponse)
async def update_alarm(
    alarm_id: int,
    alarm_update: AlarmUpdate,
    db: Session = Depends(get_db)
):
    """Update alarm"""
    alarm = db.query(Alarm).filter(Alarm.id == alarm_id).first()
    if not alarm:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Alarm not found"
        )
    
    update_data = alarm_update.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(alarm, field, value)
    
    if alarm_update.state == AlarmState.ACKNOWLEDGED and not alarm.acknowledged_at:
        alarm.acknowledged_at = datetime.utcnow()
    elif alarm_update.state == AlarmState.RESOLVED and not alarm.resolved_at:
        alarm.resolved_at = datetime.utcnow()
    
    db.commit()
    db.refresh(alarm)
    
    return alarm


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "service": "alarm-service"}


@app.get("/metrics")
async def metrics():
    """Prometheus metrics endpoint"""
    from prometheus_client import generate_latest, CONTENT_TYPE_LATEST
    from fastapi import Response
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8003)

