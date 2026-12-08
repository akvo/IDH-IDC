import argparse
import os
import sys
from typing import Dict, List

from sqlalchemy.orm import Session

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MASTER_DIR = BASE_DIR + "/source/master/"
if BASE_DIR not in sys.path:
    sys.path.append(BASE_DIR)

from core.config import generate_config_file  # noqa: E402
from db.connection import Base, engine, SessionLocal  # noqa: E402
from models.business_unit import BusinessUnit  # noqa: E402
from seeder.profile_dropdowns import (  # noqa: E402
    parse_bool,
    print_seed_breakdown,
    read_master_csv,
)


def seeder_business_unit(
    session: Session,
    dry_run: bool = False,
    regenerate_config: bool = True,
) -> Dict[str, int]:
    """Upsert business units from business_unit.csv with is_active flag."""
    business_unit = read_master_csv(
        MASTER_DIR + "business_unit.csv", required_columns=("id", "name")
    )
    summary = {"added": 0, "updated": 0, "deactivated": 0}
    details: Dict[str, List[str]] = {
        "added": [],
        "updated": [],
        "deactivated": [],
    }
    has_active_col = "is_active" in business_unit.columns

    for _, row in business_unit.iterrows():
        bu_id = int(row["id"])
        name = str(row["name"]).strip()
        is_active = (
            parse_bool(row["is_active"], default=True)
            if has_active_col
            else True
        )
        bu = session.query(BusinessUnit).filter(BusinessUnit.id == bu_id).first()
        if bu:
            prev_name = bu.name
            changed = bu.name != name or bu.is_active != is_active
            if bu.is_active and not is_active:
                summary["deactivated"] += 1
                details["deactivated"].append(f"{bu_id}:{name}")
            elif changed:
                summary["updated"] += 1
                label = (
                    f"{bu_id}:{prev_name} -> {name}"
                    if prev_name != name
                    else f"{bu_id}:{name}"
                )
                details["updated"].append(label)
            bu.name = name
            bu.is_active = is_active
        else:
            bu = BusinessUnit(id=bu_id, name=name, is_active=is_active)
            session.add(bu)
            summary["added"] += 1
            details["added"].append(f"{bu_id}:{name}")

    if dry_run:
        session.rollback()
        print(f"[DRY-RUN] Business Unit summary: {summary}")
        print_seed_breakdown(details)
        return summary

    session.commit()
    print(f"[DATABASE UPDATED]: Business Unit {summary}")
    print_seed_breakdown(details)
    if regenerate_config:
        generate_config_file()
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Business Unit Seeder")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Validate CSV and preview changes without committing.",
    )
    args, _ = parser.parse_known_args()

    Base.metadata.create_all(bind=engine)
    db_session = SessionLocal()
    try:
        seeder_business_unit(session=db_session, dry_run=args.dry_run)
    finally:
        db_session.close()
