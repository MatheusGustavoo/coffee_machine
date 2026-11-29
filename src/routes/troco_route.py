from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from src.dto.credito_dto import TrocoResponse
from src.services.credito_service import CreditoService
from src.database.connection import get_db


troco_router = APIRouter(prefix="/troco", tags=["troco"])

@troco_router.post("", response_model=TrocoResponse)
def devolver_troco(db: Session = Depends(get_db)):
    return CreditoService(db).devolver_credito()