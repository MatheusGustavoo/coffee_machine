from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from src.dto.credito_dto import CreditoResponse, CreditoRequest
from src.services.credito_service import CreditoService
from src.database.connection import get_db
from src.routes.respostas_erro import erros


credito_router = APIRouter(prefix="/credito", tags=["credito"])

@credito_router.post("", response_model=CreditoResponse, responses=erros(400, 409))
def inserir_credito(request: CreditoRequest, db: Session = Depends(get_db)):
    return CreditoService(db).inserir_credito(request.valor)