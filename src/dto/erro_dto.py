from typing import Any

from pydantic import BaseModel


class ErroResponse(BaseModel):
    erro: str
    mensagem: str
    detalhes: list[Any] | None = None
