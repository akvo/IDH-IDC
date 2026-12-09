import json
import os
import sys
from typing import Generator

import pytest
from fastapi import FastAPI
from httpx import AsyncClient
from sqlalchemy import text
from sqlalchemy.orm import Session

from db.crud_organisation import default_organisation
from middleware import generate_user_token, get_password_hash
from models.business_unit import BusinessUnit
from models.commodity import Commodity
from models.profile_dropdown_option import ProfileDropdownOption
from models.user import (
    ToolType,
    User,
    UserRole,
    UserType,
    is_idh_organisation,
    is_idh_staff,
)
from models.user_profile import UserProfile

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(BASE_DIR)


@pytest.fixture
def clean_profile_dropdown_options(session: Session) -> Generator:
    session.query(ProfileDropdownOption).delete()
    session.commit()
    yield
    session.query(ProfileDropdownOption).delete()
    session.commit()
    session.execute(
        text(
            "SELECT setval('profile_dropdown_option_id_seq', "
            "(SELECT COALESCE(MAX(id), 1) FROM profile_dropdown_option))"
        )
    )
    session.commit()


@pytest.fixture
def clean_test_users(session: Session) -> Generator:
    created_user_ids = []

    def _track(user_id: int):
        if user_id and user_id not in created_user_ids:
            created_user_ids.append(user_id)

    yield _track

    for uid in reversed(created_user_ids):
        profiles = (
            session.query(UserProfile)
            .filter(UserProfile.user_id == uid)
            .all()
        )
        for p in profiles:
            session.delete(p)
        u = session.query(User).filter(User.id == uid).first()
        if u:
            session.delete(u)
    session.commit()
    session.execute(
        text(
            "SELECT setval('user_id_seq', "
            "(SELECT COALESCE(MAX(id), 1) FROM \"user\"))"
        )
    )
    session.execute(
        text(
            "SELECT setval('user_profile_id_seq', "
            "(SELECT COALESCE(MAX(id), 1) FROM user_profile))"
        )
    )
    session.commit()


@pytest.fixture
def isolated_bu_and_commodity_state(session: Session) -> Generator:
    bu_snapshot = [
        (bu.id, bu.name, bu.is_active)
        for bu in session.query(BusinessUnit).all()
    ]
    comm_snapshot = [
        (c.id, c.commodity_category, c.name, c.is_active)
        for c in session.query(Commodity).all()
    ]
    yield
    bu_ids = {item[0] for item in bu_snapshot}
    for bu in session.query(BusinessUnit).all():
        if bu.id not in bu_ids:
            session.delete(bu)
    for bu_id, name, is_active in bu_snapshot:
        bu = session.query(BusinessUnit).filter(BusinessUnit.id == bu_id).first()
        if bu:
            bu.name = name
            bu.is_active = is_active

    comm_ids = {item[0] for item in comm_snapshot}
    for c in session.query(Commodity).all():
        if c.id not in comm_ids:
            session.delete(c)
    for cid, cat_id, name, is_active in comm_snapshot:
        c = session.query(Commodity).filter(Commodity.id == cid).first()
        if c:
            c.commodity_category = cat_id
            c.name = name
            c.is_active = is_active
    session.commit()


