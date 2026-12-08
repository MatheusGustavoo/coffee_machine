import pytest
from pydantic import ValidationError

from src.dto.operador_dto import AlterarPrecoRequest
from src.dto.pedido_dto import PedidoRequest


def test_criar_dto_de_pedido_valido() -> None:
    pedido = PedidoRequest(produto_id=4, acucar=2)

    assert pedido.produto_id == 4
    assert pedido.acucar == 2


@pytest.mark.parametrize("acucar", [0, 3])
def test_dto_aceita_limites_de_acucar(acucar: int) -> None:
    assert PedidoRequest(produto_id=1, acucar=acucar).acucar == acucar


def test_dto_rejeita_pedido_sem_campos_obrigatorios() -> None:
    with pytest.raises(ValidationError):
        PedidoRequest.model_validate({"produto_id": 4})


@pytest.mark.parametrize("acucar", [-1, 4])
def test_dto_rejeita_acucar_fora_do_intervalo(acucar: int) -> None:
    with pytest.raises(ValidationError):
        PedidoRequest(produto_id=1, acucar=acucar)


def test_dinheiro_sai_como_numero_no_json() -> None:
    from decimal import Decimal

    from src.dto.credito_dto import CreditoResponse
    from src.dto.produto_dto import ProdutoResponse

    produto = ProdutoResponse(
        id=4, nome="Cappuccino", preco=Decimal("6.50"), tempo_preparo_s=12, disponivel=True
    )

    assert produto.model_dump(mode="json")["preco"] == 6.5
    assert CreditoResponse(credito=Decimal("3.50")).model_dump(mode="json") == {"credito": 3.5}


def test_dinheiro_aceita_numero_no_json_de_entrada() -> None:
    from decimal import Decimal

    from src.dto.credito_dto import CreditoRequest

    assert CreditoRequest.model_validate_json('{"valor": 0.5}').valor == Decimal("0.5")
    assert CreditoRequest.model_validate_json('{"valor": 10.00}').valor == Decimal("10")


@pytest.mark.parametrize("preco", ["0.01", "99999999.99"])
def test_dto_aceita_preco_dentro_dos_limites(preco: str) -> None:
    from decimal import Decimal

    assert AlterarPrecoRequest(preco=Decimal(preco)).preco == Decimal(preco)


@pytest.mark.parametrize("preco", ["0.001", "100000000"])
def test_dto_rejeita_preco_fora_dos_limites(preco: str) -> None:
    from decimal import Decimal

    with pytest.raises(ValidationError):
        AlterarPrecoRequest(preco=Decimal(preco))
