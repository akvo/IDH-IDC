import os
import secrets
import db.crud_user as crud_user
import db.crud_user_business_unit as crud_bu
import db.crud_company as crud_company
import db.crud_refresh_token as crud_refresh_token
import db.crud_reset_password as crud_reset_pwd
import db.crud_case as crud_case
import db.crud_user_case_access as crud_uca
import db.crud_tag as crud_tag
import db.crud_question as crud_question
import db.crud_reference_data as crud_ref_data
from db.crud_organisation import default_organisation
from db.academy import crud_profile, crud_settings

from math import ceil
from middleware import (
    REFRESH_COOKIE_NAME,
    Token,
    authenticate_user,
    clear_refresh_cookie,
    generate_user_token,
    verify_user,
    verify_password,
    get_password_hash,
    set_refresh_cookie,
    verify_admin,
)
from fastapi import (
    Depends,
    HTTPException,
    status,
    APIRouter,
    Request,
    Query,
    Form,
)
from fastapi import Response
from fastapi.security import HTTPBearer
from fastapi.security import HTTPBasicCredentials as credentials
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from fastapi.responses import JSONResponse, RedirectResponse
from sqlalchemy import func
from sqlalchemy.orm import Session
from db.connection import get_session
from models.user import (
    User,
    ToolType,
    UserType,
    UserDict,
    UserBase,
    UserResponse,
    UserInfo,
    UserUpdateBase,
    UserInvitation,
    UserDetailDict,
    UserRole,
    UserSearchDict,
    FilterUserRole,
    UserRegisterAcademy,
    AcademyRegisterResponse,
    AcademyVerifyResponse,
    ResendAcademyVerifyRequest,
    ResendAcademyVerifyResponse,
    UserProfileUpdateRequest,
    ChangePasswordRequest,
    GrantIdcAccessRequest,
    CompleteInvitationRequest,
    CheckAcademyEmailResponse,
    validate_password_strength,
    clean_string_list,
    is_idh_staff,
)
from models.academy.academy_schemas import (
    ChangePasswordPayload,
    ChangePasswordResponse,
)
from models.user_profile import UserProfileUpdatePayload
from models.user_business_unit import UserBusinessUnitRole
from typing import Annotated, List, Optional, Union
from pydantic import SecretStr
from http import HTTPStatus
from utils.mailer import Email, MailTypeEnum

security = HTTPBearer()
user_route = APIRouter()

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/user/login")
oauth2_scopes = ["openid", "email"]


class OAuth2PasswordRequestFormMasked(OAuth2PasswordRequestForm):
    """OAuth2 password form with format='password' to mask sensitive fields in Swagger UI."""

    def __init__(
        self,
        *,
        grant_type: Annotated[
            Union[str, None], Form(pattern="password")
        ] = None,
        username: Annotated[str, Form()],
        password: Annotated[
            str, Form(json_schema_extra={"format": "password"})
        ],
        scope: Annotated[str, Form()] = "",
        client_id: Annotated[Union[str, None], Form()] = None,
        client_secret: Annotated[
            Union[str, None], Form(json_schema_extra={"format": "password"})
        ] = None,
    ):
        super().__init__(
            grant_type=grant_type,
            username=username,
            password=password,
            scope=scope,
            client_id=client_id,
            client_secret=client_secret,
        )


webdomain = os.environ.get("WEBDOMAIN", "localhost:3000")
if webdomain == "idc.akvo.org":
    webdomain = "incomedrivercalculator.idhtrade.org"
if "https://" not in webdomain and "http://" not in webdomain:
    if "localhost" in webdomain or "127.0.0.1" in webdomain:
        webdomain = f"http://{webdomain}"
    else:
        webdomain = f"https://{webdomain}"

ALLOWED_ORIGINS = {
    webdomain,
    "http://localhost:3000",
    "http://127.0.0.1:3000",
}


def get_safe_base_url(req: Request) -> str:
    origin = req.headers.get("origin")
    return origin if origin in ALLOWED_ORIGINS else webdomain


