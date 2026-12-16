from sqlalchemy import (
    BigInteger,
    Column,
    ForeignKey,
    Integer,
    JSON
)

from app.database.connection import Base


class RegistrationActivity(Base):
    __tablename__ = "registration_activity"

    user_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        primary_key=True
    )

    attempts = Column(
        JSON,
        nullable=False,
        default=list
    )

    cooldown_until = Column(
        BigInteger,
        nullable=False,
        default=0
    )