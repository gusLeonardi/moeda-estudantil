from fastapi import APIRouter, Depends, Query, Response, status

from app.models import Usuario
from app.routers.deps import Db, ensure_self
from app.schemas.aluno import (
    AlunoCreate,
    AlunoResponse,
    AlunoUpdate,
    InstituicaoResumo,
)
from app.schemas.empresa import (
    EmpresaCreate,
    EmpresaResponse,
    EmpresaUpdate,
)
from app.services.auth import require_anonymous_registration, require_role
from app.services.crud import (
    AlunoService,
    DashboardService,
    EmpresaService,
    InstituicaoService,
)

router = APIRouter()


# ALUNOS

@router.get("/alunos", response_model=list[AlunoResponse])
def listar_alunos(
    db: Db,
    actor: Usuario = Depends(require_role("PROFESSOR", "ALUNO")),
    busca: str | None = Query(None, max_length=100),
):
    if actor.tipo == "ALUNO":
        own = AlunoService(db).get(actor.id)
        term = (busca or "").strip().lower()
        searchable = " ".join([own.nome, own.email, own.cpf, own.curso, own.instituicao.nome]).lower()
        digits = "".join(ch for ch in term if ch.isdigit())
        if term and term not in searchable and not (digits and digits in own.cpf):
            return []
        return [own]
    return AlunoService(db).list(busca)


@router.get("/alunos/{entity_id}", response_model=AlunoResponse)
def obter_aluno(entity_id: int, db: Db, actor: Usuario = Depends(require_role("ALUNO"))):
    ensure_self(actor, entity_id, "ALUNO")
    return AlunoService(db).get(entity_id)


@router.post(
    "/alunos",
    response_model=AlunoResponse,
    status_code=status.HTTP_201_CREATED,
)
def criar_aluno(data: AlunoCreate, db: Db, _: None = Depends(require_anonymous_registration)):
    return AlunoService(db).create(data)


@router.put("/alunos/{entity_id}", response_model=AlunoResponse)
def atualizar_aluno(
    entity_id: int,
    data: AlunoUpdate,
    db: Db,
    actor: Usuario = Depends(require_role("ALUNO")),
):
    ensure_self(actor, entity_id, "ALUNO")
    return AlunoService(db).update(entity_id, data)


@router.delete(
    "/alunos/{entity_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def excluir_aluno(entity_id: int, db: Db, actor: Usuario = Depends(require_role("ALUNO"))):
    ensure_self(actor, entity_id, "ALUNO")
    AlunoService(db).delete(entity_id)
    return Response(status_code=204)


# EMPRESAS

@router.get("/empresas", response_model=list[EmpresaResponse])
def listar_empresas(
    db: Db,
    actor: Usuario = Depends(require_role("EMPRESA")),
    busca: str | None = Query(None, max_length=100),
):
    own = EmpresaService(db).get(actor.id)
    term = (busca or "").strip().lower()
    digits = "".join(ch for ch in term if ch.isdigit())
    if term and term not in (own.nome + " " + own.email + " " + own.cnpj).lower() and not (digits and digits in own.cnpj):
        return []
    return [own]


@router.get("/empresas/{entity_id}", response_model=EmpresaResponse)
def obter_empresa(entity_id: int, db: Db, actor: Usuario = Depends(require_role("EMPRESA"))):
    ensure_self(actor, entity_id, "EMPRESA")
    return EmpresaService(db).get(entity_id)


@router.post(
    "/empresas",
    response_model=EmpresaResponse,
    status_code=status.HTTP_201_CREATED,
)
def criar_empresa(data: EmpresaCreate, db: Db, _: None = Depends(require_anonymous_registration)):
    return EmpresaService(db).create(data)


@router.put("/empresas/{entity_id}", response_model=EmpresaResponse)
def atualizar_empresa(
    entity_id: int,
    data: EmpresaUpdate,
    db: Db,
    actor: Usuario = Depends(require_role("EMPRESA")),
):
    ensure_self(actor, entity_id, "EMPRESA")
    return EmpresaService(db).update(entity_id, data)


@router.delete(
    "/empresas/{entity_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def excluir_empresa(entity_id: int, db: Db, actor: Usuario = Depends(require_role("EMPRESA"))):
    ensure_self(actor, entity_id, "EMPRESA")
    EmpresaService(db).delete(entity_id)
    return Response(status_code=204)


# INSTITUIÇÕES

@router.get("/instituicoes", response_model=list[InstituicaoResumo])
def listar_instituicoes(db: Db):
    return InstituicaoService(db).list()


# DASHBOARD

@router.get("/dashboard/indicadores", response_model=dict[str, int])
def obter_indicadores(db: Db, actor: Usuario = Depends(require_role("PROFESSOR"))):
    return DashboardService(db).indicators()
