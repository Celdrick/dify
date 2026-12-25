"""align workflow_pause_reasons.form_id type with human_input_forms.id

Revision ID: e7c2a91b4d03
Revises: 2c85aed4013a
Create Date: 2026-12-25 16:10:00.000000

``workflow_pause_reasons.form_id`` was created as ``String(36)`` (``varchar``)
while every column it joins to (``human_input_forms.id`` and friends) uses the
``StringUUID`` type decorator, which is native ``uuid`` on PostgreSQL.
PostgreSQL does not provide an implicit ``varchar = uuid`` operator, so the
legacy human-input timeout task (``human_input_form_timeout.check_and_resume``)
failed every minute with ``UndefinedFunction: operator does not exist:
character varying = uuid``. ``pause_id`` in the same table is already native
``uuid``; align ``form_id`` with it.

The column is only populated for HITL pause reasons. Non-human reasons
(``scheduled_pause`` / external wait) never set it, and the ORM used to
default those rows to an empty string. Empty strings are normalized to
``NULL`` and the column becomes nullable, matching how the value is read
(``if reason.type_ in HITL_TYPES and reason.form_id``).
"""

import sqlalchemy as sa
from alembic import op

revision = "e7c2a91b4d03"
# Re-parented onto the upstream 1.21.1 migration head (2c85aed4013a) after the
# f5b99ec946..4504f8092e merge; it originally descended from 0e655babba65,
# which upstream merged into f4073687493a on the way to that head. This keeps a
# single Alembic head while preserving the revision id stamped on the live DB.
down_revision = "2c85aed4013a"
branch_labels = None
depends_on = None

TABLE_NAME = "workflow_pause_reasons"


def upgrade():
    # The historical ORM assigned a Python-side "" default, but a previous
    # revision/downgrade may also leave a server default of ''. Drop it before
    # converting, otherwise PostgreSQL cannot cast the default to uuid.
    op.alter_column(TABLE_NAME, "form_id", server_default=None)
    op.execute(sa.text(f"UPDATE {TABLE_NAME} SET form_id = NULL WHERE form_id = ''"))
    op.alter_column(
        TABLE_NAME,
        "form_id",
        existing_type=sa.String(length=36),
        type_=sa.UUID(),
        existing_nullable=False,
        nullable=True,
        postgresql_using="form_id::uuid",
    )


def downgrade():
    op.alter_column(
        TABLE_NAME,
        "form_id",
        existing_type=sa.UUID(),
        type_=sa.String(length=36),
        existing_nullable=True,
        nullable=False,
        server_default="",
        postgresql_using="COALESCE(form_id::varchar, '')",
    )
    op.execute(sa.text(f"UPDATE {TABLE_NAME} SET form_id = '' WHERE form_id IS NULL"))
