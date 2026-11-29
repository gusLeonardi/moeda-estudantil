from __future__ import annotations

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import Aluno, EmpresaParceira, Endereco, Usuario
from app.repositories.usuario import UsuarioRepository
from app.schemas.aluno import AlunoCreate, AlunoResponse, AlunoUpdate
from app.schemas.empresa import EmpresaCreate, EmpresaResponse, EmpresaUpdate
from .errors import ConflictError, NotFoundError
from app.services.auth import hash_password


def _commit_or_conflict(db: Session) -> None:
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise ConflictError("Dados já cadastrados") from exc


def aluno_response(user: Usuario) -> AlunoResponse:
    return AlunoResponse(id=user.id, nome=user.nome, email=user.email, cpf=user.aluno.cpf, rg=user.aluno.rg, curso=user.aluno.curso, saldo=user.aluno.saldo, instituicao=user.aluno.instituicao, endereco=user.endereco)


def empresa_response(user: Usuario) -> EmpresaResponse:
    return EmpresaResponse(id=user.id, nome=user.nome, email=user.email, cnpj=user.empresa.cnpj, telefone=user.empresa.telefone, endereco=user.endereco)


class AlunoService:
    def __init__(self, db: Session):
        self.db, self.repo = db, UsuarioRepository(db)

    def list(self, busca: str | None = None) -> list[AlunoResponse]:
        return [aluno_response(item) for item in self.repo.list_alunos(busca)]

    def list_own(self, entity_id: int, busca: str | None = None) -> list[AlunoResponse]:
        user = self.repo.get_aluno_filtrado(entity_id, busca)
        return [aluno_response(user)] if user else []

    def get(self, entity_id: int) -> AlunoResponse:
        user = self.repo.get_aluno(entity_id)
        if not user: raise NotFoundError("Aluno não encontrado")
        return aluno_response(user)

    def create(self, data: AlunoCreate) -> AlunoResponse:
        if not self.repo.instituicao(data.instituicao_id): raise NotFoundError("Instituição de ensino não encontrada")
        if self.repo.email_exists(str(data.email)): raise ConflictError("E-mail já cadastrado")
        if self.repo.cpf_aluno_exists(data.cpf): raise ConflictError("CPF já cadastrado")
        user = Usuario(nome=data.nome.strip(), email=str(data.email).lower(), tipo="ALUNO", senha_hash=hash_password(data.senha))
        user.endereco = Endereco(**data.endereco.model_dump())
        user.aluno = Aluno(cpf=data.cpf, rg=data.rg.strip(), curso=data.curso.strip(), instituicao_id=data.instituicao_id)
        self.repo.add(user)
        _commit_or_conflict(self.db)
        return self.get(user.id)

    def update(self, entity_id: int, data: AlunoUpdate) -> AlunoResponse:
        user = self.repo.get_aluno(entity_id)
        if not user: raise NotFoundError("Aluno não encontrado")
        if not self.repo.instituicao(data.instituicao_id): raise NotFoundError("Instituição de ensino não encontrada")
        if self.repo.email_exists(str(data.email), entity_id): raise ConflictError("E-mail já cadastrado")
        user.atualizar_dados_basicos(nome=data.nome, email=str(data.email))
        user.aluno.atualizar_dados(rg=data.rg, curso=data.curso, instituicao_id=data.instituicao_id)
        user.endereco.atualizar(**data.endereco.model_dump())
        _commit_or_conflict(self.db)
        return self.get(entity_id)

    def delete(self, entity_id: int) -> None:
        user = self.repo.get_aluno(entity_id)
        if not user: raise NotFoundError("Aluno não encontrado")
        self.repo.delete(user)
        _commit_or_conflict(self.db)


class EmpresaService:
    def __init__(self, db: Session): self.db, self.repo = db, UsuarioRepository(db)
    def list(self, busca: str | None = None): return [empresa_response(x) for x in self.repo.list_empresas(busca)]

    def list_own(self, entity_id: int, busca: str | None = None) -> list[EmpresaResponse]:
        user = self.repo.get_empresa_filtrada(entity_id, busca)
        return [empresa_response(user)] if user else []

    def get(self, entity_id: int):
        user = self.repo.get_empresa(entity_id)
        if not user: raise NotFoundError("Empresa parceira não encontrada")
        return empresa_response(user)
    def create(self, data: EmpresaCreate):
        if self.repo.email_exists(str(data.email)): raise ConflictError("E-mail já cadastrado")
        if self.repo.cnpj_empresa_exists(data.cnpj): raise ConflictError("CNPJ já cadastrado")
        user = Usuario(nome=data.nome.strip(), email=str(data.email).lower(), tipo="EMPRESA", senha_hash=hash_password(data.senha))
        user.endereco = Endereco(**data.endereco.model_dump())
        user.empresa = EmpresaParceira(cnpj=data.cnpj, telefone=data.telefone.strip())
        self.repo.add(user)
        _commit_or_conflict(self.db)
        return self.get(user.id)
    def update(self, entity_id: int, data: EmpresaUpdate):
        user = self.repo.get_empresa(entity_id)
        if not user: raise NotFoundError("Empresa parceira não encontrada")
        if self.repo.email_exists(str(data.email), entity_id): raise ConflictError("E-mail já cadastrado")
        user.atualizar_dados_basicos(nome=data.nome, email=str(data.email))
        user.empresa.atualizar_dados(telefone=data.telefone)
        user.endereco.atualizar(**data.endereco.model_dump())
        _commit_or_conflict(self.db)
        return self.get(entity_id)
    def delete(self, entity_id: int):
        user = self.repo.get_empresa(entity_id)
        if not user: raise NotFoundError("Empresa parceira não encontrada")
        self.repo.delete(user)
        _commit_or_conflict(self.db)


class InstituicaoService:
    def __init__(self, db: Session): self.repo = UsuarioRepository(db)
    def list(self): return self.repo.list_instituicoes()


class DashboardService:
    def __init__(self, db: Session):
        self.repo = UsuarioRepository(db)

    def indicators(self) -> dict[str, int]:
        return {
            "total_alunos": self.repo.count_by_type("ALUNO"),
        }
