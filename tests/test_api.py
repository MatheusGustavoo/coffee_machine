import pytest
from fastapi.testclient import TestClient

from main import app
from src.database.connection import get_db


@pytest.fixture
def cliente(db):
    app.dependency_overrides[get_db] = lambda: db
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.fixture
def token(cliente, monkeypatch) -> str:
    monkeypatch.setenv("OPERADOR_USUARIO", "operador")
    monkeypatch.setenv("OPERADOR_SENHA", "segredo")
    resposta = cliente.post(
        "/operador/login", json={"usuario": "operador", "senha": "segredo"}
    )
    return resposta.json()["token"]


@pytest.mark.integration
def test_listar_produtos_devolve_o_cardapio_como_no_enunciado(cliente) -> None:
    resposta = cliente.get("/produtos")

    assert resposta.status_code == 200
    cardapio = resposta.json()
    assert len(cardapio) == 5
    assert cardapio[3] == {
        "id": 4,
        "nome": "Cappuccino",
        "preco": 6.5,
        "tempo_preparo_s": 12,
        "disponivel": True,
    }


@pytest.mark.integration
def test_fluxo_completo_do_enunciado(cliente, concluir_preparo) -> None:
    assert cliente.post("/credito", json={"valor": 10.00}).json() == {"credito": 10.0}

    pedido = cliente.post("/pedidos", json={"produto_id": 4, "acucar": 2})
    assert pedido.status_code == 201
    corpo = pedido.json()
    assert corpo["id"] == 1
    assert corpo["produto"] == "Cappuccino"
    assert corpo["acucar"] == 2
    assert corpo["status"] == "EM_PREPARO"
    assert corpo["preco"] == 6.5
    assert corpo["credito_restante"] == 3.5
    assert "previsao_termino" in corpo

    ocupada = cliente.post("/pedidos", json={"produto_id": 1, "acucar": 0})
    assert ocupada.status_code == 409
    assert ocupada.json()["erro"] == "MAQUINA_OCUPADA"

    assert cliente.get("/status").json() == {"estado": "PREPARANDO", "credito": 3.5}

    concluir_preparo()

    assert cliente.get("/pedidos/1").json() == {
        "id": 1,
        "produto": "Cappuccino",
        "status": "CONCLUIDO",
    }

    sem_credito = cliente.post("/pedidos", json={"produto_id": 5, "acucar": 0})
    assert sem_credito.status_code == 402
    assert sem_credito.json() == {
        "erro": "CREDITO_INSUFICIENTE",
        "mensagem": "Crédito insuficiente: R$ 3,50 não cobre o preço de R$ 7,00.",
    }

    troco = cliente.post("/troco")
    assert troco.status_code == 200
    assert troco.json() == {"valor_devolvido": 3.5, "credito": 0.0}


@pytest.mark.integration
def test_cancelar_pedido_pela_api(cliente) -> None:
    cliente.post("/credito", json={"valor": 10.00})
    cliente.post("/pedidos", json={"produto_id": 4, "acucar": 0})

    resposta = cliente.post("/pedidos/1/cancelar")

    assert resposta.status_code == 200
    assert resposta.json()["status"] == "CANCELADO"
    assert cliente.get("/status").json() == {"estado": "PRONTA", "credito": 10.0}


@pytest.mark.integration
@pytest.mark.parametrize(
    ("rota", "corpo", "status"),
    [
        ("/pedidos", {"produto_id": 4, "acucar": 5}, 400),
        ("/pedidos", {"produto_id": 4}, 400),
        ("/credito", {"valor": 3.00}, 400),
        ("/pedidos", {"produto_id": 99, "acucar": 0}, 404),
    ],
)
def test_erros_de_entrada_seguem_a_tabela_do_enunciado(
    cliente, rota: str, corpo: dict, status: int
) -> None:
    cliente.post("/credito", json={"valor": 10.00})

    resposta = cliente.post(rota, json=corpo)

    assert resposta.status_code == status
    assert "erro" in resposta.json()


@pytest.mark.integration
def test_operador_sem_token_recebe_401(cliente) -> None:
    resposta = cliente.get("/operador/estoque")

    assert resposta.status_code == 401
    assert resposta.json() == {
        "erro": "NAO_AUTORIZADO",
        "mensagem": "Token ausente ou inválido.",
    }


@pytest.mark.integration
def test_login_com_senha_errada_recebe_401(cliente, monkeypatch) -> None:
    monkeypatch.setenv("OPERADOR_USUARIO", "operador")
    monkeypatch.setenv("OPERADOR_SENHA", "segredo")

    resposta = cliente.post("/operador/login", json={"usuario": "operador", "senha": "x"})

    assert resposta.status_code == 401


