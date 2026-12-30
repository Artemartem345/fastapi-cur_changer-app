from alembic import op

revision = "67fd3a8c1b02"
down_revision = "0c559dc73a48"


def upgrade():
    op.execute("""
        CREATE TABLE rate_alerts (
            id SERIAL PRIMARY KEY,
            user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            src VARCHAR(3) NOT NULL,
            dst VARCHAR(3) NOT NULL,
            side VARCHAR(3) NOT NULL CHECK (side IN ('gte','lte')),
            level NUMERIC(20,10) NOT NULL CHECK (level > 0),
            hit TEXT,
            CHECK (src <> dst)
        )
    """)

    op.execute("""
        CREATE UNIQUE INDEX uq_pending_rate ON rate_alerts
        (user_id,src,dst,side,level) WHERE hit IS NULL
    """)


def downgrade():
    op.drop_table("rate_alerts")
