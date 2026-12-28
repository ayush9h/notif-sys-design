import json
import os
import socket
from datetime import datetime
from uuid import NAMESPACE_OID, uuid5

from sqlalchemy import create_engine, func, select, text
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import OperationalError
from sqlalchemy.exc import TimeoutError as PoolTimeoutError
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker
from sqlalchemy.types import DateTime

DATABASE_URL = os.getenv(
    "DATABASE_URL", "postgresql+psycopg://notif:notif1234@postgres:5432/notif"
)

engine = create_engine(
    DATABASE_URL,
    pool_size=10,
    max_overflow=0,
    pool_timeout=5,
    pool_pre_ping=True,
    connect_args={
        "connect_timeout": 5,
        "application_name": os.getenv("INSTANCE_ID", socket.gethostname()),
    },
)
SessionLocal = sessionmaker(engine)

DATABASE_UNAVAILABLE = (OperationalError, PoolTimeoutError)


class Base(DeclarativeBase):
    pass


class Notification(Base):
    __tablename__ = "notifications"

    id: Mapped[int] = mapped_column(primary_key=True)
    notification_id: Mapped[str] = mapped_column(unique=True)
    event_type: Mapped[str]
    user_id: Mapped[str]
    channel: Mapped[str]
    status: Mapped[str] = mapped_column(
        server_default="pending"
    )  # pending, sent, failed
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


def create_notification(
    event_type: str, user_id: str, channel: str, recipient: str
) -> str | None:
    """
    Saves the notification and returns its id, or None if it was already sent
    """
    key = json.dumps([event_type, user_id, recipient])
    notification_id = str(uuid5(NAMESPACE_OID, key))

    with SessionLocal.begin() as db:
        db.execute(
            insert(Notification)
            .values(
                notification_id=notification_id,
                event_type=event_type,
                user_id=user_id,
                channel=channel,
            )
            .on_conflict_do_nothing()
        )
        status = db.scalar(
            select(Notification.status).where(
                Notification.notification_id == notification_id
            )
        )
s
    return None if status == "sent" else notification_id


def pool_stats() -> dict:
    return {
        "size": engine.pool.size(),
        "in_use": engine.pool.checkedout(),
        "idle": engine.pool.checkedin(),
    }


def database_stats() -> dict:
    with engine.connect() as db:
        # application_name is the INSTANCE_ID, so this covers every API and worker
        connections = db.execute(
            text("""
                SELECT application_name AS instance,
                       count(*) AS connections,
                       count(*) FILTER (WHERE state = 'active') AS active,
                       count(*) FILTER (WHERE state LIKE 'idle in transaction%') AS idle_in_transaction,
                       count(*) FILTER (WHERE wait_event_type = 'Lock') AS waiting_for_lock,
                       coalesce(extract(epoch FROM max(clock_timestamp() - xact_start)), 0)::float
                           AS longest_transaction_seconds
                FROM pg_stat_activity
                WHERE datname = current_database() AND pid <> pg_backend_pid()
                GROUP BY application_name
                ORDER BY application_name
            """)
        ).mappings()

        notifications = db.execute(
            select(Notification.status, func.count()).group_by(Notification.status)
        )
        return {
            "connections": [dict(row) for row in connections],
            "notifications": {status: count for status, count in notifications},
        }


if __name__ == "__main__":
    Base.metadata.create_all(engine)
