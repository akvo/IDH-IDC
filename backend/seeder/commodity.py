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
from models.commodity import Commodity  # noqa: E402
from models.commodity_category import CommodityCategory  # noqa: E402
from seeder.profile_dropdowns import (  # noqa: E402
    parse_bool,
    print_seed_breakdown,
    read_master_csv,
)


def seeder_commodity(
    session: Session,
    dry_run: bool = False,
    regenerate_config: bool = True,
) -> Dict[str, int]:
    """Upsert commodity categories and commodities with is_active flag."""
    commodities_df = read_master_csv(
        MASTER_DIR + "commodities.csv",
        required_columns=("id", "group_id", "name", "group_name"),
    )
    summary = {"added": 0, "updated": 0, "deactivated": 0}
    details: Dict[str, List[str]] = {
        "added": [],
        "updated": [],
        "deactivated": [],
    }
    has_active_col = "is_active" in commodities_df.columns

    commodity_category = (
        commodities_df[["group_id", "group_name"]]
        .rename(columns={"group_id": "id", "group_name": "name"})
        .drop_duplicates(subset="id")
        .reset_index(drop=True)
    )
    for _, row in commodity_category.iterrows():
        cat_id = int(row["id"])
        cat_name = str(row["name"]).strip()
        category = (
            session.query(CommodityCategory)
            .filter(CommodityCategory.id == cat_id)
            .first()
        )
        if category:
            category.name = cat_name
        else:
            session.add(CommodityCategory(id=cat_id, name=cat_name))

    if not dry_run:
        session.flush()

    for _, row in commodities_df.iterrows():
        comm_id = int(row["id"])
        cat_id = int(row["group_id"])
        name = str(row["name"]).strip()
        is_active = (
            parse_bool(row["is_active"], default=True)
            if has_active_col
            else True
        )
        commodity = (
            session.query(Commodity).filter(Commodity.id == comm_id).first()
        )
        if commodity:
            prev_name = commodity.name
            changed = (
                commodity.commodity_category != cat_id
                or commodity.name != name
                or commodity.is_active != is_active
            )
            if commodity.is_active and not is_active:
                summary["deactivated"] += 1
                details["deactivated"].append(f"{comm_id}:{name}")
            elif changed:
                summary["updated"] += 1
                label = (
                    f"{comm_id}:{prev_name} -> {name}"
                    if prev_name != name
                    else f"{comm_id}:{name}"
                )
                details["updated"].append(label)
            commodity.commodity_category = cat_id
            commodity.name = name
            commodity.is_active = is_active
        else:
            session.add(
                Commodity(
                    id=comm_id,
                    commodity_category=cat_id,
                    name=name,
                    is_active=is_active,
                )
            )
            summary["added"] += 1
            details["added"].append(f"{comm_id}:{name}")

    if dry_run:
        session.rollback()
        print(f"[DRY-RUN] Commodity summary: {summary}")
        print_seed_breakdown(details)
        return summary

    session.commit()
    print(f"[DATABASE UPDATED]: Commodity {summary}")
    print_seed_breakdown(details)
    if regenerate_config:
        generate_config_file()
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Commodity Seeder")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Validate CSV and preview changes without committing.",
    )
    args, _ = parser.parse_known_args()

    Base.metadata.create_all(bind=engine)
    db_session = SessionLocal()
    try:
        seeder_commodity(session=db_session, dry_run=args.dry_run)
    finally:
        db_session.close()
