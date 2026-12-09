"""Living Income Academy - User Profile CRUD Operations."""

from typing import Optional
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from models.region import Region
from models.user import User, clean_string_list, is_idh_staff
from models.user_profile import UserProfile, UserProfileUpdatePayload


def get_or_create_user_profile(
    session: Session, user: User, commit: bool = True
) -> UserProfile:
    """Retrieve existing user profile or auto-provision one from user info.

    If no user_profile record exists for user.id, provisions a new record
    parsing first_name and last_name from user.fullname, with default
    empty commodities list.
    """
    profile = (
        session.query(UserProfile)
        .filter(UserProfile.user_id == user.id)
        .first()
    )
    if profile:
        return profile

    fullname = (user.fullname or "").strip()
    if fullname:
        parts = fullname.split(" ", 1)
        first_name: Optional[str] = parts[0]
        last_name: Optional[str] = parts[1] if len(parts) > 1 else None
    else:
        first_name = None
        last_name = None

    profile = UserProfile(
        user_id=user.id,
        first_name=first_name,
        last_name=last_name,
        commodities=[],
    )
    session.add(profile)
    if commit:
        session.commit()
        session.refresh(profile)
    else:
        session.flush()
    return profile


def update_user_profile(
    session: Session,
    user: User,
    payload: UserProfileUpdatePayload,
    commit: bool = True,
) -> UserProfile:
    """Update learner profile and sync display name to user.fullname.

    Preserves user.company foreign key while updating organizational
    attributes in user_profile. Validates region_id if provided.
    """
    profile = get_or_create_user_profile(
        session=session, user=user, commit=commit
    )
    update_data = payload.model_dump(exclude_unset=True)

    if "first_name" in update_data:
        profile.first_name = update_data["first_name"]

    if "last_name" in update_data:
        profile.last_name = update_data["last_name"]

    if "company_name" in update_data:
        profile.company_name = update_data["company_name"]

    if "company_type" in update_data:
        profile.company_type = update_data["company_type"]

    if "sector" in update_data:
        profile.sector = update_data["sector"]

    if "region_id" in update_data:
        region_id = update_data["region_id"]
        if region_id is not None:
            region = (
                session.query(Region)
                .filter(Region.id == region_id)
                .first()
            )
            if not region:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Region with id {region_id} not found",
                )
            profile.region_id = region.id
            if (
                "region_name" not in update_data
                or not update_data.get("region_name")
            ):
                profile.region_name = region.name
        else:
            profile.region_id = None

    if "region_name" in update_data:
        profile.region_name = update_data["region_name"]

    if "countries" in update_data:
        profile.countries = clean_string_list(update_data["countries"])

    if "job_role" in update_data:
        raw_role = update_data["job_role"]
        profile.job_role = (
            raw_role.strip() if isinstance(raw_role, str) and raw_role.strip() else None
        )

    # Server-side IDH staff guard: external users cannot store idh_business_unit
    if not is_idh_staff(
        user.email, user.user_type, company_name=profile.company_name
    ):
        profile.idh_business_unit = None
    elif "idh_business_unit" in update_data:
        raw_bu = update_data["idh_business_unit"]
        profile.idh_business_unit = (
            raw_bu.strip() if isinstance(raw_bu, str) and raw_bu.strip() else None
        )

    if "commodities" in update_data:
        profile.commodities = clean_string_list(update_data["commodities"])

    # Sync full name back to user model
    full_name = f"{profile.first_name or ''} {profile.last_name or ''}".strip()
    if full_name:
        user.fullname = full_name
        session.add(user)

    session.add(profile)
    if commit:
        session.commit()
        session.refresh(profile)
    else:
        session.flush()
    return profile
