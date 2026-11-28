import hmac
from ipaddress import ip_address
from typing import Annotated

from fastapi import Depends, Header, HTTPException, Request
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.database.session import get_db
from app.models import Usuario

Db = Annotated[Session, Depends(get_db)]


def request_ip(request: Request) -> str:
    # A borda Cloudflare do Render sobrescreve CF-Connecting-IP; X-Forwarded-For pode
    # conter valores controlados pelo chamador e não é confiável aqui.
    if get_settings().app_env.lower() == "production":
        forwarded = request.headers.get("cf-connecting-ip", "")
        try:
            return str(ip_address(forwarded.strip()))
        except ValueError:
            pass
    return request.client.host if request.client else "unknown"


def ensure_self(actor: Usuario, entity_id: int, role: str) -> None:
    if actor.tipo != role or actor.id != entity_id:
        raise HTTPException(403, "Acesso negado")


def require_cron_token(x_admin_token: str | None = Header(None)) -> None:
    expected = get_settings().admin_cron_token
    if not expected or not x_admin_token or not hmac.compare_digest(expected, x_admin_token):
        raise HTTPException(404, "Operação indisponível")
