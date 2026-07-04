"""
Actuator Control API Routes
POST /api/actuators/control - Control pump, fan, mist, light, heater
"""

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.db.session import get_db
from app.db.models import ActuatorState, ActuatorType
from app.services.mqtt_service import mqtt_manager

router = APIRouter()


class ActuatorControlRequest(BaseModel):
    actuator: ActuatorType
    state: bool
    mode: str = Field("manual", pattern="^(auto|manual)$")
    pwm: int = Field(255, ge=0, le=255)


class ActuatorControlResponse(BaseModel):
    status: str
    actuator: str
    state: bool
    mode: str
    pwm: int


@router.post("/control", response_model=ActuatorControlResponse)
async def control_actuator(
    req: ActuatorControlRequest,
    db: AsyncSession = Depends(get_db),
):
    """Control an actuator (pump/fan/mist/light/heater)"""

    # Send command to ESP32 via MQTT
    await mqtt_manager.control_actuator(
        actuator=req.actuator.value,
        state=req.state,
        pwm=req.pwm,
    )

    # Update state in SQL Server
    result = await db.execute(
        select(ActuatorState).where(ActuatorState.actuator == req.actuator)
    )
    actuator_state = result.scalar_one_or_none()

    if actuator_state:
        actuator_state.is_on = req.state
        actuator_state.mode = req.mode
        actuator_state.pwm_value = req.pwm
    else:
        actuator_state = ActuatorState(
            actuator=req.actuator,
            is_on=req.state,
            mode=req.mode,
            pwm_value=req.pwm,
        )
        db.add(actuator_state)

    await db.flush()

    return ActuatorControlResponse(
        status="ok",
        actuator=req.actuator.value,
        state=req.state,
        mode=req.mode,
        pwm=req.pwm,
    )


@router.get("/status")
async def get_all_actuator_status(db: AsyncSession = Depends(get_db)):
    """Get current status of all actuators"""
    result = await db.execute(select(ActuatorState))
    states = result.scalars().all()

    return {
        "status": "ok",
        "actuators": [
            {
                "actuator": s.actuator.value,
                "is_on": s.is_on,
                "mode": s.mode,
                "pwm": s.pwm_value,
                "last_changed": s.last_changed.isoformat() if s.last_changed else None,
            }
            for s in states
        ],
    }
