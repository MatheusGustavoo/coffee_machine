import pytest

from src.dto.operador_dto import LoginRequest
from src.excessoes.excessoes import NaoAutorizadoError
from src.services.auth_service import AuthService


@pytest.fixture
def credenciais(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OPERADOR_USUARIO", "operador")
    monkeypatch.setenv("OPERADOR_SENHA", "segredo")


@pytest.mark.usefixtures("credenciais")
def test_login_valido_devolve_token_aceito() -> None:
    service = AuthService()

    resposta = service.login(LoginRequest(usuario="operador", senha="segredo"))

    service.validar(resposta.token)


@pytest.mark.usefixtures("credenciais")
@pytest.mark.parametrize(
    ("usuario", "senha"), [("operador", "errada"), ("outro", "segredo")]
)
def test_login_invalido(usuario: str, senha: str) -> None:
    with pytest.raises(NaoAutorizadoError):
        AuthService().login(LoginRequest(usuario=usuario, senha=senha))


def test_login_sem_credenciais_configuradas(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("OPERADOR_USUARIO", raising=False)
    monkeypatch.delenv("OPERADOR_SENHA", raising=False)

    with pytest.raises(NaoAutorizadoError):
        AuthService().login(LoginRequest(usuario="operador", senha="segredo"))


def test_login_aceita_senha_com_acento(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OPERADOR_USUARIO", "operador")
    monkeypatch.setenv("OPERADOR_SENHA", "coração")

    resposta = AuthService().login(
        LoginRequest(usuario="operador", senha="coração")
    )

    AuthService().validar(resposta.token)


def test_login_rejeita_senha_com_acento_incorreta(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("OPERADOR_USUARIO", "operador")
    monkeypatch.setenv("OPERADOR_SENHA", "coração")

    with pytest.raises(NaoAutorizadoError):
        AuthService().login(LoginRequest(usuario="operador", senha="coracao"))


@pytest.mark.parametrize("token", [None, "", "token-inventado"])
def test_token_invalido(token: str | None) -> None:
    with pytest.raises(NaoAutorizadoError):
        AuthService().validar(token)
