"""Release 3: central configuration and redemption lifecycle."""
from alembic import op
import sqlalchemy as sa

revision = "20261207_0008"
down_revision = "20261116_0007"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "configuracoes_sistema",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("credito_semestral", sa.Numeric(14, 2), nullable=False),
        sa.Column("validade_cupom_dias", sa.Integer(), nullable=False),
        sa.Column("limite_beneficio_percentual", sa.Numeric(5, 2), nullable=False),
        sa.Column("versao", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("atualizado_em", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("id = 1", name="ck_configuracao_unica"),
        sa.CheckConstraint("credito_semestral > 0", name="ck_config_credito_positivo"),
        sa.CheckConstraint("validade_cupom_dias > 0", name="ck_config_validade_positiva"),
        sa.CheckConstraint("limite_beneficio_percentual >= 0 AND limite_beneficio_percentual <= 100", name="ck_config_limite_valido"),
    )
    op.execute("INSERT INTO configuracoes_sistema (id, credito_semestral, validade_cupom_dias, limite_beneficio_percentual, versao) VALUES (1, 1000.00, 30, 100.00, 1)")
    op.add_column("resgates_vantagens", sa.Column("estado", sa.String(30), nullable=False, server_default="AGUARDANDO_UTILIZACAO"))
    op.add_column("resgates_vantagens", sa.Column("expira_em", sa.DateTime(timezone=True), nullable=True))
    op.add_column("resgates_vantagens", sa.Column("confirmado_em", sa.DateTime(timezone=True), nullable=True))
    op.add_column("resgates_vantagens", sa.Column("cancelado_em", sa.DateTime(timezone=True), nullable=True))
    op.add_column("resgates_vantagens", sa.Column("estorno_em", sa.DateTime(timezone=True), nullable=True))
    op.create_index("ix_resgates_vantagens_estado", "resgates_vantagens", ["estado"])
    op.create_check_constraint("ck_resgate_estado", "resgates_vantagens", "estado IN ('SOLICITADO', 'AGUARDANDO_UTILIZACAO', 'CONFIRMADO', 'CANCELADO', 'EXPIRADO')")


def downgrade():
    op.drop_constraint("ck_resgate_estado", "resgates_vantagens", type_="check")
    op.drop_index("ix_resgates_vantagens_estado", table_name="resgates_vantagens")
    for column in ("estorno_em", "cancelado_em", "confirmado_em", "expira_em", "estado"):
        op.drop_column("resgates_vantagens", column)
    op.drop_table("configuracoes_sistema")
