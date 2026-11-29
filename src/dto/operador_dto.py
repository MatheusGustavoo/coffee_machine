from pydantic import BaseModel, Field
from typing import Literal

from src.dto.tipos import Dinheiro

class LoginRequest(BaseModel):
    usuario: str
    senha: str


class LoginResponse(BaseModel):
    token: str


class ReservatorioResponse(BaseModel):
    item: str
    atual: int
    capacidade: int
    nivel_baixo: bool


class EstoqueResponse(BaseModel):
    reservatorios: list[ReservatorioResponse]


class ReabastecerRequest(BaseModel):
    item: Literal["agua", "cafe", "leite", "chocolate", "acucar", "copos"] #até achar outra lista em outro arquivo
    quantidade: int = Field(gt=0)


class AlterarPrecoRequest(BaseModel):
    preco: Dinheiro = Field(gt=0)


class ManutencaoRequest(BaseModel):
    ativar: bool
