from pydantic import BaseModel, Field
from src.dto.tipos import Dinheiro

class CreditoRequest(BaseModel):
    valor: Dinheiro = Field(gt=0)

class CreditoResponse(BaseModel):
    credito: Dinheiro

class TrocoResponse(BaseModel):
    valor_devolvido: Dinheiro
    credito: Dinheiro
    