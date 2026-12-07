from datetime import datetime
from decimal import Decimal
from ipaddress import ip_address
from typing import Annotated
from urllib.parse import urlsplit

from pydantic import BaseModel, Field, field_validator


# ==========================================
# VANTAGENS
# ==========================================

class VantagemCreate(BaseModel):
    nome: Annotated[str, Field(min_length=2, max_length=150)]
    descricao: Annotated[str, Field(min_length=3, max_length=1000)]
    custo: int = Field(gt=0)
    imagem_url: Annotated[str, Field(min_length=12, max_length=500)]
    ativa: bool = True

    @field_validator("imagem_url")
    @classmethod
    def validate_image_url(cls, value: str) -> str:
        return _validated_image_url(value)


class VantagemUpdate(BaseModel):
    nome: Annotated[str, Field(min_length=2, max_length=150)]
    descricao: Annotated[str, Field(min_length=3, max_length=1000)]
    custo: int = Field(gt=0)
    imagem_url: Annotated[str | None, Field(max_length=500)] = None
    ativa: bool

    @field_validator("imagem_url")
    @classmethod
    def validate_image_url(cls, value: str | None) -> str | None:
        return _validated_image_url(value) if value else None


def _validated_image_url(value: str) -> str:
    url = value.strip()
    try:
        parsed = urlsplit(url)
        host = parsed.hostname or ""
        _ = parsed.port  # Force validation of malformed ports.
    except ValueError as exc:
        raise ValueError("Informe uma URL HTTPS válida para a imagem") from exc
    try:
        address = ip_address(host)
    except ValueError:
        address = None
    if (
        parsed.scheme.lower() != "https"
        or not host
        or parsed.username is not None
        or parsed.password is not None
        or host.lower() == "localhost"
        or host.lower().endswith(".local")
        or (address is not None and not address.is_global)
    ):
        raise ValueError("Use uma URL HTTPS pública para a imagem")
    return url


class VantagemResponse(BaseModel):
    id: int
    empresa_id: int
    empresa_nome: str
    nome: str
    descricao: str
    custo: Decimal
    imagem_url: str | None
    ativa: bool


# ==========================================
# RESGATES
# ==========================================

class ResgateCreate(BaseModel):
    aluno_id: int | None = Field(default=None, gt=0)
    vantagem_id: int = Field(gt=0)

    idempotency_key: Annotated[
        str,
        Field(
            min_length=8,
            max_length=64,
            pattern=r"^[A-Za-z0-9_-]+$",
        ),
    ]

    @field_validator("idempotency_key")
    @classmethod
    def normalize_key(cls, value: str) -> str:
        return value.strip()


class ResgateResponse(BaseModel):
    id: int
    aluno_id: int
    vantagem_id: int
    vantagem_nome: str
    empresa_id: int
    empresa_nome: str
    custo: Decimal
    codigo_cupom: str
    criado_em: datetime
    utilizado_em: datetime | None = None
    estado: str
    expira_em: datetime | None = None


# ==========================================
# CONFERÊNCIA DE CUPONS
# ==========================================

class CupomConferenciaCreate(BaseModel):
    codigo_cupom: Annotated[
        str,
        Field(min_length=1, max_length=32),
    ]

    @field_validator("codigo_cupom")
    @classmethod
    def normalize_codigo(cls, value: str) -> str:
        value = value.strip().upper()

        if not value:
            raise ValueError("Informe o código do cupom")

        return value


class CupomConferenciaResponse(BaseModel):
    id: int
    codigo_cupom: str
    empresa_id: int
    aluno_id: int
    vantagem_id: int
    vantagem_nome: str
    custo: Decimal
    criado_em: datetime
    utilizado_em: datetime | None
    utilizado: bool
    estado: str
    expira_em: datetime | None = None


# ==========================================
# VALIDAÇÃO DE CUPONS
# ==========================================

class CupomValidacaoResponse(CupomConferenciaResponse):
    mensagem: str
