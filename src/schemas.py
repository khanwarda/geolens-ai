"""The only data Gemini may supply. No answer, code, endpoint or tool fields."""

from datetime import date, datetime
from typing import Literal, Self
from zoneinfo import ZoneInfo

from pydantic import BaseModel, ConfigDict, Field, model_validator

from .weather_service import TIMEZONE

City = Literal["Karachi", "Lahore", "Islamabad"]
Operation = Literal["average", "maximum", "minimum", "hottest", "coldest", "days_above"]


class Intent(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, allow_inf_nan=False, frozen=True)

    status: Literal["ready", "ambiguous", "unsupported", "out_of_scope"]
    language: Literal["english", "roman_urdu"]
    cities: tuple[City, ...] = Field(max_length=3)
    start_date: date | None
    end_date: date | None
    operation: Operation | None
    threshold_c: float | None
    threshold_metric: Literal["max", "mean", "min"] | None

    @model_validator(mode="after")
    def validate_request(self) -> Self:
        if self.status != "ready":
            if self.cities or any(v is not None for v in (
                self.start_date, self.end_date, self.operation, self.threshold_c, self.threshold_metric
            )):
                raise ValueError("Only ready queries may contain analysis parameters.")
            return self
        if not self.cities or len(set(self.cities)) != len(self.cities):
            raise ValueError("Select distinct supported cities.")
        if not self.start_date or not self.end_date or not self.operation:
            raise ValueError("Missing operation or period.")
        today = datetime.now(ZoneInfo(TIMEZONE)).date()
        if not date(1940, 1, 1) <= self.start_date <= self.end_date < today:
            raise ValueError("The period must be historical and ordered.")
        if self.operation == "days_above":
            if self.threshold_c is None or self.threshold_metric is None:
                raise ValueError("Specify a threshold and daily metric.")
        elif self.threshold_c is not None or self.threshold_metric is not None:
            raise ValueError("Thresholds apply only to counts.")
        return self
