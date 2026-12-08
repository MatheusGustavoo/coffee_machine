from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, Path
from sqlalchemy.orm import Session

from src.database.connection import get_db
from src.dto.operador_dto import (
    AlterarPrecoRequest,
    EstoqueResponse,
    LoginRequest,
    LoginResponse,
    ManutencaoRequest,
    ReabastecerRequest,
    ReservatorioResponse,
)
from src.dto.produto_dto import ProdutoResponse
from src.dto.relatorio_dto import RelatorioResponse
from src.dto.status_dto import StatusResponse
from src.dto.tipos import MAXIMO_ID_BANCO, MINIMO_ID_BANCO
from src.routes.respostas_erro import erros
from src.routes.seguranca import exigir_operador
from src.services.auth_service import AuthService
from src.services.estoque_service import EstoqueService
from src.services.maquina_service import Maquina
from src.services.produto_service import ProdutoService
from src.services.relatorio_service import RelatorioService

operador_router = APIRouter(prefix="/operador", tags=["operador"])

protegido = [Depends(exigir_operador)]

@operador_router.post("/login", response_model=LoginResponse, responses=erros(400, 401))
def autenticar_operador(request: LoginRequest):
    return AuthService().login(request)

@operador_router.get(
    "/estoque", response_model=EstoqueResponse, dependencies=protegido,
    responses=erros(401),
)
def mostrar_estoque(db:Session = Depends(get_db)):
    return EstoqueService(db).listar_estoque()

@operador_router.post(
    "/estoque/reabastecer", response_model=ReservatorioResponse, dependencies=protegido,
    responses=erros(400, 401, 422, 503),
)
def repor_ingrediente(request: ReabastecerRequest, db: Session = Depends(get_db)):
    return EstoqueService(db).reabastecer_estoque(request.item, request.quantidade)

@operador_router.put(
    "/produtos/{id}/preco", response_model=ProdutoResponse, dependencies=protegido,
    responses=erros(400, 401, 404),
)
def alterar_preco(
    id: Annotated[int, Path(ge=MINIMO_ID_BANCO, le=MAXIMO_ID_BANCO)],
    request: AlterarPrecoRequest,
    db: Session = Depends(get_db),
):
    return ProdutoService(db).atualizar_preco_por_id(id, request.preco)

@operador_router.post(
    "/manutencao", response_model=StatusResponse, dependencies=protegido,
    responses=erros(400, 401, 409),
)
def modo_manutencao(request: ManutencaoRequest, db: Session = Depends(get_db)):
    return Maquina.atualizada(db).alterar_manutencao(request.ativar)

@operador_router.post(
    "/limpeza", response_model=StatusResponse, dependencies=protegido,
    responses=erros(401, 503),
)
def registrar_limpeza(db: Session = Depends(get_db)):
    return Maquina.atualizada(db).registrar_limpeza()

@operador_router.get(
    "/relatorio", response_model=RelatorioResponse, dependencies=protegido,
    responses=erros(400, 401),
)
def gerar_relatorio(inicio: date, fim: date, db: Session = Depends(get_db)):
    return RelatorioService(db).gerar(inicio, fim)