@user_route.post(
    "/user/login",
    response_model=Token,
    summary="user login",
    name="user:login",
    tags=["User"],
)
def login(
    req: Request,
    response: Response,
    payload: OAuth2PasswordRequestFormMasked = Depends(),
    remember_me: bool = Form(False),
    session: Session = Depends(get_session),
):
    if payload.grant_type and payload.grant_type != "password":
        raise HTTPException(status_code=404, detail="Invalid Grant Type")
    if payload.client_id and payload.client_id != os.environ["CLIENT_ID"]:
        raise HTTPException(status_code=404, detail="Invalid Client ID")
    if (
        payload.client_secret
        and payload.client_secret != os.environ["CLIENT_SECRET"]
    ):
        raise HTTPException(status_code=404, detail="Invalid Client Secret")
    for scope in payload.scopes:
        if scope not in oauth2_scopes:
            raise HTTPException(status_code=404, detail="Scope Not Found")
    user = authenticate_user(
        session=session, email=payload.username, password=payload.password
    )
    if not user or not user.is_active:
        if user and not user.is_active and user.invitation_id:
            return JSONResponse(
                status_code=status.HTTP_401_UNAUTHORIZED,
                content={
                    "detail": "Please confirm your email address first.",
                    "error_code": "ACCOUNT_NOT_VERIFIED",
                    "email": user.email,
                },
                headers={"WWW-Authenticate": "Bearer"},
            )
        raise HTTPException(
            detail=(
                "Incorrect email or password."
                if not user
                else "You can't login until your account is approved."
            ),
            status_code=status.HTTP_401_UNAUTHORIZED,
            headers={"WWW-Authenticate": "Bearer"},
        )
    access_token = generate_user_token(user)
    raw_refresh, _ = crud_refresh_token.issue_refresh_token(
        session=session, user_id=user.id, remember_me=remember_me
    )
    set_refresh_cookie(response, req, raw_refresh, remember_me=remember_me)
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": user.to_user_info,
    }


@user_route.post(
    "/user/refresh",
    response_model=Token,
    summary="Rotate refresh token and issue new access token",
    name="user:refresh",
    tags=["User"],
)
def refresh_token(
    req: Request,
    response: Response,
    session: Session = Depends(get_session),
):
    raw_token = req.cookies.get(REFRESH_COOKIE_NAME)
    rotated = (
        crud_refresh_token.rotate_refresh_token(
            session=session, raw_token=raw_token
        )
        if raw_token
        else None
    )
    if not rotated:
        err = JSONResponse(
            status_code=status.HTTP_401_UNAUTHORIZED,
            content={"detail": "Invalid or expired refresh token"},
            headers={"WWW-Authenticate": "Bearer"},
        )
        clear_refresh_cookie(err, req)
        return err

    new_raw, new_record, user = rotated
    access_token = generate_user_token(user)
    set_refresh_cookie(
        response, req, new_raw, remember_me=new_record.remember_me
    )
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": user.to_user_info,
    }


@user_route.post(
    "/user/logout",
    summary="Revoke refresh token and clear session cookie",
    name="user:logout",
    tags=["User"],
)
def logout(
    req: Request,
    response: Response,
    session: Session = Depends(get_session),
):
    raw_token = req.cookies.get(REFRESH_COOKIE_NAME)
    if raw_token:
        crud_refresh_token.revoke_token(session=session, raw_token=raw_token)
    clear_refresh_cookie(response, req)
    return {"message": "Logged out successfully"}


@user_route.get(
    "/user",
    response_model=UserResponse,
    summary="get all users",
    name="user:get_all",
    tags=["User"],
)
def get_all(
    req: Request,
    page: int = 1,
    limit: int = 10,
    search: Optional[str] = Query(None),
    approved: Optional[bool] = Query(True),
    organisation: Optional[int] = Query(None),
    role: Optional[FilterUserRole] = Query(None),
    company: Optional[int] = Query(None),
    tool: Optional[ToolType] = Query(None),
    session: Session = Depends(get_session),
    credentials: credentials = Depends(security),
):
    user = verify_admin(session=session, authenticated=req.state.authenticated)
    business_unit_users = []
    if user.role == UserRole.admin:
        business_unit_users = crud_bu.find_users_in_same_business_unit(
            session=session,
            business_units=[
                bu.business_unit for bu in user.user_business_units
            ],
        )
    user = crud_user.get_all_user(
        session=session,
        search=search,
        organisation=organisation,
        approved=approved,
        skip=(limit * (page - 1)),
        limit=limit,
        business_unit_users=business_unit_users,
        role=role,
        company=company,
        tool=tool,
    )
    if not user:
        raise HTTPException(status_code=404, detail="Not found")
    # count total user
    total = crud_user.count(
        session=session,
        search=search,
        organisation=organisation,
        approved=approved,
        business_unit_users=business_unit_users,
        role=role,
        company=company,
        tool=tool,
    )
    user = [u.to_user_list for u in user]
    total_page = ceil(total / limit) if total > 0 else 0
    if total_page < page:
        raise HTTPException(status_code=404, detail="Not found")
    return {
        "current": page,
        "data": user,
        "total": total,
        "total_page": total_page,
    }


@user_route.get(
    "/user/me",
    response_model=UserInfo,
    summary="get account information",
    name="user:me",
    tags=["User"],
)
def get_me(
    req: Request,
    session: Session = Depends(get_session),
    credentials: credentials = Depends(security),
):
    user = verify_user(session=session, authenticated=req.state.authenticated)
    return user.to_user_info


