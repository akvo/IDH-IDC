import json
import logging
import pandas as pd

from fastapi import FastAPI, Request, Response
from fastapi.staticfiles import StaticFiles
from middleware import decode_token
from fastapi.responses import FileResponse

from routes.user import user_route
from routes.tag import tag_route
from routes.case import case_route
from routes.question import question_route
from routes.segment import segment_route
from routes.segment_answer import segment_answer_route
from routes.organisation import organisation_route
from routes.region import region_route
from routes.living_income_benchmark import lib_route
from routes.cpi import cpi_route
from routes.visualization import visualization_route
from routes.reference_data import reference_data_routes
from routes.company import company_route
from routes.map import map_route
from routes.optimization import optimization_route
from routes.procurement_library.assessment_question import (
    assessment_question_route,
)
from routes.procurement_library.practice import practice_route
from routes.procurement_library.procurement_process import (
    procurement_process_route,
)
from routes.procurement_library_v2.practice import pl_practice_router_v2
from routes.procurement_library_v2.category import pl_cat_router_v2
from routes.case_import import case_import_route
from routes.academy import (
    academy_course_router,
    academy_profile_router,
    academy_resource_router,
    academy_settings_router,
)
from routes.admin_academy_stats import admin_academy_stats_router

import os
from jsmin import jsmin
from db.connection import SessionLocal

from models.business_unit import BusinessUnit
from models.commodity_category import CommodityCategory
from models.currency import Currency
from models.country import Country
from models.profile_dropdown_option import ProfileDropdownOption


# Configure logging
logging.basicConfig(
    filename="app.log",
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",  # Date format
)


BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MASTER_DIR = BASE_DIR + "/source/master/"

JS_FILE = "./config.min.js"

PROFILE_DROPDOWN_CONFIG_MAP = {
    "region": ("profile_regions", "profile_regions.csv"),
    "sector": ("profile_sectors", "profile_sectors.csv"),
    "company_type": ("profile_company_types", "profile_company_types.csv"),
    "job_role": ("profile_job_roles", "profile_job_roles.csv"),
}


def _read_profile_dropdown_csv_fallback(filename: str) -> list:
    file_path = os.path.join(MASTER_DIR, filename)
    if not os.path.exists(file_path):
        return []
    df = pd.read_csv(file_path, encoding="utf-8-sig")
    df.columns = [str(col).strip() for col in df.columns]
    if "name" not in df.columns:
        return []
    if "order_index" in df.columns:
        df = df.sort_values(by=["order_index", "id"], kind="mergesort")
    items = []
    for _, row in df.iterrows():
        raw_active = row["is_active"] if "is_active" in df.columns else True
        if pd.notna(raw_active) and str(raw_active).strip().lower() in (
            "false",
            "0",
            "no",
            "n",
        ):
            continue
        raw_name = row["name"]
        if pd.notna(raw_name) and str(raw_name).strip():
            items.append(str(raw_name).strip())
    return items


def get_profile_dropdown_master(session) -> dict:
    """Return active profile dropdown lists ordered by order_index, id."""
    result = {}
    for category, (master_key, csv_name) in PROFILE_DROPDOWN_CONFIG_MAP.items():
        has_any_rows = (
            session.query(ProfileDropdownOption.id)
            .filter(ProfileDropdownOption.category == category)
            .first()
            is not None
        )
        if has_any_rows:
            rows = (
                session.query(ProfileDropdownOption)
                .filter(
                    ProfileDropdownOption.category == category,
                    ProfileDropdownOption.is_active.is_(True),
                )
                .order_by(
                    ProfileDropdownOption.order_index.asc(),
                    ProfileDropdownOption.id.asc(),
                )
                .all()
            )
            result[master_key] = [row.name for row in rows]
        else:
            result[master_key] = _read_profile_dropdown_csv_fallback(csv_name)
    return result