class TestProfileDropdownSeeder:
    def test_seed_profile_dropdowns_all_categories_and_soft_deactivate(
        self,
        session: Session,
        clean_profile_dropdown_options,
        tmp_path,
    ) -> None:
        from seeder.profile_dropdowns import seed_profile_dropdowns

        summary = seed_profile_dropdowns(
            session=session, regenerate_config=False
        )
        assert summary["added"] == 36
        assert summary["deactivated"] == 0

        regions = (
            session.query(ProfileDropdownOption)
            .filter(
                ProfileDropdownOption.category == "region",
                ProfileDropdownOption.is_active.is_(True),
            )
            .order_by(ProfileDropdownOption.order_index)
            .all()
        )
        assert len(regions) == 11
        assert regions[0].name == "Global"

        sectors = (
            session.query(ProfileDropdownOption)
            .filter(ProfileDropdownOption.category == "sector")
            .all()
        )
        assert len(sectors) == 8

        company_types = (
            session.query(ProfileDropdownOption)
            .filter(ProfileDropdownOption.category == "company_type")
            .all()
        )
        assert len(company_types) == 9

        job_roles = (
            session.query(ProfileDropdownOption)
            .filter(ProfileDropdownOption.category == "job_role")
            .all()
        )
        assert len(job_roles) == 8

        # Test UTF-8 BOM, auto order_index, dry-run, and soft-deactivation
        bom_csv = tmp_path / "profile_regions.csv"
        bom_csv.write_text(
            "\ufeffid,name\n1,Global\n2,Farmer's Region\n",
            encoding="utf-8",
        )
        dry_summary = seed_profile_dropdowns(
            session=session,
            csv_overrides={"region": str(bom_csv)},
            dry_run=True,
            regenerate_config=False,
        )
        assert dry_summary["deactivated"] >= 9
        # Dry-run must NOT persist deactivation
        still_active = (
            session.query(ProfileDropdownOption)
            .filter(
                ProfileDropdownOption.category == "region",
                ProfileDropdownOption.is_active.is_(True),
            )
            .count()
        )
        assert still_active == 11

        # Apply BOM CSV -> auto order_index & soft-deactivation
        seed_profile_dropdowns(
            session=session,
            csv_overrides={"region": str(bom_csv)},
            regenerate_config=False,
        )
        active_regions = (
            session.query(ProfileDropdownOption)
            .filter(
                ProfileDropdownOption.category == "region",
                ProfileDropdownOption.is_active.is_(True),
            )
            .order_by(ProfileDropdownOption.order_index)
            .all()
        )
        assert [r.name for r in active_regions] == [
            "Global",
            "Farmer's Region",
        ]
        assert [r.order_index for r in active_regions] == [1, 2]

    def test_seed_profile_dropdowns_rejects_semicolon_delimiter(
        self,
        session: Session,
        clean_profile_dropdown_options,
        tmp_path,
    ) -> None:
        from seeder.profile_dropdowns import seed_profile_dropdowns

        bad_csv = tmp_path / "bad_regions.csv"
        bad_csv.write_text("id;name;order_index\n1;Global;1\n", encoding="utf-8")
        with pytest.raises(ValueError, match="Missing required column"):
            seed_profile_dropdowns(
                session=session,
                csv_overrides={"region": str(bad_csv)},
                regenerate_config=False,
            )