@pytest.mark.integration
def test_login_com_senha_com_acento(cliente, monkeypatch) -> None:
    monkeypatch.setenv("OPERADOR_USUARIO", "operador")
    monkeypatch.setenv("OPERADOR_SENHA", "coração")

    correto = cliente.post(
        "/operador/login", json={"usuario": "operador", "senha": "coração"}
    )
    incorreto = cliente.post(
        "/operador/login", json={"usuario": "operador", "senha": "coracao"}
    )

    assert correto.status_code == 200
    assert "token" in correto.json()
    assert incorreto.status_code == 401


@pytest.mark.integration
def test_operador_com_token_consulta_o_estoque(cliente, token) -> None:
    resposta = cliente.get("/operador/estoque", headers={"Authorization": f"Bearer {token}"})

    assert resposta.status_code == 200
    reservatorios = resposta.json()["reservatorios"]
    assert {"item": "agua", "atual": 2000, "capacidade": 2000, "nivel_baixo": False} in reservatorios
    assert {r["item"] for r in reservatorios} == {
        "agua", "cafe", "leite", "chocolate", "acucar", "copos",
    }


@pytest.mark.integration
def test_fluxo_de_manutencao_do_operador(cliente, token) -> None:
    cabecalho = {"Authorization": f"Bearer {token}"}

    assert cliente.post("/operador/manutencao", json={"ativar": True}, headers=cabecalho).json()["estado"] == "MANUTENCAO"

    bloqueado = cliente.post("/credito", json={"valor": 5.00})
    assert bloqueado.status_code == 200
    pedido = cliente.post("/pedidos", json={"produto_id": 1, "acucar": 0})
    assert pedido.status_code == 503

    preco = cliente.put("/operador/produtos/1/preco", json={"preco": 5.25}, headers=cabecalho)
    assert preco.status_code == 200
    assert preco.json()["preco"] == 5.25

    reposicao = cliente.post(
        "/operador/estoque/reabastecer", json={"item": "agua", "quantidade": 10}, headers=cabecalho
    )
    assert reposicao.status_code == 422

    assert cliente.post("/operador/limpeza", headers=cabecalho).status_code == 200
    assert cliente.post("/operador/manutencao", json={"ativar": False}, headers=cabecalho).json()["estado"] == "PRONTA"


