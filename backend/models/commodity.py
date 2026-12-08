from db.connection import Base
from sqlalchemy import Boolean, Column, Integer, String, ForeignKey, text
from sqlalchemy.orm import relationship
from typing import Optional
from typing_extensions import TypedDict
from pydantic import BaseModel


class CommodityDict(TypedDict):
    id: int
    commodity_category: int
    name: str


class SimplifiedCommodityDict(TypedDict):
    id: int
    name: str


class SimplifiedCommodityConfigDict(TypedDict):
    id: int
    name: str
    is_active: bool


class Commodity(Base):
    __tablename__ = "commodity"

    id = Column(Integer, primary_key=True)
    commodity_category = Column(Integer, ForeignKey("commodity_category.id"))
    name = Column(String, nullable=False, unique=True)
    is_active = Column(
        Boolean,
        nullable=False,
        default=True,
        server_default=text("true"),
    )

    commodity_category_detail = relationship(
        "CommodityCategory",
        cascade="all, delete",
        passive_deletes=True,
        back_populates="commodities",
    )

    def __init__(
        self,
        name: str,
        commodity_category: Optional[int] = None,
        id: Optional[int] = None,
        is_active: bool = True,
    ):
        self.id = id
        self.commodity_category = commodity_category
        self.name = name
        self.is_active = is_active

    def __repr__(self) -> int:
        return f"<Commodity {self.id}>"

    @property
    def serialize(self) -> CommodityDict:
        return {
            "id": self.id,
            "commodity_category": self.commodity_category,
            "name": self.name,
        }

    @property
    def simplify(self) -> SimplifiedCommodityDict:
        return {
            "id": self.id,
            "name": self.name,
        }

    @property
    def simplify_with_active(self) -> SimplifiedCommodityConfigDict:
        return {
            "id": self.id,
            "name": self.name,
            "is_active": self.is_active,
        }

    @property
    def to_question_list(self):
        return {
            "commodity_id": self.id,
            "commodity_name": self.name,
            "commodity_category_id": self.commodity_category,
        }


class CommodityBase(BaseModel):
    id: int
    commodity_category: int
    name: str
    is_active: bool = True
