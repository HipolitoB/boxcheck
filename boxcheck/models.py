"""Data models and ISO container specifications for boxcheck."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class ContainerType(Enum):
    """Standard ISO dry shipping container specifications."""

    DV20 = ("20dv", "20' Standard Dry Van (20' DV)", 28_200.0, 33.2)
    DV40 = ("40dv", "40' Standard Dry Van (40' DV)", 26_700.0, 67.7)
    HC40 = ("40hc", "40' High Cube (40' HC)", 26_500.0, 76.4)

    def __init__(
        self,
        code: str,
        label: str,
        max_payload_kg: float,
        max_volume_cbm: float,
    ) -> None:
        self.code = code
        self.label = label
        self.max_payload_kg = max_payload_kg
        self.max_volume_cbm = max_volume_cbm

    @classmethod
    def from_code(cls, code: str) -> "ContainerType":
        normalized = code.strip().lower()
        for member in cls:
            if member.code == normalized:
                return member
        valid = ", ".join(m.code for m in cls)
        raise ValueError(f"Unknown container type '{code}'. Choose from: {valid}")


class FreightMode(Enum):
    """Freight billing mode determining volumetric weight conversion factor."""

    SEA = ("sea", "LCL Sea Freight", 1000.0)
    AIR = ("air", "Air Freight", 167.0)

    def __init__(self, code: str, label: str, volumetric_factor: float) -> None:
        self.code = code
        self.label = label
        self.volumetric_factor = volumetric_factor

    @classmethod
    def from_code(cls, code: str) -> "FreightMode":
        normalized = code.strip().lower()
        for member in cls:
            if member.code == normalized:
                return member
        valid = ", ".join(m.code for m in cls)
        raise ValueError(f"Unknown freight mode '{code}'. Choose from: {valid}")


@dataclass(frozen=True)
class CargoItem:
    """A single validated line item from a packing list CSV."""

    row_number: int
    sku: str
    description: str
    boxes: int
    length_cm: float
    width_cm: float
    height_cm: float
    gross_weight_kg: float
    hs_code: str

    @property
    def cbm(self) -> float:
        """Total cubic meters for all boxes in this line item."""
        return self.boxes * (self.length_cm * self.width_cm * self.height_cm) / 1_000_000.0


@dataclass(frozen=True)
class ValidationIssue:
    """A row-level or container-level validation failure."""

    scope: str
    field: str
    message: str

    def to_dict(self) -> dict[str, str]:
        return {"scope": self.scope, "field": self.field, "message": self.message}


@dataclass
class ValidationReport:
    """Complete validation and load summary for a packing list."""

    container: ContainerType
    mode: FreightMode
    items: list[CargoItem] = field(default_factory=list)
    issues: list[ValidationIssue] = field(default_factory=list)

    @property
    def total_boxes(self) -> int:
        return sum(item.boxes for item in self.items)

    @property
    def total_cbm(self) -> float:
        return sum(item.cbm for item in self.items)

    @property
    def total_gross_weight_kg(self) -> float:
        return sum(item.gross_weight_kg for item in self.items)

    @property
    def volumetric_weight_kg(self) -> float:
        return self.total_cbm * self.mode.volumetric_factor

    @property
    def chargeable_weight_kg(self) -> float:
        return max(self.total_gross_weight_kg, self.volumetric_weight_kg)

    @property
    def billing_basis(self) -> str:
        if self.volumetric_weight_kg > self.total_gross_weight_kg:
            return "volumetric"
        return "actual"

    @property
    def volume_utilization_pct(self) -> float:
        return (self.total_cbm / self.container.max_volume_cbm) * 100.0

    @property
    def weight_utilization_pct(self) -> float:
        return (self.total_gross_weight_kg / self.container.max_payload_kg) * 100.0

    @property
    def is_valid(self) -> bool:
        return len(self.issues) == 0

    def to_dict(self) -> dict[str, Any]:
        return {
            "status": "PASS" if self.is_valid else "FAIL",
            "container": {
                "code": self.container.code,
                "label": self.container.label,
                "max_payload_kg": self.container.max_payload_kg,
                "max_volume_cbm": self.container.max_volume_cbm,
            },
            "mode": {
                "code": self.mode.code,
                "label": self.mode.label,
                "volumetric_factor_kg_per_cbm": self.mode.volumetric_factor,
            },
            "summary": {
                "valid_rows": len(self.items),
                "total_boxes": self.total_boxes,
                "total_cbm": round(self.total_cbm, 4),
                "volume_utilization_pct": round(self.volume_utilization_pct, 2),
                "total_gross_weight_kg": round(self.total_gross_weight_kg, 2),
                "weight_utilization_pct": round(self.weight_utilization_pct, 2),
                "volumetric_weight_kg": round(self.volumetric_weight_kg, 2),
                "chargeable_weight_kg": round(self.chargeable_weight_kg, 2),
                "billing_basis": self.billing_basis,
            },
            "issues": [issue.to_dict() for issue in self.issues],
        }
