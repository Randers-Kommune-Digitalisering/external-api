"""Drop the unused Nexus car application tables.

Revision ID: 72a6e4c39d10
Revises: 3f1c2a7b8d4e
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision = '72a6e4c39d10'
down_revision = '3f1c2a7b8d4e'
branch_labels = None
depends_on = None

SCHEMA = 'xflow_nexus'


def upgrade():
    op.drop_table('stoette_til_bil', schema=SCHEMA)
    op.drop_table('saerlig_indretning_af_bil_koerekort', schema=SCHEMA)


def _base_columns():
    return (
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column(
            'status',
            postgresql.ENUM(
                'RECEIVED', 'PROCESSING', 'SUCCESS', 'FAILED',
                name='hjaelpemiddel_status', create_type=False,
            ),
            nullable=False,
        ),
        sa.Column('cpr', sa.String(11), nullable=False),
        sa.Column('form_date', sa.Date(), nullable=False),
        sa.Column('form_doc_name', sa.String(255), nullable=False),
        sa.Column('form_pdf_base64', sa.Text(), nullable=False),
        sa.Column('receipt_pdf_base64', sa.Text(), nullable=True),
        sa.Column('attachment_doc_name', sa.String(255), nullable=False),
        sa.Column('attachments', postgresql.JSONB(), nullable=True),
        sa.Column('device_name', sa.String(255), nullable=False),
        sa.Column('can_collect_data', sa.Boolean(), nullable=False),
        sa.Column('for_another', sa.Boolean(), nullable=False),
        sa.Column('reason_text', sa.String(255), nullable=False),
        sa.Column('renewal_or_new_text', sa.String(255), nullable=False),
        sa.Column('on_behalf_of_relation', sa.String(255), nullable=True),
        sa.Column('on_behalf_of_name', sa.String(255), nullable=True),
        sa.Column('on_behalf_of_phone', sa.String(255), nullable=True),
        sa.Column('on_behalf_of_text', sa.String(255), nullable=True),
    )


def downgrade():
    op.create_table('saerlig_indretning_af_bil_koerekort', *_base_columns(), schema=SCHEMA)
    op.create_table(
        'stoette_til_bil',
        *_base_columns(),
        sa.Column('type_text', sa.String(255), nullable=False),
        schema=SCHEMA,
    )
