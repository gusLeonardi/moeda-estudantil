from decimal import Decimal
from datetime import datetime, timezone
from sqlalchemy.orm import Session
from app.models import ConfiguracaoSistema
from app.repositories.configuracoes import ConfiguracaoRepository
from app.schemas.configuracao import ConfiguracaoResponse, ConfiguracaoUpdate
from .errors import NotFoundError


class ConfiguracaoManager:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def get(self, db: Session):
        item = ConfiguracaoRepository(db).get()
        if item is None:
            item = ConfiguracaoSistema(id=1, credito_semestral=1000, validade_cupom_dias=30, limite_beneficio_percentual=100, versao=1, atualizado_em=datetime.now(timezone.utc))
            db.add(item)
            db.flush()
        return item

    def snapshot(self, db: Session) -> ConfiguracaoResponse:
        return ConfiguracaoResponse.model_validate(self.get(db), from_attributes=True)

    def update(self, db: Session, data: ConfiguracaoUpdate) -> ConfiguracaoResponse:
        item = ConfiguracaoRepository(db).update({
            "credito_semestral": Decimal(data.credito_semestral),
            "validade_cupom_dias": data.validade_cupom_dias,
            "limite_beneficio_percentual": Decimal(data.limite_beneficio_percentual),
        })
        db.commit()
        db.refresh(item)
        return ConfiguracaoResponse.model_validate(item, from_attributes=True)


class ConfiguracaoService:
    def __init__(self, db: Session):
        self.db = db
        self.manager = ConfiguracaoManager()

    def get(self):
        return self.manager.snapshot(self.db)

    def update(self, data: ConfiguracaoUpdate):
        return self.manager.update(self.db, data)