# user register by admin (user invitation)
@user_route.post(
    "/user/register",
    response_model=UserDict,
    summary="user register",
    name="user:register",
    tags=["User"],
)
def register(
    req: Request,
    payload: UserBase = Depends(UserBase.as_form),
    invitation_id: Optional[bool] = False,
    session: Session = Depends(get_session),
):
    # check invitation or not
    user = None
    if invitation_id:
        if hasattr(req.state, "authenticated"):
            user = verify_admin(
                session=session, authenticated=req.state.authenticated
            )
        else:
            raise HTTPException(status_code=403, detail="Forbidden access")
    # Check if user exist by email
    check_user_exist = crud_user.get_user_by_email(
        session=session, email=payload.email.strip().lower()
    )
    if check_user_exist:
        if invitation_id and ToolType.idc.value not in (
            check_user_exist.tools or []
        ):
            academy_company = (
                check_user_exist.profile.company_name
                if hasattr(check_user_exist, "profile")
                and check_user_exist.profile
                else None
            )
            raise HTTPException(
                status_code=409,
                detail={
                    "message": "User already has an Academy account",
                    "is_academy_user": True,
                    "user_id": check_user_exist.id,
                    "fullname": check_user_exist.fullname,
                    "email": check_user_exist.email,
                    "academy_company": academy_company,
                },
            )
        raise HTTPException(
            status_code=409, detail=f"User {payload.email} already exist."
        )
    if payload.password:
        payload.password = payload.password.get_secret_value()
        payload.password = get_password_hash(payload.password)
    is_editor_or_viewer = payload.role in [UserRole.editor, UserRole.viewer]
    # if super_admin invite editor/viewer
    if (
        user
        and user.role == UserRole.super_admin
        and is_editor_or_viewer
        and not payload.business_units
    ):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"business_units required for {payload.role.value} role",
        )
    # EOL super_admin invite editor/viewer
    # generate business unit for editor/viewer invited by admin
    if user and user.role == UserRole.admin and is_editor_or_viewer:
        same_business_units = crud_user.find_same_business_unit(
            session=session, user_id=user.id
        )
        payload_bu = []
        for bu in same_business_units:
            payload_bu.append(
                {
                    "business_unit": bu.business_unit,
                    "role": UserBusinessUnitRole.member.value,
                }
            )
        payload.business_units = payload_bu
    # EOL generate business unit for editor/viewer
    user = crud_user.add_user(
        session=session, payload=payload, invitation_id=invitation_id
    )
    res_invitation_id = user.invitation_id
    recipients = [user.recipient]
    user = user.serialize
    # send email
    if invitation_id:
        # send invitation email
        url = f"{webdomain}/invitation/{res_invitation_id}"
        email = Email(
            recipients=recipients, email=MailTypeEnum.INVITATION, url=url
        )
        email.send
    # regular / internal user registration
    if not invitation_id and payload.business_units:
        # send email to business unit admin
        admins = crud_user.find_business_unit_admin(
            session=session, user_id=user["id"]
        )
        email = Email(
            recipients=[a.recipient for a in admins],
            email=MailTypeEnum.REG_NEW,
        )
        email.send
    # external user registration
    if not invitation_id and not payload.business_units:
        # send email to super admin
        super_admins = crud_user.find_super_admin(session=session)
        email = Email(
            recipients=[a.recipient for a in super_admins],
            email=MailTypeEnum.REG_NEW,
        )
        email.send
    return user


def _apply_extended_profile_fields(profile, payload, user: User) -> None:
    """Apply extended profile dropdown fields with IDH-staff guard."""
    if payload.company_type:
        profile.company_type = payload.company_type.strip()
    if payload.sector:
        profile.sector = payload.sector.strip()
    if payload.region_id is not None:
        profile.region_id = payload.region_id
    if payload.region_name:
        profile.region_name = payload.region_name.strip()
    if payload.countries is not None:
        profile.countries = clean_string_list(payload.countries)
    if payload.job_role:
        profile.job_role = payload.job_role.strip()
    if is_idh_staff(user.email, user.user_type, company_name=profile.company_name):
        profile.idh_business_unit = (
            payload.idh_business_unit.strip()
            if payload.idh_business_unit and payload.idh_business_unit.strip()
            else None
        )
    else:
        profile.idh_business_unit = None
    if payload.commodities is not None:
        profile.commodities = clean_string_list(payload.commodities)


