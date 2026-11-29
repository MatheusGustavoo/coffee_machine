import pytest
from pydantic import ValidationError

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
