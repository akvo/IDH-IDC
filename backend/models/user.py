import enum
import json
import re
from db.connection import Base
from sqlalchemy import (
    Column,
    Integer,
    String,
    DateTime,
    ForeignKey,
    SmallInteger,
    Enum,
)
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from typing import Optional, List
from typing_extensions import TypedDict
from pydantic import (
    BaseModel,
    EmailStr,
    Field,
    SecretStr,
    field_validator,
    model_validator,
    ValidationInfo,
)
from models.organisation import OrganisationDict
from fastapi import Form, HTTPException, status
from models.user_tag import UserTag
from models.user_case_access import UserCaseAccess, UserCasePermissionDict
from models.user_business_unit import (
    UserBusinessUnitDetailDict,
    UserBusinessUnitRoleDict,
)
from models.user_profile import UserProfileDict

tags_desc = "JSON stringify of tag ids [1, 2, 3]"
cases_desc = "JSON stringify of [{'case': 1, 'permission': 'edit/view'}]"
bus_desc = "JSON stringify of [{'business_unit': 1, 'role': 'admin/member'}]"


class UserRole(enum.Enum):
    super_admin = "super_admin"
    admin = "admin"
    editor = "editor"
    viewer = "viewer"
    user = "user"


class UserType(enum.Enum):
    internal = "internal"
    external_regular = "external_regular"
    external_advanced = "external_advanced"


class ToolType(str, enum.Enum):
    idc = "idc"
    academy = "academy"


# only for user:get_all route
class FilterUserRole(enum.Enum):
    super_admin = "super_admin"
    admin = "admin"
    internal = "internal"
    external = "external"
    external_regular = "external_regular"
    external_advanced = "external_advanced"


IDH_EMAIL_DOMAINS = ("@idhtrade.org", "@idh.org")


def is_idh_staff(
    email: Optional[str], user_type: Optional["UserType"] = None
) -> bool:
    """Return True if user is IDH internal staff by user_type or email domain."""
    if user_type == UserType.internal:
        return True
    normalized = (email or "").strip().lower()
    return any(normalized.endswith(domain) for domain in IDH_EMAIL_DOMAINS)


def clean_string_list(items: Optional[List[str]]) -> List[str]:
    """Strip whitespace and deduplicate string list while preserving order."""
    if not items:
        return []
    cleaned: List[str] = []
    for item in items:
        if isinstance(item, str):
            val = item.strip()
            if val and val not in cleaned:
                cleaned.append(val)
    return cleaned


def json_load(value: Optional[str] = None):
    if value:
        return json.loads(value)
    return value


def validate_business_units(info: ValidationInfo, value: Optional[str] = None):
    business_units_required = [UserRole.admin]
    role = info.data.get("role", None)
    # business unit required for admin role
    if role and role in business_units_required and not value:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"business_units required for {role.value} role",
        )
    return json_load(value=value)


class UserInfo(TypedDict):
    id: int
    fullname: str
    email: str
    role: UserRole
    all_cases: bool
    active: bool
    business_unit_detail: Optional[List[UserBusinessUnitDetailDict]]
    organisation_detail: OrganisationDict
    tags_count: int
    cases_count: int
    case_access: Optional[List[UserCasePermissionDict]]
    internal_user: bool  # UserRole == user has business unit
    company: Optional[int]
    company_name: Optional[str]
    user_type: UserType
    user_profile: Optional[UserProfileDict]
    tools: List[str]


class UserDetailDict(TypedDict):
    id: int
    fullname: str
    organisation: int
    email: str
    role: UserRole
    all_cases: bool
    active: bool
    company: Optional[int]
    academy_company: Optional[str]
    tags: Optional[List[int]]
    business_units: Optional[List[UserBusinessUnitRoleDict]]
    cases: Optional[List[UserCasePermissionDict]]
    user_type: UserType
    tools: List[str]


class UserPageDict(TypedDict):
    id: int
    organisation: int
    email: str
    fullname: str
    role: UserRole
    active: bool
    tags_count: int
    cases_count: int
    business_unit_count: int
    company: Optional[int] = None
    user_type: UserType
    tools: List[str]


class UserDict(TypedDict):
    id: int
    organisation: int
    email: str
    fullname: str
    role: UserRole
    active: bool
    company: Optional[int]
    user_type: UserType
    tools: List[str]


