from __future__ import annotations

from decimal import Decimal
from typing import Any, Callable, Protocol

from app.services import email_service


class NotificadorTransacoes(Protocol):
    def notificar_transferencia(
        self,
        *,
        email_aluno: str,
        nome_aluno: str,
        nome_professor: str,
        quantidade: Decimal,
        justificativa: str,
    ) -> None: ...

    def notificar_resgate(
        self,
        *,
        email_aluno: str,
        nome_aluno: str,
        email_empresa: str,
        nome_empresa: str,
        nome_vantagem: str,
        codigo_cupom: str,
        custo: Decimal,
    ) -> None: ...


class NotificadorEmailSMTP:
    def __init__(self, despachante: Callable[..., Any] | None = None) -> None:
        self._despachante = despachante

    def _despachar(self, fn: Callable[..., Any], **kwargs: Any) -> None:
        if self._despachante is None:
            fn(**kwargs)
        else:
            self._despachante(fn, **kwargs)

    def notificar_transferencia(
        self,
        *,
        email_aluno: str,
        nome_aluno: str,
        nome_professor: str,
        quantidade: Decimal,
        justificativa: str,
    ) -> None:
        self._despachar(
            email_service.notificar_transferencia,
            email_aluno=email_aluno,
            nome_aluno=nome_aluno,
            nome_professor=nome_professor,
            quantidade=quantidade,
            justificativa=justificativa,
        )

    def notificar_resgate(
        self,
        *,
        email_aluno: str,
        nome_aluno: str,
        email_empresa: str,
        nome_empresa: str,
        nome_vantagem: str,
        codigo_cupom: str,
        custo: Decimal,
    ) -> None:
        self._despachar(
            email_service.notificar_resgate,
            email_aluno=email_aluno,
            nome_aluno=nome_aluno,
            email_empresa=email_empresa,
            nome_empresa=nome_empresa,
            nome_vantagem=nome_vantagem,
            codigo_cupom=codigo_cupom,
            custo=custo,
        )