@user_route.post(
    "/user/register-academy",
    response_model=AcademyRegisterResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register new user for Living Income Academy",
    name="user:register_academy",
    tags=["User"],
)
def register_academy(
    req: Request,
    payload: UserRegisterAcademy,
    session: Session = Depends(get_session),
):
    normalized_email = payload.email.strip().lower()
    check_user_exist = crud_user.get_user_by_email(
        session=session, email=normalized_email
    )
    if check_user_exist:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"User {normalized_email} already exists.",
        )

    # Derive fullname from first_name and last_name if present, or fallback to fullname
    first_name = (payload.first_name or "").strip()
    last_name = (payload.last_name or "").strip()
    if first_name or last_name:
        derived_fullname = f"{first_name} {last_name}".strip()
    else:
        derived_fullname = (payload.fullname or "").strip()
    if not derived_fullname:
        derived_fullname = normalized_email.split("@")[0]

    verification_token = secrets.token_hex(32)
    hashed_password = get_password_hash(payload.password)
    def_org = default_organisation(session=session, name="IDH")
    organisation_id = def_org.id if def_org else None

    user = User(
        fullname=derived_fullname,
        email=normalized_email,
        password=hashed_password,
        role=UserRole.user,
        organisation=organisation_id,
        company=None,
        is_active=0,
        all_cases=0,
        invitation_id=verification_token,
        tools=[ToolType.academy.value],
    )
    session.add(user)
    session.commit()
    session.flush()
    session.refresh(user)

    profile = crud_profile.get_or_create_user_profile(
        session=session, user=user
    )
    if first_name:
        profile.first_name = first_name
    if last_name:
        profile.last_name = last_name
    profile.company_name = payload.company_name.strip()
    _apply_extended_profile_fields(profile, payload, user)
    session.commit()

    base_url = get_safe_base_url(req)
    verify_url = f"{base_url}/verify-academy?token={verification_token}"
    email = Email(
        recipients=[user.recipient],
        email=MailTypeEnum.ACADEMY_VERIFY,
        url=verify_url,
    )
    email.send

    return {
        "message": (
            "Registration successful. Please check your email "
            "to verify your account."
        )
    }


@user_route.get(
    "/user/verify-academy",
    response_model=AcademyVerifyResponse,
    summary="Verify Living Income Academy registration token",
    name="user:verify_academy",
    tags=["User"],
)
def verify_academy(
    req: Request,
    token: str = Query(..., description="Verification token"),
    session: Session = Depends(get_session),
):
    if not token or not token.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Verification token is required.",
        )

    user = (
        session.query(User)
        .filter(User.invitation_id == token.strip())
        .first()
    )
    if not user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired verification token.",
        )

    user.is_active = 1
    user.invitation_id = None
    session.commit()

    accept_header = req.headers.get("accept", "")
    if "text/html" in accept_header:
        base_url = get_safe_base_url(req)
        return RedirectResponse(
            url=f"{base_url}/login?verified=true",
            status_code=status.HTTP_302_FOUND,
        )

    return {
        "message": "Account verified successfully. You may now log in.",
        "verified": True,
    }


@user_route.post(
    "/user/resend-verification",
    response_model=ResendAcademyVerifyResponse,
    summary="Resend verification email for Living Income Academy",
    name="user:resend_verification",
    tags=["User"],
)
@user_route.post(
    "/user/resend-academy-verification",
    response_model=ResendAcademyVerifyResponse,
    summary="Resend verification email for Living Income Academy",
    name="user:resend_academy_verification",
    tags=["User"],
)
def resend_academy_verification(
    req: Request,
    payload: ResendAcademyVerifyRequest,
    session: Session = Depends(get_session),
):
    normalized_email = payload.email.strip().lower()
    user = crud_user.get_user_by_email(session=session, email=normalized_email)
    if (
        user
        and not user.is_active
        and ToolType.academy.value in (user.tools or [])
    ):
        if not user.invitation_id:
            user.invitation_id = secrets.token_hex(32)
            session.commit()
            session.refresh(user)

        base_url = get_safe_base_url(req)
        verify_url = f"{base_url}/verify-academy?token={user.invitation_id}"
        email = Email(
            recipients=[user.recipient],
            email=MailTypeEnum.ACADEMY_VERIFY,
            url=verify_url,
        )
        email.send

    return {
        "message": "Verification link has been resent to your email address."
    }


@user_route.get(
    "/user/check-academy-email",
    response_model=CheckAcademyEmailResponse,
    summary="Check if email belongs to an existing Academy user",
    name="user:check_academy_email",
    tags=["User"],
)
def check_academy_email(
    req: Request,
    email: str = Query(..., description="Email address to check"),
    session: Session = Depends(get_session),
    credentials: credentials = Depends(security),
):
    verify_admin(session=session, authenticated=req.state.authenticated)
    normalized_email = email.strip().lower()
    user = crud_user.get_user_by_email(session=session, email=normalized_email)
    if not user:
        return {
            "exists": False,
            "is_academy_user": False,
            "has_idc_access": False,
            "user_id": None,
            "fullname": None,
            "academy_company": None,
        }

    user_tools = user.tools or []
    is_academy_user = ToolType.academy.value in user_tools
    has_idc_access = ToolType.idc.value in user_tools
    academy_company = (
        user.profile.company_name
        if hasattr(user, "profile") and user.profile
        else None
    )

    return {
        "exists": True,
        "is_academy_user": is_academy_user,
        "has_idc_access": has_idc_access,
        "user_id": user.id,
        "fullname": user.fullname,
        "academy_company": academy_company,
    }


