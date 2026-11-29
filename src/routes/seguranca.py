from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from src.services.auth_service import AuthService

esquema_bearer = HTTPBearer(auto_error=False)


def exigir_operador(
    credenciais: HTTPAuthorizationCredentials | None = Depends(esquema_bearer),
) -> None:
    AuthService().validar(credenciais.credentials if credenciais else None)