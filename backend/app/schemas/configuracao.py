from datetime import datetime
from decimal import Decimal
from pydantic import BaseModel, Field


class ConfiguracaoResponse(BaseModel):
    credito_semestral: Decimal
    validade_cupom_dias: int
    limite_beneficio_percentual: Decimal
    versao: int
    atualizado_em: datetime


class ConfiguracaoUpdate(BaseModel):
    credito_semestral: Decimal = Field(gt=0, le=1000000)
    validade_cupom_dias: int = Field(gt=0, le=3650)
    limite_beneficio_percentual: Decimal = Field(ge=0, le=100)
