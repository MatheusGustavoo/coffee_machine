from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from src.services.maquina_service import Maquina
from src.database.connection import get_db
from src.dto.status_dto import StatusResponse

status_router = APIRouter(prefix="/status", tags=["status"])

@status_router.get("", response_model=StatusResponse)
def mostrar_status(db: Session = Depends(get_db)):
    return Maquina.atualizada(db).status()