def build_master_config_dict(session) -> dict:
    """Build window.master payload dictionary."""
    business_units = (
        session.query(BusinessUnit).order_by(BusinessUnit.id.asc()).all()
        or []
    )
    session.flush()
    business_units_payload = (
        [bu.serialize_with_active for bu in business_units]
        if business_units
        else []
    )
    commodity_categories = session.query(CommodityCategory).all() or []
    session.flush()
    commodity_categories_payload = (
        [cc.serialize_with_commodities_active for cc in commodity_categories]
        if commodity_categories
        else []
    )
    currencies = (
        session.query(Currency.abbreviation, Currency.country).distinct() or []
    )
    session.flush()
    currencies_payload = (
        [{"value": c[0], "label": c[0], "country": c[1]} for c in currencies]
        if currencies
        else []
    )
    countries = (
        session.query(Country).filter(Country.parent.is_(None)).all()
        or []  # noqa
    )
    session.flush()
    countries_payload = (
        [c.to_dropdown for c in countries] if countries else []
    )
    return {
        "business_units": business_units_payload,
        "commodity_categories": commodity_categories_payload,
        "currencies": currencies_payload,
        "countries": countries_payload,
        **get_profile_dropdown_master(session),
    }


def generate_config_file() -> None:
    if os.environ.get("TESTING"):
        print("[TESTING] No config should be generated")
        return None

    print("[START] Generating config")
    session = SessionLocal()
    try:
        env_js = "var __ENV__={"
        env_js += 'client_id:"{}"'.format(os.environ["CLIENT_ID"])
        env_js += ', client_secret:"{}"'.format(os.environ["CLIENT_SECRET"])
        env_js += "};"
        topojson = "var topojson={};".format(
            open(f"{MASTER_DIR}/world_map.geojson").read()
        )
        min_js = jsmin("".join([env_js, topojson, ""]))
        master_payload = build_master_config_dict(session)
        min_js += "var master={};".format(
            json.dumps(master_payload, ensure_ascii=False)
        )
        with open(JS_FILE, "w", encoding="utf-8") as jsfile:
            jsfile.write(min_js)
        print("[DONE] Config generated")
    finally:
        session.close()


app = FastAPI(
    root_path="/api",
    title="IDH-IDC",
    description="Auth Client ID: 99w2F1wVLZq8GqJwZph1kE42GuAZFvlF",
    version="1.0.0",
    contact={
        "name": "Akvo",
        "url": "https://akvo.org",
        "email": "dev@akvo.org",
    },
    license_info={
        "name": "AGPL3",
        "url": "https://www.gnu.org/licenses/agpl-3.0.en.html",
    },
)


# Routes register
app.include_router(organisation_route)
app.include_router(company_route)
app.include_router(user_route)
app.include_router(case_route)
app.include_router(case_import_route)
app.include_router(question_route)
app.include_router(segment_route)
app.include_router(segment_answer_route)
app.include_router(tag_route)
app.include_router(region_route)
app.include_router(lib_route)
app.include_router(cpi_route)
app.include_router(visualization_route)
app.include_router(reference_data_routes)
app.include_router(map_route)
app.include_router(optimization_route)
app.include_router(assessment_question_route)
app.include_router(practice_route)
app.include_router(procurement_process_route)
app.include_router(pl_cat_router_v2)
app.include_router(pl_practice_router_v2)
app.include_router(academy_course_router)
app.include_router(academy_profile_router)
app.include_router(academy_resource_router)
app.include_router(academy_settings_router)
app.include_router(admin_academy_stats_router)

EMAIL_ICONS_DIR = os.path.join(BASE_DIR, "assets", "email-icons")
if os.path.isdir(EMAIL_ICONS_DIR):
    app.mount(
        "/email-icons",
        StaticFiles(directory=EMAIL_ICONS_DIR),
        name="email-icons",
    )


@app.get("/", tags=["Dev"])
def read_main():
    return "OK"


@app.get("/health-check", tags=["Dev"])
def health_check():
    return "OK"


@app.get(
    "/config.js",
    response_class=FileResponse,
    tags=["Config"],
    name="config.js",
    description="static javascript config",
)
async def main(res: Response):
    res.headers["Content-Type"] = "application/x-javascript; charset=utf-8"
    res.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
    return JS_FILE


@app.middleware("http")
async def route_middleware(request: Request, call_next):
    auth = request.headers.get("Authorization")
    if auth:
        auth = decode_token(auth.replace("Bearer ", ""))
        request.state.authenticated = auth
    response = await call_next(request)
    return response
