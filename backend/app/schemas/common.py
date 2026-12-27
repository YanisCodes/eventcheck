from datetime import datetime
from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict

from app.domain.time_utils import ensure_utc

# Datetime toujours renvoyé avec fuseau (SQLite stocke des datetimes naïfs)
UTCDateTime = Annotated[datetime, AfterValidator(ensure_utc)]


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class ErrorOut(BaseModel):
    detail: str
    code: str
