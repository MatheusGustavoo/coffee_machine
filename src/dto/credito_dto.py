from decimal import Decimal

from pydantic import BaseModel, Field

class CreditoRequest(BaseModel):
    valor: Decimal = Field(gt=0)

class CreditoResponse(BaseModel):
    credito: Decimal

class TrocoResponse(BaseModel):
    valor_devolvido: Decimal
    credito: Decimal
    