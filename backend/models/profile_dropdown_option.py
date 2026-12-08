from typing import Optional
from typing_extensions import TypedDict
from sqlalchemy import (
    Boolean,
    Column,
    Integer,
    String,
    UniqueConstraint,
    text,
)

from db.connection import Base


class ProfileDropdownOptionDict(TypedDict):
    id: int
    category: str
    csv_id: int
    name: str
    order_index: int
    is_active: bool


class ProfileDropdownOption(Base):
    __tablename__ = "profile_dropdown_option"
    __table_args__ = (
        UniqueConstraint(
            "category",
            "csv_id",
            name="uq_profile_dropdown_category_csv_id",
        ),
        UniqueConstraint(
            "category",
            "name",
            name="uq_profile_dropdown_category_name",
        ),
    )

    id = Column(Integer, primary_key=True, autoincrement=True)
    category = Column(String(50), nullable=False, index=True)
    csv_id = Column(Integer, nullable=False)
    name = Column(String(125), nullable=False)
    order_index = Column(Integer, nullable=False, default=0)
    is_active = Column(
        Boolean,
        nullable=False,
        default=True,
        server_default=text("true"),
    )

    def __init__(
        self,
        category: str,
        csv_id: int,
        name: str,
        order_index: int = 0,
        is_active: bool = True,
        id: Optional[int] = None,
    ):
        self.id = id
        self.category = category
        self.csv_id = csv_id
        self.name = name
        self.order_index = order_index
        self.is_active = is_active

    def __repr__(self) -> str:
        return (
            f"<ProfileDropdownOption {self.id} "
            f"category={self.category} name={self.name}>"
        )

    @property
    def serialize(self) -> ProfileDropdownOptionDict:
        return {
            "id": self.id,
            "category": self.category,
            "csv_id": self.csv_id,
            "name": self.name,
            "order_index": self.order_index,
            "is_active": self.is_active,
        }
