import argparse
import os
import sys
from typing import Any, Dict, Iterable, List, Optional

import pandas as pd
from sqlalchemy.orm import Session

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MASTER_DIR = os.path.join(BASE_DIR, "source", "master")
if BASE_DIR not in sys.path:
    sys.path.append(BASE_DIR)

from core.config import generate_config_file  # noqa: E402
from db.connection import Base, SessionLocal, engine  # noqa: E402
from models.profile_dropdown_option import ProfileDropdownOption  # noqa: E402

PROFILE_DROPDOWN_FILES: Dict[str, str] = {
    "region": "profile_regions.csv",
    "sector": "profile_sectors.csv",
    "company_type": "profile_company_types.csv",
    "job_role": "profile_job_roles.csv",
}


def parse_bool(value: Any, default: bool = True) -> bool:
    """Parse boolean values from CSV cells safely."""
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return default
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return bool(int(value))
    normalized = str(value).strip().lower()
    if normalized in ("", "nan", "none"):
        return default
    if normalized in ("true", "1", "yes", "y"):
        return True
    if normalized in ("false", "0", "no", "n"):
        return False
    raise ValueError(f"Invalid boolean value '{value}' in CSV is_active column.")


def read_master_csv(
    file_path: str, required_columns: Iterable[str]
) -> pd.DataFrame:
    """Read comma-separated UTF-8 master CSV (tolerating Excel BOM)."""
    df = pd.read_csv(file_path, encoding="utf-8-sig")
    df.columns = [str(col).strip() for col in df.columns]
    missing = [col for col in required_columns if col not in df.columns]
    if missing:
        raise ValueError(
            f"Missing required column(s) {missing} in {file_path}. "
            "Ensure the file is saved as comma-separated (,) UTF-8."
        )
    return df


def read_profile_category_csv(file_path: str) -> List[Dict[str, Any]]:
    """Parse and validate a single profile_*.csv file."""
    df = read_master_csv(file_path, required_columns=("id", "name"))
    seen_ids = set()
    seen_names = set()
    rows: List[Dict[str, Any]] = []

    for row_idx, row in df.iterrows():
        raw_name = row["name"]
        if pd.isna(raw_name) or not str(raw_name).strip():
            continue
        name = str(raw_name).strip()
        if pd.isna(row["id"]):
            raise ValueError(
                f"Missing 'id' on row {row_idx + 2} of {file_path}."
            )
        csv_id = int(row["id"])
        if csv_id in seen_ids:
            raise ValueError(
                f"Duplicate id '{csv_id}' in {file_path}."
            )
        if name.lower() in seen_names:
            raise ValueError(
                f"Duplicate name '{name}' in {file_path}."
            )
        seen_ids.add(csv_id)
        seen_names.add(name.lower())

        raw_order = row["order_index"] if "order_index" in df.columns else None
        if raw_order is None or pd.isna(raw_order) or not str(raw_order).strip():
            order_index = len(rows) + 1
        else:
            order_index = int(raw_order)

        raw_active = row["is_active"] if "is_active" in df.columns else None
        is_active = parse_bool(raw_active, default=True)

        rows.append(
            {
                "csv_id": csv_id,
                "name": name,
                "order_index": order_index,
                "is_active": is_active,
            }
        )
    return rows


def print_seed_breakdown(
    details: Dict[str, List[str]],
    indent: str = "  ",
) -> None:
    """Print itemized added, updated, and deactivated records."""
    prefixes = (("added", "+"), ("updated", "~"), ("deactivated", "-"))
    for key, symbol in prefixes:
        items = details.get(key) or []
        if items:
            print(f"{indent}{symbol} {key} ({len(items)}): {', '.join(items)}")


