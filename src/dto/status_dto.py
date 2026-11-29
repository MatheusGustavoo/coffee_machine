
from pydantic import BaseModel
from src.dto.tipos import Dinheiro

class StatusResponse(BaseModel):
    estado: str
    credito: Dinheiro