@user_route.post(
    "/user/grant-idc-access",
    response_model=UserInfo,
    summary="Grant IDC access to an existing Academy user",
    name="user:grant_idc_access",
    tags=["User"],
)
def grant_idc_access(
    req: Request,
    payload: GrantIdcAccessRequest,
    user_id: int = Query(..., description="ID of user to grant access to"),
    session: Session = Depends(get_session),
    credentials: credentials = Depends(security),
):
    verify_admin(session=session, authenticated=req.state.authenticated)

    target_user = crud_user.get_user_by_id(session=session, id=user_id)
    if not target_user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User {user_id} not found",
        )

    # Validate company
    company_obj = crud_company.get_company_by_id(
        session=session, id=payload.company_id
    )
    if not company_obj:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Company {payload.company_id} not found",
        )

    # Update tools: ensure both 'academy' and 'idc' are present
    current_tools = list(target_user.tools or [])
    if ToolType.academy.value not in current_tools:
        current_tools.append(ToolType.academy.value)
    if ToolType.idc.value not in current_tools:
        current_tools.append(ToolType.idc.value)
    target_user.tools = current_tools

    # Set company, role, user_type
    target_user.company = payload.company_id
    if payload.role:
        target_user.role = payload.role
    if payload.user_type:
        target_user.user_type = payload.user_type
    elif not target_user.user_type:
        target_user.user_type = UserType.external_regular

    # If business units provided
    if payload.business_units:
        bu_role = (
            UserBusinessUnitRole.admin
            if target_user.role in [UserRole.super_admin, UserRole.admin]
            else UserBusinessUnitRole.member
        )
        for bu in payload.business_units:
            business_unit = crud_bu.UserBusinessUnit(
                user=target_user.id,
                role=bu_role,
                business_unit=bu["business_unit"],
            )
            target_user.user_business_units.append(business_unit)

    # If user was previously inactive from unverified invitation, activate
    target_user.is_active = 1
    session.commit()
    session.refresh(target_user)

    # Send notification email
    email = Email(
        recipients=[target_user.recipient],
        email=MailTypeEnum.IDC_ACCESS_GRANTED,
        name=target_user.fullname,
        company_name=company_obj.name,
    )
    email.send

    return target_user.to_user_info


@user_route.get(
    "/user/invitation/{invitation_id:path}",
    response_model=UserInvitation,
    summary="get invitation detail",
    name="user:invitation",
    tags=["User"],
)
def invitation(
    req: Request, invitation_id: str, session: Session = Depends(get_session)
):
    user = crud_user.get_invitation(
        session=session, invitation_id=invitation_id
    )
    if not user:
        raise HTTPException(status_code=404, detail="Not found")
    return user.to_user_invitation


@user_route.post(
    "/user/invitation/{invitation_id:path}",
    response_model=Token,
    summary="set password for invited user",
    name="user:register_password",
    tags=["User"],
)
def change_password(
    req: Request,
    invitation_id: str,
    password: SecretStr = Form(...),
    session: Session = Depends(get_session),
):
    try:
        password = get_password_hash(password.get_secret_value())
    except AttributeError:
        password = password
    user = crud_user.accept_invitation(
        session=session, invitation_id=invitation_id, password=password
    )
    if not user:
        raise HTTPException(status_code=404, detail="Not found")
    access_token = generate_user_token(user)
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": user.to_user_info,
    }


@user_route.post(
    "/user/complete-invitation/{invitation_id:path}",
    response_model=Token,
    summary="Complete invitation with full profile and password",
    name="user:complete_invitation",
    tags=["User"],
)
def complete_invitation(
    req: Request,
    invitation_id: str,
    payload: CompleteInvitationRequest,
    session: Session = Depends(get_session),
):
    user = crud_user.get_invitation(
        session=session, invitation_id=invitation_id
    )
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Invalid or expired invitation token.",
        )

    # Validate and set password
    hashed_password = get_password_hash(payload.password)
    user.password = hashed_password
    user.invitation_id = None
    user.is_active = 1

    # Update fullname
    first_name = payload.first_name.strip()
    last_name = payload.last_name.strip()
    user.fullname = f"{first_name} {last_name}".strip()

    # Ensure tools has both idc and academy for invited users
    current_tools = list(user.tools or [])
    if ToolType.idc.value not in current_tools:
        current_tools.append(ToolType.idc.value)
    if ToolType.academy.value not in current_tools:
        current_tools.append(ToolType.academy.value)
    user.tools = current_tools

    # Update / create user profile
    profile = crud_profile.get_or_create_user_profile(
        session=session, user=user
    )
    profile.first_name = first_name
    profile.last_name = last_name
    if payload.company_name:
        profile.company_name = payload.company_name.strip()
    _apply_extended_profile_fields(profile, payload, user)

    session.commit()
    session.refresh(user)

    access_token = generate_user_token(user)
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": user.to_user_info,
    }


