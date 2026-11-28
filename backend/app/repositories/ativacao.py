from __future__ import annotations

from datetime import datetime, timezone

from fastapi import HTTPException
from sqlalchemy import delete, select
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session

from app.models.entities import AtivacaoConta


class AtivacaoContaRepository:
    def __init__(self, db: Session):
        self.db = db

    def _schema_unavailable(self, exc: DBAPIError) -> HTTPException:
        original = exc.orig
        state = getattr(original, "sqlstate", None) or getattr(original, "pgcode", None)
        detail = str(original).lower()
        if state == "42P01" or "no such table: ativacoes_conta" in detail:
            return HTTPException(
                503,
                "Ativacao indisponivel: aplique as migrations do backend e tente novamente.",
            )
        raise exc

    def replace_token(self, usuario_id: int, token_hash: str, expira_em: datetime) -> None:
        try:
            self.db.execute(
                delete(AtivacaoConta).where(AtivacaoConta.usuario_id == usuario_id),
                execution_options={"synchronize_session": False},
            )
            self.db.add(
                AtivacaoConta(
                    usuario_id=usuario_id,
                    token_hash=token_hash,
                    expira_em=expira_em,
                )
            )
            self.db.commit()
        except DBAPIError as exc:
            self.db.rollback()
            raise self._schema_unavailable(exc) from exc

    def invalidate_token(self, usuario_id: int, token_hash: str) -> None:
        self.db.execute(
            delete(AtivacaoConta).where(
                AtivacaoConta.usuario_id == usuario_id,
                AtivacaoConta.token_hash == token_hash,
            ),
            execution_options={"synchronize_session": False},
        )
        self.db.commit()

    def get_by_usuario(self, usuario_id: int) -> AtivacaoConta | None:
        try:
            return self.db.scalar(
                select(AtivacaoConta).where(AtivacaoConta.usuario_id == usuario_id)
            )
        except DBAPIError as exc:
            self.db.rollback()
            raise self._schema_unavailable(exc) from exc

    def consume_if_valid(self, usuario_id: int, token_hash: str, now: datetime) -> bool:
        try:
            # Evita avaliacao Python no identity map (SQLite retorna expira_em naive) e preserva atomicidade sem commit.
            result = self.db.execute(
                delete(AtivacaoConta).where(
                    AtivacaoConta.usuario_id == usuario_id,
                    AtivacaoConta.token_hash == token_hash,
                    AtivacaoConta.expira_em > now,
                ),
                execution_options={"synchronize_session": False},
            )
            return result.rowcount == 1
        except DBAPIError as exc:
            self.db.rollback()
            raise self._schema_unavailable(exc) from exc

    @staticmethod
    def normalize_expiration(expires_at: datetime | str) -> datetime:
        if isinstance(expires_at, str):
            expires_at = datetime.fromisoformat(expires_at)
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=timezone.utc)
        return expires_at
