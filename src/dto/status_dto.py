from decimal import Decimal

from pydantic import BaseModel

class StatusResponse(BaseModel):
    estado: str
    credito: Decimal