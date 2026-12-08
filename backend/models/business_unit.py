from typing import Optional
from typing_extensions import TypedDict
from sqlalchemy import Boolean, Column, Integer, String, text
from sqlalchemy.orm import relationship

from pydantic import BaseModel
from db.connection import Base


class BusinessUnitDict(TypedDict):
    id: int
    name: str


class BusinessUnitConfigDict(TypedDict):
    id: int
    name: str
    is_active: bool


class BusinessUnit(Base):
    __tablename__ = "business_unit"

    id = Column(Integer, primary_key=True, nullable=False)
    name = Column(String, nullable=False, unique=True)
    is_active = Column(
        Boolean,
        nullable=False,
        default=True,
        server_default=text("true"),
    )

    business_unit_users = relationship(
        "UserBusinessUnit",
        cascade="all, delete",
        passive_deletes=True,
        back_populates="business_unit_detail",
    )

    def __init__(
        self,
        name: str,
        id: Optional[int] = None,
        is_active: bool = True,
    ):
        self.id = id
        self.name = name
        self.is_active = is_active

    def __repr__(self) -> int:
        return f"<BusinessUnit {self.id}>"

    @property
    def serialize(self) -> BusinessUnitDict:
        return {
            "id": self.id,
            "name": self.name,
        }

    @property
    def serialize_with_active(self) -> BusinessUnitConfigDict:
        return {
            "id": self.id,
            "name": self.name,
            "is_active": self.is_active,
        }


class BusinessUnitBase(BaseModel):
    id: int
    name: str
    is_active: bool = True
