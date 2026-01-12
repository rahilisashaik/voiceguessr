"""Initial migration: create voices table

Revision ID: 001_initial
Revises: 
Create Date: 2024-01-01 00:00:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '001_initial'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        'voices',
        sa.Column('voice_key', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('locale', sa.String(10), nullable=False),
        sa.Column('region', sa.String(50), nullable=False),
        sa.Column('client_id', sa.String(255), nullable=False),
        sa.Column('ref_clip_path', sa.Text(), nullable=False),
        sa.Column('quality_score', sa.Float(), nullable=True),
        sa.Column('cartesia_voice_id', sa.String(255), nullable=True, unique=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column('cloned_at', sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index('ix_voices_locale', 'voices', ['locale'])
    op.create_index('ix_voices_region', 'voices', ['region'])
    op.create_index('ix_voices_cartesia_voice_id', 'voices', ['cartesia_voice_id'])


def downgrade() -> None:
    op.drop_index('ix_voices_cartesia_voice_id', table_name='voices')
    op.drop_index('ix_voices_region', table_name='voices')
    op.drop_index('ix_voices_locale', table_name='voices')
    op.drop_table('voices')

