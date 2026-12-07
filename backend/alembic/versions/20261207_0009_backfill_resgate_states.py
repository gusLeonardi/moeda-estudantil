"""Backfill lifecycle state for redemptions created before Release 3."""
from alembic import op

revision = "20261207_0009"
down_revision = "20261207_0008"
branch_labels = None
depends_on = None


def upgrade():
    op.execute("UPDATE resgates_vantagens SET estado = 'CONFIRMADO', confirmado_em = COALESCE(confirmado_em, utilizado_em) WHERE utilizado_em IS NOT NULL")
    op.execute("UPDATE resgates_vantagens SET expira_em = criado_em + INTERVAL '30 days' WHERE utilizado_em IS NULL AND expira_em IS NULL")


def downgrade():
    op.execute("UPDATE resgates_vantagens SET estado = 'AGUARDANDO_UTILIZACAO', confirmado_em = NULL WHERE utilizado_em IS NOT NULL")
    op.execute("UPDATE resgates_vantagens SET expira_em = NULL WHERE utilizado_em IS NULL")
