"""
MQTT Service - Handles communication with ESP32 via Mosquitto broker
Subscribes to sensor topics, publishes actuator commands
"""

import asyncio
import json
from typing import Optional, Callable
from contextlib import asynccontextmanager

import aiomqtt

from app.core.config import settings
from app.db.influxdb import influx_client
from app.services.index_calculator import IndexCalculator


# MQTT Topic constants
TOPIC_PREFIX = "orchid"

SENSOR_TOPICS = [
    f"{TOPIC_PREFIX}/sensor/temperature",
    f"{TOPIC_PREFIX}/sensor/humidity",
    f"{TOPIC_PREFIX}/sensor/soil_moisture",
    f"{TOPIC_PREFIX}/sensor/light",
    f"{TOPIC_PREFIX}/sensor/co2",
    f"{TOPIC_PREFIX}/sensor/substrate_temp",
    f"{TOPIC_PREFIX}/sensor/water_level",
]

ACTUATOR_TOPICS = [
    f"{TOPIC_PREFIX}/actuator/pump",
    f"{TOPIC_PREFIX}/actuator/fan",
    f"{TOPIC_PREFIX}/actuator/mist",
    f"{TOPIC_PREFIX}/actuator/light",
    f"{TOPIC_PREFIX}/actuator/heater",
]

SYSTEM_TOPICS = [
    f"{TOPIC_PREFIX}/system/status",
    f"{TOPIC_PREFIX}/ai/prediction",
    f"{TOPIC_PREFIX}/sensor/all",  # Batch sensor data from ESP32
]


class MQTTManager:
    """Manages MQTT connection and message handling"""

    def __init__(self):
        self._client: Optional[aiomqtt.Client] = None
        self._task: Optional[asyncio.Task] = None
        self.is_connected: bool = False
        self._latest_data: dict = {}
        self._listeners: list[Callable] = []  # WebSocket broadcast callbacks
        self._calc = IndexCalculator()

    async def connect(self):
        """Start MQTT listener as background task"""
        self._task = asyncio.create_task(self._listen_forever())

    async def disconnect(self):
        """Stop MQTT listener"""
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
        self.is_connected = False

    async def _listen_forever(self):
        """Main MQTT loop - reconnects on failure"""
        while True:
            try:
                async with aiomqtt.Client(
                    hostname=settings.MQTT_HOST,
                    port=settings.MQTT_PORT,
                    username=settings.MQTT_USERNAME or None,
                    password=settings.MQTT_PASSWORD or None,
                    identifier=settings.MQTT_CLIENT_ID,
                ) as client:
                    self._client = client
                    self.is_connected = True
                    print(f"📡 MQTT connected to {settings.MQTT_HOST}:{settings.MQTT_PORT}")

                    # Subscribe to all topics
                    await client.subscribe(f"{TOPIC_PREFIX}/#")

                    async for message in client.messages:
                        await self._handle_message(message)

            except aiomqtt.MqttError as e:
                self.is_connected = False
                print(f"⚠️ MQTT connection lost: {e}. Reconnecting in 5s...")
                await asyncio.sleep(5)
            except asyncio.CancelledError:
                break

    async def _handle_message(self, message: aiomqtt.Message):
        """Process incoming MQTT messages"""
        topic = str(message.topic)
        try:
            payload = json.loads(message.payload.decode())
        except (json.JSONDecodeError, UnicodeDecodeError):
            payload = message.payload.decode()

        # --- Batch sensor data (ESP32 sends all at once) ---
        if topic == f"{TOPIC_PREFIX}/sensor/all":
            await self._handle_batch_sensor(payload)
            return

        # --- Individual sensor topics ---
        if topic.startswith(f"{TOPIC_PREFIX}/sensor/"):
            sensor_name = topic.split("/")[-1]
            self._latest_data[sensor_name] = payload
            # Notify WebSocket listeners
            for callback in self._listeners:
                await callback(sensor_name, payload)

        # --- System status ---
        elif topic == f"{TOPIC_PREFIX}/system/status":
            print(f"📊 ESP32 status: {payload}")

        # --- AI prediction results from Edge ---
        elif topic == f"{TOPIC_PREFIX}/ai/prediction":
            print(f"🤖 AI prediction: {payload}")

    async def _handle_batch_sensor(self, data: dict):
        """Handle batch sensor data from ESP32 and write to InfluxDB"""
        self._latest_data.update(data)

        # Calculate derived indices
        temp = data.get("temperature", 25.0)
        humidity = data.get("humidity", 60.0)
        light = data.get("light", 10000.0)

        vpd = self._calc.calculate_vpd(temp, humidity)
        dew_point = self._calc.calculate_dew_point(temp, humidity)
        dli = self._calc.accumulate_dli(light)

        # Enrich data with calculated indices
        data["vpd"] = vpd
        data["dew_point"] = dew_point
        data["dli"] = dli

        # Write to InfluxDB
        try:
            influx_client.write_sensor_data(
                temperature=temp,
                humidity=humidity,
                soil_moisture=data.get("soil_moisture", 50.0),
                light=light,
                co2=data.get("co2", 400.0),
                substrate_temp=data.get("substrate_temp", temp),
                water_level=data.get("water_level", 100.0),
                vpd=vpd,
                dli=dli,
                dew_point=dew_point,
            )
        except Exception as e:
            print(f"❌ InfluxDB write error: {e}")

        # Notify all WebSocket listeners
        for callback in self._listeners:
            await callback("all", data)

    # ========== PUBLIC API ==========

    async def publish(self, topic: str, payload: dict):
        """Publish a message to MQTT broker"""
        if self._client and self.is_connected:
            await self._client.publish(
                topic,
                json.dumps(payload).encode(),
                qos=1,
            )

    async def control_actuator(self, actuator: str, state: bool, pwm: int = 255):
        """Send actuator control command to ESP32"""
        topic = f"{TOPIC_PREFIX}/actuator/{actuator}"
        payload = {"state": state, "pwm": pwm}
        await self.publish(topic, payload)

        # Log to InfluxDB
        influx_client.write_actuator_state(actuator, state, pwm)

    async def set_controller_mode(self, mode: str):
        """Switch control algorithm: on_off / pid / fuzzy_pid"""
        await self.publish(f"{TOPIC_PREFIX}/config/controller", {"mode": mode})

    async def update_thresholds(self, thresholds: dict):
        """Push new thresholds to ESP32"""
        await self.publish(f"{TOPIC_PREFIX}/config/threshold", thresholds)

    def get_latest_data(self) -> dict:
        """Return the most recent sensor readings"""
        return self._latest_data.copy()

    def add_listener(self, callback: Callable):
        """Register a WebSocket broadcast callback"""
        self._listeners.append(callback)

    def remove_listener(self, callback: Callable):
        if callback in self._listeners:
            self._listeners.remove(callback)


# --- Singleton ---
mqtt_manager = MQTTManager()
