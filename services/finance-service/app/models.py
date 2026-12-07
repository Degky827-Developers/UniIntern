# Define SQLAlchemy ORM models here.
# Convention: use UUID primary keys everywhere, and store cross-service IDs
# as plain UUID columns with no database-level foreign keys.
#
# Example:
# import uuid
# from sqlalchemy.orm import Mapped, mapped_column
# from .database import Base
#
# class Example(Base):
#     __tablename__ = "examples"
#     id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