class TestSharedBusinessUnitAndCommoditySeeders:
    def test_seeder_business_unit_with_is_active_and_dry_run(
        self,
        session: Session,
        isolated_bu_and_commodity_state,
    ) -> None:
        from seeder.business_unit import seeder_business_unit

        # Ensure pre-dry-run state has id=23 absent and id=1 active (if present)
        bu_23 = session.query(BusinessUnit).filter(BusinessUnit.id == 23).first()
        if bu_23:
            session.delete(bu_23)
        bu_1 = session.query(BusinessUnit).filter(BusinessUnit.id == 1).first()
        if bu_1:
            bu_1.is_active = True
        session.commit()

        dry_summary = seeder_business_unit(
            session=session, dry_run=True, regenerate_config=False
        )
        assert dry_summary["added"] >= 1
        assert (
            session.query(BusinessUnit).filter(BusinessUnit.id == 23).first()
            is None
        )

        seeder_business_unit(session=session, regenerate_config=False)
        inactive_count = (
            session.query(BusinessUnit)
            .filter(BusinessUnit.is_active.is_(False))
            .count()
        )
        active_bus = (
            session.query(BusinessUnit)
            .filter(BusinessUnit.is_active.is_(True))
            .order_by(BusinessUnit.id)
            .all()
        )
        assert inactive_count == 8
        assert len(active_bus) == 15
        assert active_bus[0].name == "Africa Food System Transformation"

    def test_seeder_commodity_with_is_active_and_dry_run(
        self,
        session: Session,
        isolated_bu_and_commodity_state,
    ) -> None:
        from seeder.commodity import seeder_commodity

        # Ensure pre-dry-run state has id=1082 absent, 1012 old name, 1035 active
        comm_1082 = (
            session.query(Commodity).filter(Commodity.id == 1082).first()
        )
        if comm_1082:
            session.delete(comm_1082)
        comm_1012 = (
            session.query(Commodity).filter(Commodity.id == 1012).first()
        )
        if comm_1012:
            comm_1012.name = "Pepper"
        comm_1035 = (
            session.query(Commodity).filter(Commodity.id == 1035).first()
        )
        if comm_1035:
            comm_1035.is_active = True
        session.commit()

        dry_summary = seeder_commodity(
            session=session, dry_run=True, regenerate_config=False
        )
        assert dry_summary["added"] >= 1
        assert (
            session.query(Commodity).filter(Commodity.id == 1082).first()
            is None
        )

        seeder_commodity(session=session, regenerate_config=False)
        inactive_names = {
            c.name
            for c in session.query(Commodity)
            .filter(Commodity.is_active.is_(False))
            .all()
        }
        assert inactive_names == {"Vegetables", "Nuts", "Corn", "Fruit trees"}

        active_count = (
            session.query(Commodity)
            .filter(Commodity.is_active.is_(True))
            .count()
        )
        assert active_count >= 79
        renamed = (
            session.query(Commodity).filter(Commodity.id == 1012).first()
        )
        assert renamed is not None
        assert renamed.name == "Bell pepper / capsicum"
        groundnut = (
            session.query(Commodity).filter(Commodity.id == 1063).first()
        )
        assert groundnut is not None
        assert groundnut.name == "Groundnut / peanut"


class TestMasterConfigSerialization:
    def test_get_profile_dropdown_master_db_and_csv_fallback(
        self,
        session: Session,
        clean_profile_dropdown_options,
    ) -> None:
        from core.config import build_master_config_dict, get_profile_dropdown_master

        # Unseeded DB -> falls back to CSV
        fallback_master = get_profile_dropdown_master(session)
        assert len(fallback_master["profile_regions"]) == 11
        assert len(fallback_master["profile_sectors"]) == 8
        assert len(fallback_master["profile_company_types"]) == 9
        assert len(fallback_master["profile_job_roles"]) == 8

        # DB row with apostrophe + inactive row
        session.add(
            ProfileDropdownOption(
                category="region",
                csv_id=99,
                name="Farmer's Co-op Region",
                order_index=1,
                is_active=True,
            )
        )
        session.add(
            ProfileDropdownOption(
                category="region",
                csv_id=100,
                name="Inactive Region",
                order_index=2,
                is_active=False,
            )
        )
        session.commit()

        db_master = get_profile_dropdown_master(session)
        assert db_master["profile_regions"] == ["Farmer's Co-op Region"]

        full_dict = build_master_config_dict(session)
        serialized = json.dumps(full_dict)
        parsed = json.loads(serialized)
        assert parsed["profile_regions"] == ["Farmer's Co-op Region"]
        assert "business_units" in parsed
        assert "commodity_categories" in parsed


