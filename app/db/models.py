"""
SQL Server Models (SQLAlchemy ORM)
Stores: Users, Devices, Thresholds, Alerts, Growth Logs, Schedules
(Time-series sensor data goes to InfluxDB instead)
"""

from sqlalchemy import (
    Column, Integer, String, Float, Boolean, DateTime, Text, Enum, ForeignKey
)
from sqlalchemy.orm import relationship
from datetime import datetime
import enum

from app.db.session import Base


# ========== ENUMS ==========

class AlertLevel(str, enum.Enum):
    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"


class ControllerMode(str, enum.Enum):
    ON_OFF = "on_off"
    PID = "pid"
    FUZZY_PID = "fuzzy_pid"


class GrowthPhase(str, enum.Enum):
    ROOTING = "rooting"          # Mọc rễ
    LEAF_GROWTH = "leaf_growth"  # Ra lá
    RESTING = "resting"          # Nghỉ
    SPIKING = "spiking"          # Ra ngồng hoa
    BLOOMING = "blooming"        # Nở hoa
    POST_BLOOM = "post_bloom"    # Sau nở


class ActuatorType(str, enum.Enum):
    PUMP = "pump"
    FAN = "fan"
    MIST = "mist"
    LIGHT = "light"
    HEATER = "heater"


# ========== MODELS ==========

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, autoincrement=True)
    username = Column(String(50), unique=True, nullable=False, index=True)
    email = Column(String(100), unique=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(100), default="")
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    alerts = relationship("Alert", back_populates="user")
    growth_logs = relationship("GrowthLog", back_populates="user")


class Device(Base):
    __tablename__ = "devices"

    id = Column(Integer, primary_key=True, autoincrement=True)
    device_id = Column(String(50), unique=True, nullable=False, index=True)  # e.g., "esp32-main"
    name = Column(String(100), nullable=False)
    device_type = Column(String(50), default="esp32-s3")
    is_online = Column(Boolean, default=False)
    last_seen = Column(DateTime, nullable=True)
    firmware_version = Column(String(20), default="1.0.0")
    ip_address = Column(String(45), nullable=True)
    controller_mode = Column(
        Enum(ControllerMode),
        default=ControllerMode.FUZZY_PID,
    )
    created_at = Column(DateTime, default=datetime.utcnow)


class Threshold(Base):
    """Configurable alert thresholds per device"""
    __tablename__ = "thresholds"

    id = Column(Integer, primary_key=True, autoincrement=True)
    device_id = Column(String(50), ForeignKey("devices.device_id"), nullable=False)
    parameter = Column(String(50), nullable=False)  # e.g., "temperature", "humidity", "vpd"
    min_value = Column(Float, nullable=True)
    max_value = Column(Float, nullable=True)
    unit = Column(String(20), default="")
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class Alert(Base):
    __tablename__ = "alerts"

    id = Column(Integer, primary_key=True, autoincrement=True)
    level = Column(Enum(AlertLevel), nullable=False)
    title = Column(String(200), nullable=False)
    message = Column(Text, nullable=False)
    parameter = Column(String(50), nullable=True)  # Which sensor triggered
    value = Column(Float, nullable=True)
    threshold = Column(Float, nullable=True)
    is_read = Column(Boolean, default=False)
    is_resolved = Column(Boolean, default=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    device_id = Column(String(50), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    resolved_at = Column(DateTime, nullable=True)

    # Relationships
    user = relationship("User", back_populates="alerts")


class GrowthLog(Base):
    """Track orchid growth phases"""
    __tablename__ = "growth_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    phase = Column(Enum(GrowthPhase), nullable=False)
    notes = Column(Text, default="")
    image_url = Column(String(500), nullable=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    started_at = Column(DateTime, default=datetime.utcnow)
    ended_at = Column(DateTime, nullable=True)

    # Relationships
    user = relationship("User", back_populates="growth_logs")


class Schedule(Base):
    """Watering & lighting schedules"""
    __tablename__ = "schedules"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(100), nullable=False)
    actuator = Column(Enum(ActuatorType), nullable=False)
    start_time = Column(String(5), nullable=False)  # "06:00"
    end_time = Column(String(5), nullable=False)    # "18:00"
    days_of_week = Column(String(20), default="0,1,2,3,4,5,6")  # 0=Mon
    pwm_value = Column(Integer, default=255)  # 0-255
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class ActuatorState(Base):
    """Current state of each actuator"""
    __tablename__ = "actuator_states"

    id = Column(Integer, primary_key=True, autoincrement=True)
    actuator = Column(Enum(ActuatorType), unique=True, nullable=False)
    is_on = Column(Boolean, default=False)
    mode = Column(String(10), default="auto")  # "auto" or "manual"
    pwm_value = Column(Integer, default=0)
    last_changed = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
