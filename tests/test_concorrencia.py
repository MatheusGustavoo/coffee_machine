import asyncio
import os
from collections.abc import Iterator
from decimal import Decimal
from uuid import uuid4

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import create_engine, func, select, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from main import app
from src.database.base import Base
from src.database.connection import get_db
from src.database.init_db import popular_estoque, popular_maquina, popular_produtos
from src.models.maquina_model import EstadoMaquina, Maquina as MaquinaModel
from src.models.pedido_model import Pedido as PedidoModel


def _criar_engine_postgres(url: str) -> tuple[Engine, Engine, str]:
    admin_engine = create_engine(url)
    schema = f"regressao_{uuid4().hex}"
    engine = None
    try:
        with admin_engine.begin() as conexao:
            conexao.execute(text(f'CREATE SCHEMA "{schema}"'))

        engine = create_engine(
            url, connect_args={"options": f"-csearch_path={schema}"}
        )
        Base.metadata.create_all(engine)
        with Session(engine) as sessao:
            popular_produtos(sessao)
            popular_estoque(sessao)
            popular_maquina(sessao)
            sessao.commit()
        return engine, admin_engine, schema
    except Exception:
        if engine is not None:
            engine.dispose()
        with admin_engine.begin() as conexao:
            conexao.execute(text(f'DROP SCHEMA IF EXISTS "{schema}" CASCADE'))
        admin_engine.dispose()
        raise


@pytest.mark.integration
def test_requisicoes_concorrentes_preservam_estado_e_credito(db, monkeypatch) -> None:
    engines = [db.get_bind()]
    postgres_url = os.getenv("TEST_DATABASE_URL")
    postgres_engine = None
    admin_engine = None
    schema = None
    if postgres_url:
        postgres_engine, admin_engine, schema = _criar_engine_postgres(postgres_url)
        engines.append(postgres_engine)
    monkeypatch.setenv("OPERADOR_USUARIO", "operador")
    monkeypatch.setenv("OPERADOR_SENHA", "segredo")

    async def validar_banco(engine: Engine) -> None:
        fabrica_sessoes = sessionmaker(bind=engine, expire_on_commit=False)

        def obter_db() -> Iterator[Session]:
            with fabrica_sessoes() as sessao:
                yield sessao

        override_anterior = app.dependency_overrides.get(get_db)
        app.dependency_overrides[get_db] = obter_db
        try:
            with Session(engine) as sessao:
                maquina = sessao.get(MaquinaModel, 1)
                maquina.estado = EstadoMaquina.PRONTA
                maquina.credito = Decimal("40.00")
                sessao.commit()

            transport = ASGITransport(app=app, raise_app_exceptions=False)
            async with AsyncClient(
                transport=transport, base_url="http://test"
            ) as cliente:
                pedidos = await asyncio.gather(
                    *(
                        cliente.post(
                            "/pedidos", json={"produto_id": 1, "acucar": 0}
                        )
                        for _ in range(10)
                    )
                )

                with Session(engine) as sessao:
                    maquina = sessao.get(MaquinaModel, 1)
                    maquina.estado = EstadoMaquina.PRONTA
                    maquina.credito = Decimal("0.00")
                    sessao.commit()

                creditos = await asyncio.gather(
                    *(
                        cliente.post("/credito", json={"valor": 2})
                        for _ in range(10)
                    )
                )

                login = await cliente.post(
                    "/operador/login",
                    json={"usuario": "operador", "senha": "segredo"},
                )
                cabecalho_operador = {
                    "Authorization": f"Bearer {login.json()['token']}"
                }
                validacoes = await asyncio.gather(
                    cliente.put(
                        "/operador/produtos/1/preco",
                        json={"preco": 0.001},
                        headers=cabecalho_operador,
                    ),
                    cliente.put(
                        "/operador/produtos/1/preco",
                        json={"preco": 100000000},
                        headers=cabecalho_operador,
                    ),
                    cliente.get("/pedidos/2147483648"),
                    cliente.post("/pedidos/2147483648/cancelar"),
                    cliente.put(
                        "/operador/produtos/2147483648/preco",
                        json={"preco": 5.0},
                        headers=cabecalho_operador,
                    ),
                    cliente.post(
                        "/pedidos",
                        json={"produto_id": 2147483648, "acucar": 0},
                    ),
                )

            assert [resposta.status_code for resposta in pedidos].count(201) == 1
            assert [resposta.status_code for resposta in pedidos].count(409) == 9
            assert all(
                resposta.json()["erro"] == "MAQUINA_OCUPADA"
                for resposta in pedidos
                if resposta.status_code == 409
            )
            assert all(resposta.status_code == 200 for resposta in creditos)
            assert all(resposta.status_code == 400 for resposta in validacoes)
            assert all(
                resposta.json()["erro"] == "DADOS_INVALIDOS"
                for resposta in validacoes
            )

            with Session(engine) as sessao:
                maquina = sessao.get(MaquinaModel, 1)
                assert maquina.credito == Decimal("20.00")
                assert sessao.scalar(
                    select(func.count()).select_from(PedidoModel)
                ) == 1
        finally:
            if override_anterior is None:
                app.dependency_overrides.pop(get_db, None)
            else:
                app.dependency_overrides[get_db] = override_anterior

    async def executar():
        for engine in engines:
            await validar_banco(engine)

    try:
        asyncio.run(executar())
    finally:
        if postgres_engine is not None:
            postgres_engine.dispose()
            assert admin_engine is not None
            assert schema is not None
            with admin_engine.begin() as conexao:
                conexao.execute(text(f'DROP SCHEMA "{schema}" CASCADE'))
            admin_engine.dispose()
