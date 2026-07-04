"""
Sensor API Routes
GET /api/sensors/latest - Real-time sensor + indices
GET /api/sensors/history - Historical data with aggregation
GET /api/sensors/indices - VPD, DLI, Dew Point, Heat Index
"""

from fastapi import APIRouter, Query
from typing import Optional

from app.services.mqtt_service import mqtt_manager
from app.services.index_calculator import IndexCalculator
from app.db.influxdb import influx_client

router = APIRouter()
calc = IndexCalculator()


@router.get("/latest")
async def get_latest_sensors():
    """Get the most recent sensor readings + calculated indices"""
    data = mqtt_manager.get_latest_data()
    print("BACKEND DATA:", data)

    if not data:
        # Fallback: query InfluxDB
        data = influx_client.query_latest()

    # Calculate indices if raw data available
    temp = data.get("temperature", 25.0)
    humidity = data.get("humidity", 60.0)
    light = data.get("light", 10000.0)

    indices = calc.evaluate_all(temp, humidity, light)
    data.update(indices)

    return {"status": "ok", "data": data}


@router.get("/history")
async def get_sensor_history(
    field: str = Query("temperature", description="Sensor field to query"),
    hours: int = Query(24, ge=1, le=720, description="Hours of history"),
    aggregate: str = Query("5m", description="Aggregation window (1m, 5m, 15m, 1h)"),
):
    """Get historical sensor data from InfluxDB"""
    data = influx_client.query_sensor_history(
        field=field,
        hours=hours,
        aggregate_window=aggregate,
    )
    return {"status": "ok", "field": field, "count": len(data), "data": data}


@router.get("/indices")
async def get_environmental_indices():
    """Get calculated environmental indices (VPD, DLI, Dew Point, Heat Index)"""
    data = mqtt_manager.get_latest_data()
    temp = data.get("temperature", 25.0)
    humidity = data.get("humidity", 60.0)
    light = data.get("light", 10000.0)

    return {
        "status": "ok",
        "indices": {
            "vpd": {
                "value": calc.calculate_vpd(temp, humidity),
                "unit": "kPa",
                "optimal_range": "0.4 - 1.2",
                "description": "Vapor Pressure Deficit",
            },
            "dli": {
                "value": calc.get_current_dli(),
                "unit": "mol/m²/day",
                "target": 5.0,
                "description": "Daily Light Integral (accumulated today)",
            },
            "dew_point": {
                "value": calc.calculate_dew_point(temp, humidity),
                "unit": "°C",
                "description": "Dew Point Temperature",
            },
            "heat_index": {
                "value": calc.calculate_heat_index(temp, humidity),
                "unit": "°C",
                "description": "Heat Index (thermal stress)",
            },
        },
    }