@user_route.get(
    "/user/search_dropdown",
    response_model=List[UserSearchDict],
    summary="get users by search value",
    name="user:search_user_dropdown",
    tags=["User"],
)
def search_user(
    req: Request,
    search: str,
    session: Session = Depends(get_session),
    credentials: credentials = Depends(security),
):
    verify_user(session=session, authenticated=req.state.authenticated)
    user = crud_user.search_user(
        session=session,
        search=search,
    )
    if not user:
        return []
    return [u.to_search_dropdown for u in user]


@user_route.get(
    "/user/reset-password/{url:path}",
    response_model=UserInvitation,
    summary="Verify reset password",
    name="user:reset-password",
    tags=["User"],
)
def get_forgot_password(
    req: Request, url: str, session: Session = Depends(get_session)
):
    reset_password = crud_reset_pwd.get_reset_password(
        session=session, url=url
    )
    if not reset_password:
        raise HTTPException(status_code=404, detail="URL is not valid")
    reset_password = reset_password.serialize
    if reset_password["expired"]:
        return JSONResponse(
            status_code=status.HTTP_410_GONE,
            content={"message": "url is expired"},
        )
    user = crud_user.get_user_by_id(session=session, id=reset_password["user"])
    if not user or user.is_active != 1:
        raise HTTPException(status_code=404, detail="URL is not valid")
    return user.to_user_invitation


@user_route.post(
    "/user/{user_id}/grant-idc",
    response_model=UserDetailDict,
    summary="grant IDC access to user",
    name="user:grant_idc",
    tags=["User"],
)
def grant_idc(
    req: Request,
    user_id: int,
    payload: GrantIdcAccessRequest,
    session: Session = Depends(get_session),
    credentials: credentials = Depends(security),
):
    verify_admin(session=session, authenticated=req.state.authenticated)
    company = crud_company.get_company_by_id(
        session=session, id=payload.company_id
    )
    if not company:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Company not found"
        )
    user = crud_user.get_user_by_id(session=session, id=user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="User not found"
        )
    if user.is_active != 1:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                "User account must be verified/active before granting "
                "IDC access"
            ),
        )
    tools_list = list(user.tools or [])
    if ToolType.idc.value not in tools_list:
        user.tools = [*tools_list, ToolType.idc.value]
    user.company = company.id
    if user.role == UserRole.user:
        user.user_type = payload.user_type or (
            user.user_type
            if user.user_type in (
                UserType.external_regular,
                UserType.external_advanced,
            )
            else UserType.external_regular
        )
    session.commit()
    session.refresh(user)
    email = Email(
        recipients=[user.recipient],
        email=MailTypeEnum.IDC_ACCESS_GRANTED,
        body=(
            f"An administrator has granted you access to the "
            f"Income Driver Calculator under {company.name}."
        ),
    )
    email.send
    return user.to_user_detail


@user_route.post(
    "/user/{user_id}/revoke-idc",
    response_model=UserDetailDict,
    summary="revoke IDC access from user",
    name="user:revoke_idc",
    tags=["User"],
)
def revoke_idc(
    req: Request,
    user_id: int,
    session: Session = Depends(get_session),
    credentials: credentials = Depends(security),
):
    verify_admin(session=session, authenticated=req.state.authenticated)
    user = crud_user.get_user_by_id(session=session, id=user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="User not found"
        )
    tools_list = list(user.tools or [])
    if ToolType.idc.value not in tools_list:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User does not have IDC access",
        )

    # Check case ownership before allowing IDC access revocation
    cases_owned_by_user = crud_case.get_case_by_created_by(
        session=session, created_by=user.id
    )
    if cases_owned_by_user:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "id": user.id,
                "email": user.email,
                "cases": [case.to_dropdown for case in cases_owned_by_user],
            },
        )

    new_tools = [t for t in tools_list if t != ToolType.idc.value]
    if not new_tools:
        new_tools = [ToolType.academy.value]
    user.tools = new_tools
    user.company = None
    user.all_cases = 0
    session.commit()
    session.refresh(user)
    return user.to_user_detail


