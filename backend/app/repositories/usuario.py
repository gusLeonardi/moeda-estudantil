from __future__ import annotations

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.models import Aluno, EmpresaParceira, InstituicaoEnsino, Usuario


class UsuarioRepository:
    def __init__(self, db: Session):
        self.db = db

    def email_exists(self, email: str, except_id: int | None = None) -> bool:
        stmt = select(Usuario.id).where(Usuario.email == email.lower())
        if except_id is not None:
            stmt = stmt.where(Usuario.id != except_id)
        return self.db.scalar(stmt) is not None

    def cpf_aluno_exists(self, cpf: str, except_id: int | None = None) -> bool:
        stmt = select(Aluno.usuario_id).where(Aluno.cpf == cpf)
        if except_id is not None:
            stmt = stmt.where(Aluno.usuario_id != except_id)
        return self.db.scalar(stmt) is not None

    def cnpj_empresa_exists(self, cnpj: str, except_id: int | None = None) -> bool:
        stmt = select(EmpresaParceira.usuario_id).where(EmpresaParceira.cnpj == cnpj)
        if except_id is not None:
            stmt = stmt.where(EmpresaParceira.usuario_id != except_id)
        return self.db.scalar(stmt) is not None

    def _apply_aluno_busca(self, stmt, busca: str | None):
        if busca and busca.strip():
            term = f"%{busca.strip()}%"
            digits = "".join(filter(str.isdigit, busca))
            filters = [
                Usuario.nome.ilike(term),
                Usuario.email.ilike(term),
                Aluno.curso.ilike(term),
                InstituicaoEnsino.nome.ilike(term),
                InstituicaoEnsino.sigla.ilike(term),
            ]
            if digits:
                filters.append(Aluno.cpf.like(f"%{digits}%"))
            stmt = stmt.join(Aluno.instituicao).where(or_(*filters))
        return stmt

    def _apply_empresa_busca(self, stmt, busca: str | None):
        if busca and busca.strip():
            term = f"%{busca.strip()}%"
            digits = "".join(filter(str.isdigit, busca))
            filters = [Usuario.nome.ilike(term), Usuario.email.ilike(term)]
            if digits:
                filters.append(EmpresaParceira.cnpj.like(f"%{digits}%"))
            stmt = stmt.where(or_(*filters))
        return stmt

    def list_alunos(self, busca: str | None = None) -> list[Usuario]:
        stmt = (
            select(Usuario)
            .join(Usuario.aluno)
            .options(
                selectinload(Usuario.endereco),
                selectinload(Usuario.aluno).selectinload(Aluno.instituicao),
            )
            .order_by(Usuario.nome)
        )
        stmt = self._apply_aluno_busca(stmt, busca)
        return list(self.db.scalars(stmt).all())

    def get_aluno(self, user_id: int) -> Usuario | None:
        stmt = select(Usuario).join(Usuario.aluno).where(Usuario.id == user_id).options(selectinload(Usuario.endereco), selectinload(Usuario.aluno).selectinload(Aluno.instituicao))
        return self.db.scalar(stmt)

    def get_aluno_filtrado(self, user_id: int, busca: str | None = None) -> Usuario | None:
        stmt = (
            select(Usuario)
            .join(Usuario.aluno)
            .where(Usuario.id == user_id)
            .options(
                selectinload(Usuario.endereco),
                selectinload(Usuario.aluno).selectinload(Aluno.instituicao),
            )
        )
        stmt = self._apply_aluno_busca(stmt, busca)
        return self.db.scalar(stmt)

    def list_empresas(self, busca: str | None = None) -> list[Usuario]:
        stmt = select(Usuario).join(Usuario.empresa).options(selectinload(Usuario.endereco), selectinload(Usuario.empresa)).order_by(Usuario.nome)
        stmt = self._apply_empresa_busca(stmt, busca)
        return list(self.db.scalars(stmt).all())

    def get_empresa(self, user_id: int) -> Usuario | None:
        stmt = select(Usuario).join(Usuario.empresa).where(Usuario.id == user_id).options(selectinload(Usuario.endereco), selectinload(Usuario.empresa))
        return self.db.scalar(stmt)

    def get_empresa_filtrada(self, user_id: int, busca: str | None = None) -> Usuario | None:
        stmt = (
            select(Usuario)
            .join(Usuario.empresa)
            .where(Usuario.id == user_id)
            .options(selectinload(Usuario.endereco), selectinload(Usuario.empresa))
        )
        stmt = self._apply_empresa_busca(stmt, busca)
        return self.db.scalar(stmt)

    def instituicao(self, entity_id: int) -> InstituicaoEnsino | None:
        return self.db.get(InstituicaoEnsino, entity_id)

    def list_instituicoes(self) -> list[InstituicaoEnsino]:
        return list(self.db.scalars(select(InstituicaoEnsino).order_by(InstituicaoEnsino.nome)).all())

    def add(self, entity: object) -> None:
        self.db.add(entity)

    def delete(self, entity: object) -> None:
        self.db.delete(entity)

    def count_by_type(self, user_type: str) -> int:
        return self.db.scalar(select(func.count(Usuario.id)).where(Usuario.tipo == user_type)) or 0