def seed_profile_dropdowns(
    session: Session,
    csv_overrides: Optional[Dict[str, str]] = None,
    dry_run: bool = False,
    regenerate_config: bool = True,
) -> Dict[str, int]:
    """Upsert profile dropdown options and soft-deactivate removed entries."""
    summary = {"added": 0, "updated": 0, "deactivated": 0}
    category_reports: List[Dict[str, Any]] = []
    overrides = csv_overrides or {}

    for category, filename in PROFILE_DROPDOWN_FILES.items():
        file_path = overrides.get(category) or os.path.join(
            MASTER_DIR, filename
        )
        if not os.path.exists(file_path):
            raise FileNotFoundError(
                f"Profile dropdown CSV not found: {file_path}"
            )

        parsed_rows = read_profile_category_csv(file_path)
        existing_rows = (
            session.query(ProfileDropdownOption)
            .filter(ProfileDropdownOption.category == category)
            .all()
        )
        by_csv_id = {opt.csv_id: opt for opt in existing_rows}
        seen_csv_ids = set()
        cat_summary = {"added": 0, "updated": 0, "deactivated": 0}
        cat_details: Dict[str, List[str]] = {
            "added": [],
            "updated": [],
            "deactivated": [],
        }

        for item in parsed_rows:
            csv_id = item["csv_id"]
            seen_csv_ids.add(csv_id)
            opt = by_csv_id.get(csv_id)
            if opt:
                prev_name = opt.name
                prev_active = opt.is_active
                changed = (
                    opt.name != item["name"]
                    or opt.order_index != item["order_index"]
                    or opt.is_active != item["is_active"]
                )
                opt.name = item["name"]
                opt.order_index = item["order_index"]
                opt.is_active = item["is_active"]
                if prev_active and not item["is_active"]:
                    summary["deactivated"] += 1
                    cat_summary["deactivated"] += 1
                    cat_details["deactivated"].append(
                        f"{csv_id}:{item['name']}"
                    )
                elif changed:
                    summary["updated"] += 1
                    cat_summary["updated"] += 1
                    label = (
                        f"{csv_id}:{prev_name} -> {item['name']}"
                        if prev_name != item["name"]
                        else f"{csv_id}:{item['name']}"
                    )
                    cat_details["updated"].append(label)
            else:
                session.add(
                    ProfileDropdownOption(
                        category=category,
                        csv_id=csv_id,
                        name=item["name"],
                        order_index=item["order_index"],
                        is_active=item["is_active"],
                    )
                )
                summary["added"] += 1
                cat_summary["added"] += 1
                cat_details["added"].append(f"{csv_id}:{item['name']}")

        for existing in existing_rows:
            if existing.csv_id not in seen_csv_ids and existing.is_active:
                existing.is_active = False
                summary["deactivated"] += 1
                cat_summary["deactivated"] += 1
                cat_details["deactivated"].append(
                    f"{existing.csv_id}:{existing.name}"
                )

        category_reports.append(
            {
                "category": category,
                "filename": os.path.basename(file_path),
                "summary": cat_summary,
                "details": cat_details,
            }
        )

    if dry_run:
        session.rollback()
        print(f"[DRY-RUN] Profile Dropdowns summary: {summary}")
        for report in category_reports:
            print(
                f"  - {report['category']} ({report['filename']}): "
                f"{report['summary']}"
            )
            print_seed_breakdown(report["details"], indent="    ")
        return summary

    session.commit()
    print(f"[DATABASE UPDATED]: Profile Dropdowns {summary}")
    for report in category_reports:
        print(
            f"  - {report['category']} ({report['filename']}): "
            f"{report['summary']}"
        )
        print_seed_breakdown(report["details"], indent="    ")
    if regenerate_config:
        generate_config_file()
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Profile Dropdowns Seeder")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Validate CSVs and preview changes without committing.",
    )
    args, _ = parser.parse_known_args()

    Base.metadata.create_all(bind=engine)
    db_session = SessionLocal()
    try:
        seed_profile_dropdowns(session=db_session, dry_run=args.dry_run)
    finally:
        db_session.close()