class TestExtendedProfileAndIdhGuard:
    @pytest.mark.asyncio
    async def test_register_academy_extended_fields_and_idh_guard(
        self,
        app: FastAPI,
        session: Session,
        client: AsyncClient,
        clean_test_users,
    ) -> None:
        # 1. External email tries to submit idh_business_unit -> stripped to None
        ext_payload = {
            "first_name": "External",
            "last_name": "Learner",
            "email": "external.profile1038@coop.org",
            "password": "StrongPassword123!",
            "company_name": "Coop Org",
            "company_type": "NGO",
            "sector": "Agriculture",
            "region_name": "West Africa",
            "countries": ["Ghana", " Ghana ", "Cote d'Ivoire"],
            "job_role": "Sustainability / Impact",
            "idh_business_unit": "Cocoa",
            "commodities": ["Cocoa", "Coffee"],
        }
        res_ext = await client.post(
            app.url_path_for("user:register_academy"),
            json=ext_payload,
        )
        assert res_ext.status_code == 201
        ext_user = (
            session.query(User)
            .filter(User.email == "external.profile1038@coop.org")
            .first()
        )
        assert ext_user is not None
        clean_test_users(ext_user.id)
        assert ext_user.profile.countries == ["Ghana", "Cote d'Ivoire"]
        assert ext_user.profile.job_role == "Sustainability / Impact"
        assert ext_user.profile.idh_business_unit is None

        # 2. IDH email keeps idh_business_unit
        idh_payload = {
            **ext_payload,
            "email": "staff.profile1038@idhtrade.org",
            "idh_business_unit": "Cocoa",
        }
        res_idh = await client.post(
            app.url_path_for("user:register_academy"),
            json=idh_payload,
        )
        assert res_idh.status_code == 201
        idh_user = (
            session.query(User)
            .filter(User.email == "staff.profile1038@idhtrade.org")
            .first()
        )
        assert idh_user is not None
        clean_test_users(idh_user.id)
        assert idh_user.profile.idh_business_unit == "Cocoa"

    @pytest.mark.asyncio
    async def test_put_academy_profile_and_admin_get_user_academy_company(
        self,
        app: FastAPI,
        session: Session,
        client: AsyncClient,
        clean_test_users,
    ) -> None:
        org = default_organisation(session=session, name="IDH")
        ext_user = User(
            fullname="Ext User",
            email="ext.put1038@example.org",
            password=get_password_hash("StrongPassword123!"),
            organisation=org.id,
            role=UserRole.user,
            is_active=1,
            tools=[ToolType.academy.value],
        )
        ext_user.user_type = UserType.external_regular
        admin_user = User(
            fullname="Admin User",
            email="admin.get1038@idhtrade.org",
            password=get_password_hash("StrongPassword123!"),
            organisation=org.id,
            role=UserRole.super_admin,
            is_active=1,
            tools=[ToolType.academy.value, ToolType.idc.value],
        )
        admin_user.user_type = UserType.internal
        session.add(ext_user)
        session.add(admin_user)
        session.commit()
        session.refresh(ext_user)
        session.refresh(admin_user)
        clean_test_users(ext_user.id)
        clean_test_users(admin_user.id)

        # External user updates profile -> idh_business_unit rejected/cleared
        ext_token = generate_user_token(ext_user)
        res_put = await client.put(
            app.url_path_for("academy:update_profile"),
            headers={"Authorization": f"Bearer {ext_token}"},
            json={
                "company_name": "Self Reported Coop",
                "countries": ["Kenya", "Kenya"],
                "job_role": "Finance",
                "idh_business_unit": "LABS",
            },
        )
        assert res_put.status_code == 200
        body = res_put.json()
        assert body["countries"] == ["Kenya"]
        assert body["job_role"] == "Finance"
        assert body["idh_business_unit"] is None

        # Admin GET /user/{id} returns academy_company
        admin_token = generate_user_token(admin_user)
        res_detail = await client.get(
            f"/user/{ext_user.id}",
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert res_detail.status_code == 200
        assert res_detail.json()["academy_company"] == "Self Reported Coop"

    @pytest.mark.asyncio
    async def test_complete_invitation_extended_fields_and_idh_guard(
        self,
        app: FastAPI,
        session: Session,
        client: AsyncClient,
        clean_test_users,
    ) -> None:
        org = default_organisation(session=session, name="IDH")
        ext_invitee = User(
            fullname="Ext Invitee",
            email="ext.invite1038@coop.org",
            password=get_password_hash("TempPassword123!"),
            organisation=org.id,
            role=UserRole.user,
            is_active=0,
            invitation_id="invite_ext_token_1038",
            tools=[ToolType.idc.value, ToolType.academy.value],
        )
        ext_invitee.user_type = UserType.external_regular
        int_invitee = User(
            fullname="Internal Invitee",
            email="staff.invite1038@idhtrade.org",
            password=get_password_hash("TempPassword123!"),
            organisation=org.id,
            role=UserRole.user,
            is_active=0,
            invitation_id="invite_int_token_1038",
            tools=[ToolType.idc.value, ToolType.academy.value],
        )
        int_invitee.user_type = UserType.internal
        session.add(ext_invitee)
        session.add(int_invitee)
        session.commit()
        session.refresh(ext_invitee)
        session.refresh(int_invitee)
        clean_test_users(ext_invitee.id)
        clean_test_users(int_invitee.id)

        # GET invitation returns email and user_type
        res_get = await client.get("/user/invitation/invite_ext_token_1038")
        assert res_get.status_code == 200
        assert res_get.json()["email"] == "ext.invite1038@coop.org"
        assert res_get.json()["user_type"] == "external_regular"

        # External invitee submits idh_business_unit -> stripped server-side
        res_ext = await client.post(
            "/user/complete-invitation/invite_ext_token_1038",
            json={
                "first_name": "Ext",
                "last_name": "Invitee",
                "password": "StrongPassword123!",
                "company_name": "Coop Partner",
                "sector": "Agriculture",
                "region_name": "East Africa",
                "countries": ["Kenya", "Kenya"],
                "job_role": "Research",
                "idh_business_unit": "Cocoa",
                "commodities": ["Coffee"],
            },
        )
        assert res_ext.status_code == 200
        session.expire_all()
        ext_db = session.query(User).filter(User.id == ext_invitee.id).first()
        assert ext_db.profile.countries == ["Kenya"]
        assert ext_db.profile.job_role == "Research"
        assert ext_db.profile.idh_business_unit is None

        # Internal invitee keeps idh_business_unit
        res_int = await client.post(
            "/user/complete-invitation/invite_int_token_1038",
            json={
                "first_name": "Internal",
                "last_name": "Invitee",
                "password": "StrongPassword123!",
                "company_name": "IDH",
                "sector": "Agriculture",
                "region_name": "Europe",
                "countries": ["Netherlands"],
                "job_role": "Programme / Project management",
                "idh_business_unit": "Cocoa",
                "commodities": ["Cocoa"],
            },
        )
        assert res_int.status_code == 200
        session.expire_all()
        int_db = session.query(User).filter(User.id == int_invitee.id).first()
        assert int_db.profile.countries == ["Netherlands"]
        assert int_db.profile.job_role == "Programme / Project management"
        assert int_db.profile.idh_business_unit == "Cocoa"

    def test_is_idh_organisation_and_hybrid_staff_helper(self) -> None:
        assert is_idh_organisation("IDH") is True
        assert is_idh_organisation("  idh ") is True
        assert is_idh_organisation("Idh") is True
        assert is_idh_organisation("Siddharth Farms") is False
        assert is_idh_organisation("IDH Partner") is False
        assert is_idh_organisation("IDH Grantee") is False
        assert is_idh_organisation("Olam") is False
        assert is_idh_organisation(None) is False
        assert is_idh_organisation("") is False

        assert is_idh_staff("ext@coop.org", UserType.external_regular, "IDH") is True
        assert (
            is_idh_staff("ext@coop.org", UserType.external_regular, " idh ")
            is True
        )
        assert (
            is_idh_staff("ext@coop.org", UserType.external_regular, "IDH Partner")
            is False
        )
        assert is_idh_staff("staff@idhtrade.org", None, "Olam") is True
        assert is_idh_staff("ext@coop.org", UserType.internal, "Olam") is True

    @pytest.mark.asyncio
    async def test_register_and_profile_idh_organisation_unlocks_business_unit(
        self,
        app: FastAPI,
        session: Session,
        client: AsyncClient,
        clean_test_users,
    ) -> None:
        # 1. External email + company_name="IDH" retains idh_business_unit
        idh_org_payload = {
            "first_name": "Org",
            "last_name": "Match",
            "email": "ext.idh.org1038@gmail.com",
            "password": "StrongPassword123!",
            "company_name": " idh ",
            "company_type": "NGO",
            "sector": "Agriculture",
            "region_name": "Europe",
            "countries": ["Netherlands"],
            "job_role": "Research",
            "idh_business_unit": "Cocoa",
            "commodities": ["Cocoa"],
        }
        res_reg = await client.post(
            app.url_path_for("user:register_academy"),
            json=idh_org_payload,
        )
        assert res_reg.status_code == 201
        reg_user = (
            session.query(User)
            .filter(User.email == "ext.idh.org1038@gmail.com")
            .first()
        )
        assert reg_user is not None
        clean_test_users(reg_user.id)
        assert reg_user.profile.company_name == "idh"
        assert reg_user.profile.idh_business_unit == "Cocoa"
        # Must never elevate user_type to internal
        assert reg_user.user_type != UserType.internal

        # 2. External email + company_name="IDH Partner" must strip idh_business_unit
        partner_payload = {
            **idh_org_payload,
            "email": "ext.partner1038@gmail.com",
            "company_name": "IDH Partner",
        }
        res_partner = await client.post(
            app.url_path_for("user:register_academy"),
            json=partner_payload,
        )
        assert res_partner.status_code == 201
        partner_user = (
            session.query(User)
            .filter(User.email == "ext.partner1038@gmail.com")
            .first()
        )
        assert partner_user is not None
        clean_test_users(partner_user.id)
        assert partner_user.profile.idh_business_unit is None

        # 3. PUT /academy/profile: sets on "IDH", preserves on partial update,
        #    and clears when company_name changes to "Olam"
        partner_user.is_active = 1
        session.commit()
        token = generate_user_token(partner_user)
        res_set = await client.put(
            app.url_path_for("academy:update_profile"),
            headers={"Authorization": f"Bearer {token}"},
            json={"company_name": "IDH", "idh_business_unit": "LABS"},
        )
        assert res_set.status_code == 200
        assert res_set.json()["idh_business_unit"] == "LABS"

        res_partial = await client.put(
            app.url_path_for("academy:update_profile"),
            headers={"Authorization": f"Bearer {token}"},
            json={"job_role": "Finance"},
        )
        assert res_partial.status_code == 200
        assert res_partial.json()["idh_business_unit"] == "LABS"

        res_clear = await client.put(
            app.url_path_for("academy:update_profile"),
            headers={"Authorization": f"Bearer {token}"},
            json={"company_name": "Olam", "idh_business_unit": "LABS"},
        )
        assert res_clear.status_code == 200
        assert res_clear.json()["idh_business_unit"] is None

    @pytest.mark.asyncio
    async def test_complete_invitation_idh_organisation_unlocks_business_unit(
        self,
        app: FastAPI,
        session: Session,
        client: AsyncClient,
        clean_test_users,
    ) -> None:
        org = default_organisation(session=session, name="IDH")
        ext_invitee = User(
            fullname="Ext Invitee IDH",
            email="ext.invite.idh1038@gmail.com",
            password=get_password_hash("TempPassword123!"),
            organisation=org.id,
            role=UserRole.user,
            is_active=0,
            invitation_id="invite_idh_org_token_1038",
            tools=[ToolType.idc.value, ToolType.academy.value],
        )
        ext_invitee.user_type = UserType.external_regular
        session.add(ext_invitee)
        session.commit()
        session.refresh(ext_invitee)
        clean_test_users(ext_invitee.id)

        res = await client.post(
            "/user/complete-invitation/invite_idh_org_token_1038",
            json={
                "first_name": "Ext",
                "last_name": "IDH",
                "password": "StrongPassword123!",
                "company_name": "IDH",
                "sector": "Agriculture",
                "region_name": "Europe",
                "countries": ["Netherlands"],
                "job_role": "Research",
                "idh_business_unit": "Cocoa",
                "commodities": ["Cocoa"],
            },
        )
        assert res.status_code == 200
        session.expire_all()
        db_user = session.query(User).filter(User.id == ext_invitee.id).first()
        assert db_user.profile.idh_business_unit == "Cocoa"