class UserInvitation(TypedDict):
    id: int
    fullname: str
    email: str
    role: UserRole
    user_type: Optional[UserType]
    invitation_id: Optional[str]


class UserSearchDict(TypedDict):
    value: int
    label: str


class EmailRecipient(TypedDict):
    Email: str
    Name: str


class User(Base):
    __tablename__ = "user"

    id = Column(Integer, primary_key=True)
    organisation = Column(Integer, ForeignKey("organisation.id"))
    company = Column(Integer, ForeignKey("company.id"), nullable=True)
    email = Column(String, nullable=False, unique=True)
    fullname = Column(String, nullable=False)
    password = Column(String, nullable=True)
    role = Column(Enum(UserRole, name="user_role"), nullable=False)
    user_type = Column(
        Enum(UserType, native_enum=False, length=50),
        nullable=True,
        server_default=None,
    )
    all_cases = Column(SmallInteger, nullable=False, default=0)
    is_active = Column(SmallInteger, nullable=False, default=0)
    invitation_id = Column(String, nullable=True)
    tools = Column(
        ARRAY(String),
        nullable=False,
        default=list,
        server_default="{}",
    )
    created_at = Column(DateTime, nullable=False, server_default=func.now())
    updated_at = Column(
        DateTime,
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    user_organisation = relationship(
        "Organisation",
        cascade="all, delete",
        passive_deletes=True,
        back_populates="users",
    )
    user_company = relationship(
        "Company",
        cascade="all, delete",
        passive_deletes=True,
        back_populates="user_company_detail",
    )
    user_tags = relationship(
        UserTag,
        cascade="all, delete",
        passive_deletes=True,
        back_populates="user_tag_detail",
    )
    user_case_access = relationship(
        UserCaseAccess,
        cascade="all, delete",
        passive_deletes=True,
        back_populates="user_case_access_detail",
    )
    user_business_units = relationship(
        "UserBusinessUnit",
        cascade="all, delete",
        passive_deletes=True,
        back_populates="user_business_unit_user_detail",
    )

    def __init__(
        self,
        organisation: int,
        email: str,
        fullname: str,
        role: UserRole,
        id: Optional[int] = None,
        is_active: Optional[int] = 0,
        invitation_id: Optional[str] = None,
        password: Optional[str] = None,
        all_cases: Optional[int] = 0,
        company: Optional[int] = None,
        tools: Optional[List[str]] = None,
    ):
        self.id = id
        self.organisation = organisation
        self.email = email
        self.fullname = fullname
        self.password = password
        self.role = role
        self.user_type = (
            UserType.external_regular
            if role == UserRole.user
            else UserType.internal
        )
        self.all_cases = all_cases
        self.is_active = is_active
        self.invitation_id = invitation_id
        self.company = company
        self.tools = (
            [t.value if isinstance(t, enum.Enum) else str(t) for t in tools]
            if tools is not None
            else [ToolType.idc.value, ToolType.academy.value]
        )

    def __repr__(self) -> int:
        return f"<User {self.id}>"

    @property
    def serialize(self) -> UserDict:
        return {
            "id": self.id,
            "organisation": self.organisation,
            "company": self.company,
            "email": self.email,
            "fullname": self.fullname,
            "role": self.role,
            "user_type": self.user_type,
            "active": self.is_active,
            "tools": self.tools if self.tools is not None else [],
        }

    @property
    def to_user_info(self) -> UserInfo:
        business_unit_detail = [
            bu.to_business_unit_detail for bu in self.user_business_units
        ]
        business_unit_detail = (
            business_unit_detail if business_unit_detail else None
        )

        case_access = []
        if self.user_case_access:
            case_access = [c.to_case_permission for c in self.user_case_access]

        user_profile = None
        if hasattr(self, "profile") and self.profile:
            user_profile = self.profile.to_dict()

        tools_list = self.tools if self.tools is not None else []
        if "idc" in tools_list:
            company_name = (
                self.user_company.name if self.user_company else None
            )
        else:
            company_name = (
                self.profile.company_name
                if (hasattr(self, "profile") and self.profile)
                else None
            )

        return {
            "id": self.id,
            "fullname": self.fullname,
            "email": self.email,
            "role": self.role,
            "all_cases": self.all_cases,
            "active": self.is_active,
            "business_unit_detail": business_unit_detail,
            "organisation_detail": self.user_organisation.serialize,
            "tags_count": len(self.user_tags),
            "cases_count": len(self.user_case_access),
            "case_access": case_access,
            "internal_user": (
                True if self.user_type == UserType.internal else False
            ),
            "company": self.company,
            "company_name": company_name,
            "user_type": self.user_type,
            "user_profile": user_profile,
            "tools": tools_list,
        }

    @property
    def to_user_detail(self) -> UserDetailDict:
        tags = []
        business_units = []
        cases = []
        if self.user_business_units:
            business_units = [
                bu.to_business_unit_role for bu in self.user_business_units
            ]
        if self.user_tags:
            tags = [t.tag for t in self.user_tags]
        if self.user_case_access:
            cases = [c.to_case_permission for c in self.user_case_access]
        academy_company = (
            self.profile.company_name
            if (hasattr(self, "profile") and self.profile)
            else None
        )
        return {
            "id": self.id,
            "fullname": self.fullname,
            "email": self.email,
            "role": self.role,
            "all_cases": self.all_cases,
            "active": self.is_active,
            "organisation": self.organisation,
            "company": self.company,
            "academy_company": academy_company,
            "tags": tags,
            "business_units": business_units,
            "cases": cases,
            "user_type": self.user_type,
            "tools": self.tools if self.tools is not None else [],
        }

    @property
    def to_user_list(self) -> UserPageDict:
        return {
            "id": self.id,
            "organisation": self.organisation,
            "email": self.email,
            "fullname": self.fullname,
            "role": self.role,
            "active": self.is_active,
            "tags_count": len(self.user_tags),
            "cases_count": len(self.user_case_access),
            "business_unit_count": len(self.user_business_units),
            "company": self.company,
            "user_type": self.user_type,
            "tools": self.tools if self.tools is not None else [],
        }

    @property
    def to_user_invitation(self) -> UserInvitation:
        return {
            "id": self.id,
            "fullname": self.fullname,
            "email": self.email,
            "role": self.role,
            "user_type": self.user_type,
            "invitation_id": self.invitation_id,
        }

    @property
    def to_search_dropdown(self) -> UserSearchDict:
        label = f"{self.fullname} <{self.email}>"
        return {"value": self.id, "label": label}

    @property
    def recipient(self) -> EmailRecipient:
        return {"Email": self.email, "Name": self.fullname}


class UserBase(BaseModel):
    id: Optional[int] = None
    email: str
    fullname: str
    organisation: Optional[int] = None
    role: Optional[UserRole] = UserRole.user
    password: Optional[SecretStr] = None
    all_cases: Optional[bool] = False
    tags: Optional[str] = None
    cases: Optional[str] = None
    business_units: Optional[str] = None
    company: Optional[int] = None
    user_type: Optional[UserType] = None
    tools: Optional[List[ToolType]] = None

    @field_validator("tags")
    @classmethod
    def validate_tags(cls, value) -> dict:
        return json_load(value=value)

    @field_validator("cases")
    @classmethod
    def validate_cases(cls, value) -> dict:
        return json_load(value=value)

    @field_validator("business_units")
    @classmethod
    def validate_business_units(cls, value, info: ValidationInfo) -> dict:
        value = validate_business_units(value=value, info=info)
        return value

    @classmethod
    def as_form(
        cls,
        fullname: str = Form(...),
        email: str = Form(...),
        organisation: int = Form(None),
        company: int = Form(None),
        password: SecretStr = Form(None),
        role: UserRole = Form(None),
        all_cases: bool = Form(False),
        tags: str = Form(None, description=tags_desc),
        cases: str = Form(None, description=cases_desc),
        business_units: str = Form(None, description=bus_desc),
        user_type: Optional[UserType] = Form(None),
        tools: Optional[List[ToolType]] = Form(None),
    ):
        return cls(
            fullname=fullname,
            email=email,
            password=password,
            organisation=organisation,
            company=company,
            role=role,
            all_cases=all_cases,
            tags=tags,
            cases=cases,
            business_units=business_units,
            user_type=user_type,
            tools=tools,
        )


class UserResponse(BaseModel):
    current: int
    data: List[UserPageDict]
    total: int
    total_page: int


class UserUpdateBase(BaseModel):
    fullname: str
    organisation: Optional[int] = None
    role: Optional[UserRole] = None
    all_cases: Optional[bool] = False
    is_active: Optional[bool] = False
    password: Optional[SecretStr] = None
    tags: Optional[str] = None
    cases: Optional[str] = None
    business_units: Optional[str] = None
    company: Optional[int] = None
    user_type: Optional[UserType] = None
    tools: Optional[List[ToolType]] = None

    @field_validator("tags")
    @classmethod
    def validate_tags(cls, value) -> dict:
        return json_load(value=value)

    @field_validator("cases")
    @classmethod
    def validate_cases(cls, value) -> dict:
        return json_load(value=value)

    @field_validator("business_units")
    @classmethod
    def validate_business_units(cls, value, info: ValidationInfo) -> dict:
        value = validate_business_units(value=value, info=info)
        return value

    @classmethod
    def as_form(
        cls,
        fullname: str = Form(...),
        organisation: int = Form(None),
        company: int = Form(None),
        password: SecretStr = Form(None),
        role: UserRole = Form(None),
        all_cases: bool = Form(False),
        is_active: bool = Form(False),
        tags: str = Form(None, description=tags_desc),
        cases: str = Form(None, description=cases_desc),
        business_units: str = Form(None, description=bus_desc),
        user_type: Optional[UserType] = Form(None),
        tools: Optional[List[ToolType]] = Form(None),
    ):
        return cls(
            fullname=fullname,
            password=password,
            role=role,
            all_cases=all_cases,
            organisation=organisation,
            company=company,
            is_active=is_active,
            tags=tags,
            cases=cases,
            business_units=business_units,
            user_type=user_type,
            tools=tools,
        )


def validate_password_strength(v: str) -> str:
    if len(v) < 8:
        raise ValueError("Password must be at least 8 characters long")
    if not re.search(r"[A-Z]", v):
        raise ValueError(
            "Password must contain at least one uppercase letter"
        )
    if not re.search(r"[a-z]", v):
        raise ValueError(
            "Password must contain at least one lowercase letter"
        )
    if not re.search(r"\d", v):
        raise ValueError("Password must contain at least one digit")
    if not re.search(r"[-._!\"`'#%&,:;<>=@{}~$()*+/?[\]^|]", v):
        raise ValueError(
            "Password must contain at least one special character"
        )
    return v


class UserProfileUpdateRequest(BaseModel):
    fullname: Optional[str] = None
    company_name: Optional[str] = None
    current_password: Optional[str] = None
    new_password: Optional[str] = None

    @field_validator("fullname")
    @classmethod
    def validate_fullname(cls, v: Optional[str]) -> Optional[str]:
        if v is not None:
            v = v.strip()
            if not v:
                raise ValueError("Fullname cannot be empty")
            if len(v) > 125:
                raise ValueError("Fullname cannot exceed 125 characters")
        return v

    @field_validator("company_name")
    @classmethod
    def validate_company_name(cls, v: Optional[str]) -> Optional[str]:
        if v is not None:
            v = v.strip()
            if len(v) > 255:
                raise ValueError(
                    "Company name cannot exceed 255 characters"
                )
        return v

    @field_validator("new_password")
    @classmethod
    def validate_new_password(cls, v: Optional[str]) -> Optional[str]:
        if v is not None:
            return validate_password_strength(v)
        return v


class ChangePasswordRequest(BaseModel):
    current_password: str = Field(..., min_length=1)
    new_password: str

    @field_validator("new_password")
    @classmethod
    def validate_new_password(cls, v: str) -> str:
        return validate_password_strength(v)


class UserRegisterAcademy(BaseModel):
    fullname: Optional[str] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    email: EmailStr
    password: str
    company_name: str
    company_type: Optional[str] = None
    sector: Optional[str] = None
    region_id: Optional[int] = None
    region_name: Optional[str] = None
    countries: List[str] = Field(default_factory=list)
    job_role: Optional[str] = Field(default=None, max_length=100)
    idh_business_unit: Optional[str] = Field(default=None, max_length=125)
    commodities: List[str] = Field(default_factory=list)

    @field_validator("fullname")
    @classmethod
    def validate_fullname(cls, v: Optional[str]) -> Optional[str]:
        if v is not None:
            v = v.strip()
            if not v:
                raise ValueError("Fullname cannot be empty")
        return v

    @model_validator(mode="after")
    def validate_name_presence(self):
        # Either fullname must be provided, or both first_name and last_name
        has_fullname = bool(self.fullname and self.fullname.strip())
        has_split_name = bool(
            (self.first_name and self.first_name.strip())
            or (self.last_name and self.last_name.strip())
        )
        if not has_fullname and not has_split_name:
            raise ValueError(
                "Either fullname or first_name/last_name must be provided"
            )
        return self

    @field_validator("first_name", "last_name")
    @classmethod
    def sanitize_names(cls, v: Optional[str]) -> Optional[str]:
        if v is not None:
            v = v.strip()
            return v if v else None
        return v

    @field_validator("company_name")
    @classmethod
    def validate_company_name(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("Company name cannot be empty")
        if len(v) > 255:
            raise ValueError("Company name cannot exceed 255 characters")
        return v

    @field_validator("password")
    @classmethod
    def validate_password_complexity(cls, v: str) -> str:
        return validate_password_strength(v)

    @field_validator("company_type", "job_role")
    @classmethod
    def validate_company_type(cls, v: Optional[str]) -> Optional[str]:
        if v is not None:
            v = v.strip()
            if len(v) > 100:
                raise ValueError("Field cannot exceed 100 characters")
            return v if v else None
        return v

    @field_validator("idh_business_unit")
    @classmethod
    def validate_idh_business_unit(cls, v: Optional[str]) -> Optional[str]:
        if v is not None:
            v = v.strip()
            if len(v) > 125:
                raise ValueError("IDH Business Unit cannot exceed 125 characters")
            return v if v else None
        return v

    @field_validator("countries")
    @classmethod
    def sanitize_countries(cls, v: List[str]) -> List[str]:
        return clean_string_list(v)


class CompleteInvitationRequest(BaseModel):
    password: str
    first_name: str
    last_name: str
    company_name: Optional[str] = None
    company_type: Optional[str] = None
    sector: Optional[str] = None
    region_id: Optional[int] = None
    region_name: Optional[str] = None
    countries: List[str] = Field(default_factory=list)
    job_role: Optional[str] = Field(default=None, max_length=100)
    idh_business_unit: Optional[str] = Field(default=None, max_length=125)
    commodities: List[str] = Field(default_factory=list)

    @field_validator("first_name", "last_name")
    @classmethod
    def validate_name(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("Name cannot be empty")
        if len(v) > 125:
            raise ValueError("Name cannot exceed 125 characters")
        return v

    @field_validator("password")
    @classmethod
    def validate_password_complexity(cls, v: str) -> str:
        return validate_password_strength(v)

    @field_validator("company_type", "job_role")
    @classmethod
    def validate_company_type(cls, v: Optional[str]) -> Optional[str]:
        if v is not None:
            v = v.strip()
            if len(v) > 100:
                raise ValueError("Field cannot exceed 100 characters")
            return v if v else None
        return v

    @field_validator("idh_business_unit")
    @classmethod
    def validate_idh_business_unit(cls, v: Optional[str]) -> Optional[str]:
        if v is not None:
            v = v.strip()
            if len(v) > 125:
                raise ValueError("IDH Business Unit cannot exceed 125 characters")
            return v if v else None
        return v

    @field_validator("countries")
    @classmethod
    def sanitize_countries(cls, v: List[str]) -> List[str]:
        return clean_string_list(v)


class CheckAcademyEmailResponse(BaseModel):
    exists: bool
    is_academy_user: bool
    has_idc_access: bool
    user_id: Optional[int] = None
    fullname: Optional[str] = None
    academy_company: Optional[str] = None


class AcademyRegisterResponse(BaseModel):
    message: str


class AcademyVerifyResponse(BaseModel):
    message: str
    verified: bool


class ResendAcademyVerifyRequest(BaseModel):
    email: EmailStr


class ResendAcademyVerifyResponse(BaseModel):
    message: str


class GrantIdcAccessRequest(BaseModel):
    company_id: int
    user_type: Optional[UserType] = None
    role: Optional[UserRole] = None
    business_units: Optional[List[dict]] = None