@pytest.mark.integration
def test_relatorio_do_operador(cliente, token, concluir_preparo) -> None:
    from datetime import date

    cliente.post("/credito", json={"valor": 10.00})
    cliente.post("/pedidos", json={"produto_id": 4, "acucar": 0})
    concluir_preparo()
    hoje = date.today().isoformat()

    resposta = cliente.get(
        f"/operador/relatorio?inicio={hoje}&fim={hoje}",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert resposta.status_code == 200
    assert resposta.json() == {
        "quantidade_total": 1,
        "faturamento_total": 6.5,
        "por_bebida": [{"produto": "Cappuccino", "quantidade": 1, "faturamento": 6.5}],
    }


ROTAS_DO_OPERADOR = [
    ("get", "/operador/estoque", None),
    ("post", "/operador/estoque/reabastecer", {"item": "agua", "quantidade": 10}),
    ("put", "/operador/produtos/1/preco", {"preco": 5.0}),
    ("post", "/operador/manutencao", {"ativar": True}),
    ("post", "/operador/limpeza", None),
    ("get", "/operador/relatorio?inicio=2026-01-01&fim=2026-01-02", None),
]


@pytest.mark.integration
@pytest.mark.parametrize(("metodo", "rota", "corpo"), ROTAS_DO_OPERADOR)
def test_todas_as_rotas_do_operador_exigem_token(cliente, metodo, rota, corpo) -> None:
    resposta = cliente.request(metodo, rota, json=corpo)

    assert resposta.status_code == 401
    assert resposta.json()["erro"] == "NAO_AUTORIZADO"


@pytest.mark.integration
@pytest.mark.parametrize(
    "cabecalho",
    [{"Authorization": "Bearer token-inventado"}, {"Authorization": "Basic abc"}],
)
def test_token_invalido_ou_esquema_errado_recebe_401(cliente, cabecalho) -> None:
    resposta = cliente.get("/operador/estoque", headers=cabecalho)

    assert resposta.status_code == 401


@pytest.mark.integration
@pytest.mark.parametrize(
    ("rota", "corpo"),
    [
        ("/credito", {"valor": 0}),
        ("/credito", {"valor": -1}),
        ("/credito", {"valor": "abc"}),
        ("/credito", {}),
        ("/pedidos", {"produto_id": 4, "acucar": -1}),
        ("/pedidos", {"produto_id": "x", "acucar": 0}),
    ],
)
def test_corpo_invalido_recebe_400_no_formato_padrao(cliente, rota, corpo) -> None:
    resposta = cliente.post(rota, json=corpo)

    assert resposta.status_code == 400
    assert resposta.json()["erro"] == "DADOS_INVALIDOS"


@pytest.mark.integration
def test_validacoes_do_operador(cliente, token) -> None:
    cabecalho = {"Authorization": f"Bearer {token}"}

    quantidade = cliente.post(
        "/operador/estoque/reabastecer", json={"item": "agua", "quantidade": 0}, headers=cabecalho
    )
    item = cliente.post(
        "/operador/estoque/reabastecer", json={"item": "gelo", "quantidade": 1}, headers=cabecalho
    )
    preco = cliente.put("/operador/produtos/1/preco", json={"preco": -1}, headers=cabecalho)
    periodo = cliente.get(
        "/operador/relatorio?inicio=2026-03-10&fim=2026-03-09", headers=cabecalho
    )
    data = cliente.get("/operador/relatorio?inicio=hoje&fim=amanha", headers=cabecalho)

    assert [r.status_code for r in (quantidade, item, preco, periodo, data)] == [400] * 5
    assert periodo.json()["erro"] == "PERIODO_INVALIDO"
    assert data.json()["erro"] == "DADOS_INVALIDOS"


@pytest.mark.integration
@pytest.mark.parametrize("preco", [0.001, 100000000])
def test_preco_fora_da_precisao_ou_capacidade_recebe_400(cliente, token, preco) -> None:
    resposta = cliente.put(
        "/operador/produtos/1/preco",
        json={"preco": preco},
        headers={"Authorization": f"Bearer {token}"},
    )

    assert resposta.status_code == 400
    assert resposta.json()["erro"] == "DADOS_INVALIDOS"


@pytest.mark.integration
def test_pedido_inexistente_recebe_404(cliente) -> None:
    assert cliente.get("/pedidos/99").status_code == 404
    assert cliente.post("/pedidos/99/cancelar").status_code == 404


@pytest.mark.integration
@pytest.mark.parametrize(
    ("pedido_id", "status"),
    [
        (-2147483649, 400),
        (-2147483648, 404),
        (2147483647, 404),
        (2147483648, 400),
    ],
)
def test_id_de_pedido_respeita_o_limite_int32(cliente, pedido_id, status) -> None:
    resposta = cliente.get(f"/pedidos/{pedido_id}")

    assert resposta.status_code == status
    if status == 400:
        assert resposta.json()["erro"] == "DADOS_INVALIDOS"


@pytest.mark.integration
@pytest.mark.parametrize(
    ("metodo", "rota", "corpo"),
    [
        ("get", "/pedidos/2147483648", None),
        ("post", "/pedidos/2147483648/cancelar", None),
        ("put", "/operador/produtos/2147483648/preco", {"preco": 5.0}),
        ("post", "/pedidos", {"produto_id": 2147483648, "acucar": 0}),
    ],
)
def test_ids_acima_do_limite_recebem_400(
    cliente, token, metodo, rota, corpo
) -> None:
    cabecalhos = (
        {"Authorization": f"Bearer {token}"}
        if rota.startswith("/operador/")
        else None
    )
    resposta = cliente.request(metodo, rota, json=corpo, headers=cabecalhos)

    assert resposta.status_code == 400
    assert resposta.json()["erro"] == "DADOS_INVALIDOS"
    assert "mensagem" in resposta.json()


@pytest.mark.integration
def test_preco_de_bebida_inexistente_recebe_404(cliente, token) -> None:
    cabecalho = {"Authorization": f"Bearer {token}"}

    resposta = cliente.put("/operador/produtos/99/preco", json={"preco": 5.0}, headers=cabecalho)

    assert resposta.status_code == 404


@pytest.mark.integration
def test_operador_altera_preco_com_maquina_pronta(cliente, token) -> None:
    resposta = cliente.put(
        "/operador/produtos/1/preco",
        json={"preco": 5.25},
        headers={"Authorization": f"Bearer {token}"},
    )

    assert resposta.status_code == 200
    assert resposta.json()["preco"] == 5.25


@pytest.mark.integration
def test_troco_sem_credito_devolve_zero(cliente) -> None:
    resposta = cliente.post("/troco")

    assert resposta.status_code == 200
    assert resposta.json() == {"valor_devolvido": 0.0, "credito": 0.0}


@pytest.mark.integration
def test_credito_acima_de_cinquenta_reais_e_recusado(cliente) -> None:
    for _ in range(2):
        cliente.post("/credito", json={"valor": 20.00})
    cliente.post("/credito", json={"valor": 10.00})

    resposta = cliente.post("/credito", json={"valor": 0.50})

    assert resposta.status_code == 409
    assert resposta.json()["erro"] == "LIMITE_CREDITO_EXCEDIDO"


@pytest.mark.integration
def test_previsao_de_termino_no_formato_do_enunciado(cliente) -> None:
    import re

    cliente.post("/credito", json={"valor": 10.00})

    resposta = cliente.post("/pedidos", json={"produto_id": 4, "acucar": 0})

    assert re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}", resposta.json()["previsao_termino"])
