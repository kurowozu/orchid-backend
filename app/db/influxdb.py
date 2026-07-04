"""
InfluxDB client for time-series sensor data
"""

from influxdb_client import InfluxDBClient, Point, WritePrecision
from influxdb_client.client.write_api import SYNCHRONOUS
from datetime import datetime, timedelta
from typing import Optional

from app.core.config import settings


class InfluxDBManager:
    """Manages InfluxDB connections for time-series sensor data"""

    def __init__(self):
        self._client: Optional[InfluxDBClient] = None
        self._write_api = None
        self._query_api = None
        self._connect()

    def _connect(self):
        self._client = InfluxDBClient(
            url=settings.INFLUXDB_URL,
            token=settings.INFLUXDB_TOKEN,
            org=settings.INFLUXDB_ORG,
        )
        self._write_api = self._client.write_api(write_options=SYNCHRONOUS)
        self._query_api = self._client.query_api()

    def health(self) -> bool:
        """Check InfluxDB connection health"""
        try:
            return self._client.ping()
        except Exception:
            return False

    def close(self):
        if self._client:
            self._client.close()

    # ========== WRITE ==========

    def write_sensor_data(
        self,
        temperature: float,
        humidity: float,
        soil_moisture: float,
        light: float,
        co2: float,
        substrate_temp: float,
        water_level: float,
        vpd: float,
        dli: float,
        dew_point: float,
    ):
        """Write a batch of sensor readings to InfluxDB"""
        points = [
            Point("environment")
            .tag("source", "esp32")
            .field("temperature", temperature)
            .field("humidity", humidity)
            .field("soil_moisture", soil_moisture)
            .field("light", light)
            .field("co2", co2)
            .field("substrate_temp", substrate_temp)
            .field("water_level", water_level)
            .field("vpd", vpd)
            .field("dli", dli)
            .field("dew_point", dew_point)
        ]
        self._write_api.write(
            bucket=settings.INFLUXDB_BUCKET,
            org=settings.INFLUXDB_ORG,
            record=points,
        )

    def write_actuator_state(self, actuator: str, state: bool, pwm: int = 0):
        """Log actuator on/off events"""
        point = (
            Point("actuator")
            .tag("device", actuator)
            .field("state", 1 if state else 0)
            .field("pwm", pwm)
            .time(datetime.utcnow(), WritePrecision.S)
        )
        self._write_api.write(
            bucket=settings.INFLUXDB_BUCKET,
            org=settings.INFLUXDB_ORG,
            record=point,
        )

    # ========== QUERY ==========

    def query_sensor_history(
        self,
        field: str = "temperature",
        hours: int = 24,
        aggregate_window: str = "5m",
    ) -> list[dict]:
        """Query sensor history with aggregation"""
        query = f'''
        from(bucket: "{settings.INFLUXDB_BUCKET}")
            |> range(start: -{hours}h)
            |> filter(fn: (r) => r["_measurement"] == "environment")
            |> filter(fn: (r) => r["_field"] == "{field}")
            |> aggregateWindow(every: {aggregate_window}, fn: mean, createEmpty: false)
            |> yield(name: "mean")
        '''
        tables = self._query_api.query(query, org=settings.INFLUXDB_ORG)
        results = []
        for table in tables:
            for record in table.records:
                results.append({
                    "time": record.get_time().isoformat(),
                    "value": round(record.get_value(), 2),
                    "field": record.get_field(),
                })
        return results

    def query_latest(self) -> dict:
        """Get the most recent sensor reading"""
        query = f'''
        from(bucket: "{settings.INFLUXDB_BUCKET}")
            |> range(start: -5m)
            |> filter(fn: (r) => r["_measurement"] == "environment")
            |> last()
        '''
        tables = self._query_api.query(query, org=settings.INFLUXDB_ORG)
        latest = {}
        for table in tables:
            for record in table.records:
                latest[record.get_field()] = round(record.get_value(), 2)
        return latest

    def query_daily_stats(self, date: Optional[str] = None) -> dict:
        """Get min/max/avg for a specific day (for daily reports)"""
        if date is None:
            date = datetime.utcnow().strftime("%Y-%m-%d")

        stats = {}
        for func in ["min", "max", "mean"]:
            query = f'''
            from(bucket: "{settings.INFLUXDB_BUCKET}")
                |> range(start: {date}T00:00:00Z, stop: {date}T23:59:59Z)
                |> filter(fn: (r) => r["_measurement"] == "environment")
                |> {func}()
            '''
            tables = self._query_api.query(query, org=settings.INFLUXDB_ORG)
            for table in tables:
                for record in table.records:
                    field = record.get_field()
                    if field not in stats:
                        stats[field] = {}
                    stats[field][func] = round(record.get_value(), 2)
        return stats


# --- Singleton ---
influx_client = InfluxDBManager()
