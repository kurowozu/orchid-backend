"""
Environmental Index Calculator
Calculates VPD, DLI, Dew Point, Heat Index from raw sensor data
These indices add scientific value without extra hardware
"""

import math
from datetime import datetime, timedelta


class IndexCalculator:
    """Calculate derived environmental indices for Phalaenopsis orchids"""

    def __init__(self):
        self._dli_accumulator: float = 0.0
        self._dli_last_reset: datetime = datetime.utcnow().replace(
            hour=0, minute=0, second=0, microsecond=0
        )
        self._last_dli_time: datetime = datetime.utcnow()

    # ========== VPD (Vapor Pressure Deficit) ==========
    # Ideal for Phalaenopsis: 0.4 - 1.2 kPa

    @staticmethod
    def calculate_vpd(temperature: float, humidity: float) -> float:
        """
        VPD = SVP × (1 - RH/100)
        SVP = 0.6108 × e^(17.27 × T / (T + 237.3))
        
        Args:
            temperature: Air temperature in °C
            humidity: Relative humidity in %
            
        Returns:
            VPD in kPa
        """
        svp = 0.6108 * math.exp((17.27 * temperature) / (temperature + 237.3))
        vpd = svp * (1 - humidity / 100)
        return round(max(0, vpd), 3)

    # ========== DLI (Daily Light Integral) ==========
    # Ideal for Phalaenopsis: 4-6 mol/m²/day

    def accumulate_dli(self, lux: float) -> float:
        """
        DLI = Σ(lux × 0.0185 × Δt) / 1,000,000
        Accumulates throughout the day, resets at midnight
        
        Args:
            lux: Current light intensity in lux
            
        Returns:
            Accumulated DLI in mol/m²/day
        """
        now = datetime.utcnow()

        # Reset at midnight
        midnight = now.replace(hour=0, minute=0, second=0, microsecond=0)
        if now.date() > self._dli_last_reset.date():
            self._dli_accumulator = 0.0
            self._dli_last_reset = midnight

        # Calculate time delta in seconds
        dt = (now - self._last_dli_time).total_seconds()
        self._last_dli_time = now

        # PPFD ≈ lux × 0.0185 (approximate conversion for full spectrum)
        ppfd = lux * 0.0185  # µmol/m²/s

        # Accumulate: DLI += PPFD × Δt / 1,000,000
        self._dli_accumulator += (ppfd * dt) / 1_000_000

        return round(self._dli_accumulator, 3)

    def get_current_dli(self) -> float:
        return round(self._dli_accumulator, 3)

    # ========== Dew Point ==========
    # If T_leaf ≤ Dew Point → condensation → fungal disease risk!

    @staticmethod
    def calculate_dew_point(temperature: float, humidity: float) -> float:
        """
        Td = (237.3 × α) / (17.27 - α)
        α = ln(RH/100) + (17.27 × T) / (237.3 + T)
        
        Args:
            temperature: Air temperature in °C
            humidity: Relative humidity in %
            
        Returns:
            Dew point in °C
        """
        if humidity <= 0:
            humidity = 0.1
        alpha = math.log(humidity / 100) + (17.27 * temperature) / (237.3 + temperature)
        dew_point = (237.3 * alpha) / (17.27 - alpha)
        return round(dew_point, 2)

    # ========== Heat Index ==========

    @staticmethod
    def calculate_heat_index(temperature: float, humidity: float) -> float:
        """
        Simplified Rothfusz regression for Heat Index
        Evaluates thermal stress on the plant
        
        Args:
            temperature: Air temperature in °C
            humidity: Relative humidity in %
            
        Returns:
            Heat index in °C
        """
        # Convert to Fahrenheit for the formula
        t_f = temperature * 9 / 5 + 32

        # Simple formula (valid for T > 80°F / 26.7°C)
        if t_f < 80:
            hi_f = 0.5 * (t_f + 61.0 + ((t_f - 68.0) * 1.2) + (humidity * 0.094))
        else:
            hi_f = (
                -42.379
                + 2.04901523 * t_f
                + 10.14333127 * humidity
                - 0.22475541 * t_f * humidity
                - 0.00683783 * t_f**2
                - 0.05481717 * humidity**2
                + 0.00122874 * t_f**2 * humidity
                + 0.00085282 * t_f * humidity**2
                - 0.00000199 * t_f**2 * humidity**2
            )

        # Convert back to Celsius
        hi_c = (hi_f - 32) * 5 / 9
        return round(hi_c, 2)

    # ========== Evaluate all indices ==========

    def evaluate_all(self, temperature: float, humidity: float, lux: float) -> dict:
        """Calculate all indices at once"""
        return {
            "vpd": self.calculate_vpd(temperature, humidity),
            "dli": self.accumulate_dli(lux),
            "dew_point": self.calculate_dew_point(temperature, humidity),
            "heat_index": self.calculate_heat_index(temperature, humidity),
        }
