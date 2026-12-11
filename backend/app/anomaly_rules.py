"""Configurable rules for synthetic telemetry; no trained model."""
from dataclasses import dataclass
import os
from uuid import UUID
from pydantic import BaseModel, Field, model_validator


class RuleSettings(BaseModel):
    low_level_percent: float = Field(default=20, gt=0, lt=100, allow_inf_nan=False)
    recovery_level_percent: float = Field(default=25, gt=0, le=100, allow_inf_nan=False)
    outlet_threshold_lpm: float = Field(default=18, gt=0, le=200, allow_inf_nan=False)
    imbalance_threshold_lpm: float = Field(default=8, gt=0, le=200, allow_inf_nan=False)
    imbalance_ticks: int = Field(default=3, ge=1, le=30)
    offline_seconds: float = Field(default=6, ge=2, le=120, allow_inf_nan=False)

    @model_validator(mode="after")
    def validate_recovery(self):
        if self.recovery_level_percent <= self.low_level_percent:
            raise ValueError("Recovery must exceed the low-level threshold")
        return self

    @classmethod
    def from_environment(cls):
        return cls(**{key: os.environ["AQUASMART_RULE_" + key.upper()] for key in cls.model_fields
                      if "AQUASMART_RULE_" + key.upper() in os.environ})


@dataclass(frozen=True)
class Violation:
    sensor_id: UUID
    rule_code: str
    severity: str
    message: str


class AnomalyRules:
    def __init__(self, settings):
        self.settings = settings
        self._low_sensors = set()
        self._imbalance_counts = {}

    def evaluate(self, sensors, readings, last_seen, now):
        violations, flows = [], {}
        rules = self.settings
        for sensor in sensors:
            if sensor["status"] != "enabled":
                continue
            sensor_id = sensor["id"]
            if (now - last_seen[sensor_id]).total_seconds() >= rules.offline_seconds:
                violations.append(Violation(sensor_id, "sensor_offline", "warning",
                    f"Simulación: sensor sin comunicación durante al menos {rules.offline_seconds:g} s."))
                continue
            reading = readings.get(sensor_id)
            if reading is None:
                continue
            value = reading["value"]
            if sensor["measurement_kind"] == "level":
                if value < rules.low_level_percent:
                    self._low_sensors.add(sensor_id)
                elif value >= rules.recovery_level_percent:
                    self._low_sensors.discard(sensor_id)
                if sensor_id in self._low_sensors:
                    violations.append(Violation(sensor_id, "low_level", "critical",
                        f"Simulación: nivel críticamente bajo; umbral {rules.low_level_percent:g}%."))
            else:
                flows.setdefault(sensor["tank_id"], {})[sensor["flow_role"]] = (sensor_id, value)
                if sensor["flow_role"] == "outlet" and value > rules.outlet_threshold_lpm:
                    violations.append(Violation(sensor_id, "possible_leak", "warning",
                        f"Simulación: salida mayor a {rules.outlet_threshold_lpm:g} L/min en baja demanda. "
                        "Posible consumo anómalo; requiere verificación humana."))
        for tank_id in {sensor["tank_id"] for sensor in sensors}:
            pair = flows.get(tank_id, {})
            imbalanced = "inlet" in pair and "outlet" in pair and (
                pair["outlet"][1] - pair["inlet"][1] > rules.imbalance_threshold_lpm)
            self._imbalance_counts[tank_id] = self._imbalance_counts.get(tank_id, 0) + 1 if imbalanced else 0
            if self._imbalance_counts[tank_id] >= rules.imbalance_ticks:
                violations.append(Violation(pair["outlet"][0], "flow_imbalance", "warning",
                    f"Simulación: desequilibrio salida−entrada mayor a {rules.imbalance_threshold_lpm:g} L/min "
                    f"durante {rules.imbalance_ticks} ciclos. Posible fuga; no confirmada."))
        return violations
