from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from src.database.connection import get_db
from src.dto.produto_dto import ProdutoResponse
from src.services.produto_service import ProdutoService

produtos_router = APIRouter(prefix="/produtos", tags=["produtos"])


@produtos_router.get("", response_model=list[ProdutoResponse])
def listar_produtos(db: Session = Depends(get_db)):
    return ProdutoService(db).listar_produtos()