@user_route.post(
    "/user/{user_id}/deactivate",
    response_model=UserDetailDict,
    summary="deactivate user account",
    name="user:deactivate",
    tags=["User"],
)
def deactivate_user(
    req: Request,
    user_id: int,
    session: Session = Depends(get_session),
    credentials: credentials = Depends(security),
):
    admin = verify_admin(session=session, authenticated=req.state.authenticated)
    user = crud_user.get_user_by_id(session=session, id=user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="User not found"
        )
    if admin.id == user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot deactivate your own account",
        )
    user.is_active = 0
    session.commit()
    session.refresh(user)
    return user.to_user_detail


@user_route.post(
    "/user/{user_id}/activate",
    response_model=UserDetailDict,
    summary="activate user account",
    name="user:activate",
    tags=["User"],
)
def activate_user(
    req: Request,
    user_id: int,
    session: Session = Depends(get_session),
    credentials: credentials = Depends(security),
):
    verify_admin(session=session, authenticated=req.state.authenticated)
    user = crud_user.get_user_by_id(session=session, id=user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="User not found"
        )
    user.is_active = 1
    session.commit()
    session.refresh(user)
    return user.to_user_detail


@user_route.get(
    "/user/{user_id:path}",
    response_model=UserDetailDict,
    summary="get user detail by id",
    name="user:get_by_id",
    tags=["User"],
)
def get_user_by_id(
    req: Request,
    user_id: int,
    session: Session = Depends(get_session),
    credentials: credentials = Depends(security),
):
    verify_admin(session=session, authenticated=req.state.authenticated)
    user = crud_user.get_user_by_id(session=session, id=user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="User not found"
        )
    return user.to_user_detail


@user_route.put(
    "/user/profile",
    response_model=UserInfo,
    summary="update user profile",
    name="user:update_profile",
    tags=["User"],
)
def update_profile(
    req: Request,
    payload: UserProfileUpdateRequest,
    session: Session = Depends(get_session),
    credentials: credentials = Depends(security),
):
    user = verify_user(
        session=session, authenticated=req.state.authenticated
    )

    # Validate current password upfront so profile edits are never partially
    # committed when a combined password change fails authentication.
    if payload.new_password is not None:
        if not payload.current_password:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Current password is required to set a new password",
            )
        if not verify_password(payload.current_password, user.password):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Incorrect current password",
            )

    profile_update_kwargs = {}

    if payload.fullname is not None:
        trimmed_name = payload.fullname.strip()
        parts = trimmed_name.split(" ", 1)
        profile_update_kwargs["first_name"] = parts[0]
        profile_update_kwargs["last_name"] = (
            parts[1] if len(parts) > 1 else ""
        )
        user.fullname = trimmed_name

    tools_list = user.tools if user.tools is not None else []
    if "idc" not in tools_list and payload.company_name is not None:
        profile_update_kwargs["company_name"] = payload.company_name

    if profile_update_kwargs:
        crud_profile.update_user_profile(
            session=session,
            user=user,
            payload=UserProfileUpdatePayload(**profile_update_kwargs),
            commit=False,
        )
        if payload.fullname is not None:
            user.fullname = payload.fullname.strip()

    if payload.new_password is not None:
        crud_settings.change_user_password(
            session=session,
            user=user,
            payload=ChangePasswordPayload(
                current_password=payload.current_password,
                new_password=payload.new_password,
            ),
            commit=False,
        )

    session.commit()
    session.refresh(user)
    return user.to_user_info


@user_route.post(
    "/user/change-password",
    response_model=ChangePasswordResponse,
    summary="change user password",
    name="user:change_password",
    tags=["User"],
)
def change_user_password(
    req: Request,
    payload: ChangePasswordRequest,
    session: Session = Depends(get_session),
    credentials: credentials = Depends(security),
):
    user = verify_user(
        session=session, authenticated=req.state.authenticated
    )
    crud_settings.change_user_password(
        session=session,
        user=user,
        payload=ChangePasswordPayload(
            current_password=payload.current_password,
            new_password=payload.new_password,
        ),
    )
    return ChangePasswordResponse(message="Password changed successfully")


@user_route.put(
    "/user/{user_id:path}",
    response_model=UserInfo,
    summary="update user by id",
    name="user:update",
    tags=["User"],
)
def update_user_by_id(
    req: Request,
    user_id: int,
    approved: Optional[bool] = False,
    payload: UserUpdateBase = Depends(UserUpdateBase.as_form),
    session: Session = Depends(get_session),
    credentials: credentials = Depends(security),
):
    verify_user(session=session, authenticated=req.state.authenticated)
    if payload.password:
        payload.password = payload.password.get_secret_value()
        payload.password = get_password_hash(payload.password)
    user = crud_user.update_user(session=session, id=user_id, payload=payload)
    # send email to approved user
    if user and approved:
        email = Email(
            recipients=[user.recipient], email=MailTypeEnum.REG_APPROVED
        )
        email.send
    return user.to_user_info


