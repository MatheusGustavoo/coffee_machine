from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from src.excessoes.excessoes import ErroDominio


def registrar_handlers(app: FastAPI) -> None:
    @app.exception_handler(ErroDominio)
    async def tratar_erro_dominio(request: Request, erro: ErroDominio) -> JSONResponse:
        return JSONResponse(
            status_code=erro.status_code,
            content={"erro": erro.codigo, "mensagem": str(erro)},
        )

    @app.exception_handler(RequestValidationError)
    async def tratar_validacao(
        request: Request, erro: RequestValidationError
    ) -> JSONResponse:
        return JSONResponse(
            status_code=400,
            content={
                "erro": "DADOS_INVALIDOS",
                "mensagem": "Dados da requisição inválidos.",
                "detalhes": jsonable_encoder(erro.errors()),
            },
        )
