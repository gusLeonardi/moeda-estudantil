from fastapi import APIRouter, Request, Response

from app.routers.deps import Db, request_ip
from app.schemas.auth import (
    ActivationRequest,
    AdminLoginRequest,
    DefinirSenhaRequest,
    LoginRequest,
    TokenResponse,
)
from app.services.auth import (
    activate_account,
    authenticate,
    authenticate_admin,
    issue_admin_token,
    issue_token,
    request_activation,
)
from app.services.rate_limit import enforce_auth_limits

router = APIRouter()


@router.post("/auth/login", response_model=TokenResponse)
def login(data: LoginRequest, db: Db, request: Request):
    ip = request_ip(request)
    enforce_auth_limits(db, "login", [("ip", ip, 20), ("email", str(data.email), 5)], 15 * 60)
    user = authenticate(str(data.email), data.senha, db)
    return TokenResponse(access_token=issue_token(user), id=user.id, nome=user.nome, tipo=user.tipo)


@router.post("/admin/auth/login", response_model=TokenResponse)
def admin_login(data: AdminLoginRequest, db: Db, request: Request):
    ip = request_ip(request)
    enforce_auth_limits(db, "admin-login", [("ip", ip, 10), ("email", data.username, 5)], 15 * 60)
    admin_username = authenticate_admin(data.username, data.senha)
    return TokenResponse(
        access_token=issue_admin_token(admin_username),
        id=0,
        nome=admin_username,
        tipo="ADMIN",
    )


@router.post("/auth/activation/request", status_code=202)
def solicitar_ativacao(data: ActivationRequest, db: Db, request: Request):
    ip = request_ip(request)
    enforce_auth_limits(db, "activation", [("ip", ip, 10), ("email", str(data.email), 3)], 60 * 60)
    request_activation(str(data.email), db)
    message = (
        "Se a conta estiver elegível, as instruções serão enviadas. "
        "Se o e-mail não chegar, entre em contato com a administração."
    )
    return {"detail": message}


@router.post("/auth/activation/complete", status_code=204)
def concluir_ativacao(data: DefinirSenhaRequest, db: Db):
    activate_account(str(data.email), data.token, data.senha, db)
    return Response(status_code=204)