@user_route.delete(
    "/user/{user_id:path}",
    responses={204: {"model": None}},
    status_code=HTTPStatus.NO_CONTENT,
    summary="delete user by id",
    name="user:delete",
    tags=["User"],
)
def delete(
    req: Request,
    user_id: int,
    session: Session = Depends(get_session),
    credentials: credentials = Depends(security),
):
    verify_admin(session=session, authenticated=req.state.authenticated)
    user = crud_user.get_user_by_id(session=session, id=user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="User not found"
        )

    # Make sure to check the case owner before allowing user deletion.
    cases_owned_by_user = crud_case.get_case_by_created_by(
        session=session, created_by=user.id
    )
    if cases_owned_by_user:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "id": user.id,
                "email": user.email,
                "cases": [case.to_dropdown for case in cases_owned_by_user],
            },
        )

    # Ensure that the case updated by deleted user also clean
    # by move created_by value into updated_by column
    cases_updated_by_user = crud_case.get_case_by_updated_by(
        session=session, updated_by=user.id
    )
    if cases_updated_by_user:
        for case in cases_updated_by_user:
            case.updated_by = case.created_by
        session.commit()

    # Confirm that the user's case access is removed.
    crud_uca.delete_case_access_by_user_id(session=session, user_id=user.id)

    # Verify that the user's business unit is deleted.
    crud_bu.delete_user_business_units_by_user_id(
        session=session, user_id=user.id
    )

    # Ensure that the user's ID is removed from tags created_by the user.
    tags = crud_tag.get_tag_by_user_id(session=session, user_id=user.id)
    if tags:
        for tag in tags:
            tag.created_by = None
        session.commit()

    # Verify user's ID removed from questions created_by the user
    questions = crud_question.get_question_by_created_by(
        session=session, created_by=user.id
    )
    if questions:
        for question in questions:
            question.created_by = None
        session.commit()

    # Verify user's ID removed from reference created_by the user
    references = crud_ref_data.get_reference_by_created_by(
        session=session, created_by=user.id
    )
    if references:
        for reference in references:
            reference.created_by = None
            session.flush()
            session.commit()
            session.refresh(reference)

    # finally delete user
    crud_user.delete_user(session=session, id=user.id)
    return Response(status_code=HTTPStatus.NO_CONTENT.value)


@user_route.post(
    "/user/forgot-password",
    status_code=200,
    summary="Generate Forgot Password Link",
    name="user:forgot-password",
    tags=["User"],
)
def new_forgot_password(
    req: Request,
    email: str = Form(...),
    session: Session = Depends(get_session),
):
    clean_email = email.strip().lower() if email else ""
    user = (
        session.query(User)
        .filter(func.lower(User.email) == clean_email)
        .first()
    )
    if user and user.is_active == 1:
        reset_password = crud_reset_pwd.new_reset_password(
            session=session, email=clean_email
        )
        if reset_password:
            base_url = get_safe_base_url(req)
            url = f"{base_url}/reset-password/{reset_password['url']}"
            email_msg = Email(
                recipients=[user.recipient],
                email=MailTypeEnum.FORGOT_PASSWORD,
                url=url,
            )
            email_msg.send

    return JSONResponse(
        status_code=status.HTTP_200_OK,
        content={
            "message": "If this email is registered, a password reset link has been sent."
        },
    )


@user_route.post(
    "/user/reset-password/{url:path}",
    response_model=Token,
    summary="Reset password",
    name="user:reset-password",
    tags=["User"],
)
def post_forgot_password(
    req: Request,
    url: str,
    password: SecretStr = Form(...),
    session: Session = Depends(get_session),
):
    raw_password = password.get_secret_value()
    try:
        validate_password_strength(raw_password)
    except ValueError as ve:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": "PASSWORD_RULES_NOT_MET", "message": str(ve)},
        )

    reset_password = crud_reset_pwd.get_reset_password(
        session=session, url=url
    )
    if not reset_password:
        raise HTTPException(status_code=404, detail="URL is not valid")
    reset_dict = reset_password.serialize
    if reset_dict["expired"]:
        return JSONResponse(
            status_code=status.HTTP_410_GONE,
            content={"message": "url is expired"},
        )
    target_user = crud_user.get_user_by_id(
        session=session, id=reset_dict["user"]
    )
    if not target_user:
        raise HTTPException(status_code=404, detail="URL is not valid")
    if target_user.is_active != 1:
        raise HTTPException(
            status_code=400,
            detail="User account is inactive or unverified",
        )

    # Atomic commit: update password + delete token + revoke refresh tokens
    target_user.password = get_password_hash(raw_password)
    crud_reset_pwd.delete_reset_password(session=session, url=url, commit=False)
    crud_refresh_token.revoke_all_for_user(
        session=session, user_id=target_user.id, commit=False
    )
    session.commit()
    session.refresh(target_user)

    access_token = generate_user_token(target_user)
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": target_user.to_user_info,
    }
