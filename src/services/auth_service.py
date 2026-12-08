import os
import secrets

from dotenv import load_dotenv

from src.dto.operador_dto import LoginRequest, LoginResponse
from src.excessoes.excessoes import NaoAutorizadoError

load_dotenv()


# RN11
class AuthService:
    _tokens: set[str] = set()

    # RN11
    def login(self, request: LoginRequest) -> LoginResponse:
        usuario = os.getenv("OPERADOR_USUARIO")
        senha = os.getenv("OPERADOR_SENHA")
        if not usuario or not senha:
            raise NaoAutorizadoError("Credenciais do operador não configuradas.")
        usuario_ok = secrets.compare_digest(
            request.usuario.encode(), usuario.encode()
        )
        senha_ok = secrets.compare_digest(request.senha.encode(), senha.encode())
        if not (usuario_ok and senha_ok):
            raise NaoAutorizadoError("Usuário ou senha inválidos.")
        token = secrets.token_urlsafe(32)
        self._tokens.add(token)
        return LoginResponse(token=token)

    # RN11
    def validar(self, token: str | None) -> None:
        if token is None or token not in self._tokens:
            raise NaoAutorizadoError("Token ausente ou inválido.")
