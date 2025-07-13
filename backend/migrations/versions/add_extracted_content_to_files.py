"""Add extracted_content field to File model

Revision ID: add_extracted_content_to_files
Revises: bdf04422c056
Create Date: 2025-01-21 12:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'add_extracted_content_to_files'
down_revision: Union[str, None] = 'bdf04422c056'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # Add extracted_content column to files table
    op.add_column('files', sa.Column('extracted_content', sa.String(), nullable=True))


def downgrade() -> None:
    """Downgrade schema."""
    # Remove extracted_content column from files table
    op.drop_column('files', 'extracted_content') 