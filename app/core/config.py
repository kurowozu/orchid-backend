"""
Core configuration - Environment variables & Settings
"""

from pydantic_settings import BaseSettings
from typing import List
import os


class Settings(BaseSettings):
    """Application settings loaded from environment variables / .env file"""

    # --- App ---
    APP_NAME: str = "Orchid AIoT Backend"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = True

    # --- SQL Server ---
    SQLSERVER_HOST: str = "localhost"
    SQLSERVER_PORT: int = 1433
    SQLSERVER_USER: str = "sa"
    SQLSERVER_PASSWORD: str = "YourPassword123!"
    SQLSERVER_DB: str = "orchid_aiot"
    SQLSERVER_DRIVER: str = "ODBC+Driver+18+for+SQL+Server"

    @property
    def SQLSERVER_URL(self) -> str:
        import urllib.parse
        # Cấu hình chuỗi kết nối chuẩn cho Windows Auth và ODBC
        driver_name = self.SQLSERVER_DRIVER.replace('+', ' ')
        conn_str = (
            f"Driver={{{driver_name}}};"
            f"Server=localhost\\WINCC;"
            f"Database={self.SQLSERVER_DB};"
            f"Trusted_Connection=yes;"
            f"TrustServerCertificate=yes;"
        )
        quoted = urllib.parse.quote_plus(conn_str)
        return f"mssql+aioodbc:///?odbc_connect={quoted}"

    # --- InfluxDB ---
    INFLUXDB_URL: str = "http://localhost:8086"
    INFLUXDB_TOKEN: str = "your-influxdb-token"
    INFLUXDB_ORG: str = "orchid-org"
    INFLUXDB_BUCKET: str = "orchid_sensors"

    # --- MQTT (Mosquitto) ---
    MQTT_HOST: str = "localhost"
    MQTT_PORT: int = 1883
    MQTT_USERNAME: str = ""
    MQTT_PASSWORD: str = ""
    MQTT_CLIENT_ID: str = "orchid-backend"

    # --- CORS ---
    CORS_ORIGINS: List[str] = ["http://localhost:3000", "http://localhost:5173"]

    # --- JWT Auth ---
    JWT_SECRET_KEY: str = "super-secret-key-change-in-production"
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_MINUTES: int = 1440  # 24 hours

    # --- Firebase (Push Notification) ---
    FIREBASE_CREDENTIALS_PATH: str = "firebase-credentials.json"

    # --- OpenWeatherMap ---
    OPENWEATHER_API_KEY: str = ""
    OPENWEATHER_LAT: float = 10.8231  # HCM City default
    OPENWEATHER_LON: float = 106.6297

    # --- Orchid Thresholds (defaults for Phalaenopsis) ---
    TEMP_DAY_MIN: float = 21.0
    TEMP_DAY_MAX: float = 27.0
    TEMP_NIGHT_MIN: float = 15.0
    TEMP_NIGHT_MAX: float = 21.0
    HUMIDITY_MIN: float = 50.0
    HUMIDITY_MAX: float = 70.0
    SOIL_MOISTURE_MIN: float = 40.0
    SOIL_MOISTURE_MAX: float = 60.0
    VPD_MIN: float = 0.4
    VPD_MAX: float = 1.2
    DLI_TARGET: float = 5.0  # mol/m²/day
    LIGHT_MAX: float = 30000.0  # lux
    CO2_MAX: float = 1500.0  # ppm

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()
