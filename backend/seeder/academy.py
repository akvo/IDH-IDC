import csv
import os
import sys
from html import escape
from typing import Any, Dict, List, Optional, Tuple
import pandas as pd
from sqlalchemy import text
from sqlalchemy.orm import Session

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MASTER_DIR = os.path.join(BASE_DIR, "source", "master")
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from db.connection import Base, engine, SessionLocal  # noqa: E402
from models.academy import (  # noqa: E402
    AcademyTag,
    AcademyResource,
    AcademyResourceType,
    AcademyGlossaryTerm,
    AcademyGlossaryTermType,
    AcademyModule,
    AcademyChapter,
    AcademyTagRelation,
)

TABLES_IN_REVERSE_ORDER = [
    "academy_tag_relation",
    "academy_user_chapter_progress",
    "academy_chapter",
    "academy_module",
    "academy_resource",
    "academy_glossary_term",
    "academy_tag",
]

# ============================================================
# 1. DEFAULT DATA: 10 TAGS
# ============================================================
DEFAULT_TAGS: List[Dict[str, Any]] = [
    {
        "id": 1,
        "name": "Income measurement",
        "slug": "income-measurement",
        "order_index": 1,
    },
    {
        "id": 2,
        "name": "Income gap",
        "slug": "income-gap",
        "order_index": 2,
    },
    {
        "id": 3,
        "name": "Benchmark",
        "slug": "benchmark",
        "order_index": 3,
    },
    {
        "id": 4,
        "name": "Due diligence",
        "slug": "due-diligence",
        "order_index": 4,
    },
    {
        "id": 5,
        "name": "Gender",
        "slug": "gender",
        "order_index": 5,
    },
    {
        "id": 6,
        "name": "Procurement",
        "slug": "procurement",
        "order_index": 6,
    },
    {
        "id": 7,
        "name": "Responsible pricing",
        "slug": "responsible-pricing",
        "order_index": 7,
    },
    {
        "id": 8,
        "name": "Diversification",
        "slug": "diversification",
        "order_index": 8,
    },
    {
        "id": 9,
        "name": "Farmer segmentation",
        "slug": "farmer-segmentation",
        "order_index": 9,
    },
    {
        "id": 10,
        "name": "Climate & resilience",
        "slug": "climate-resilience",
        "order_index": 10,
    },
]

# ============================================================
# 2. DEFAULT DATA: 9 TECHNICAL RESOURCES
# ============================================================
DEFAULT_RESOURCES: List[Dict[str, Any]] = [
    {
        "id": 1,
        "name": "IDH Living Income Roadmap Overview.pdf",
        "resource_type": AcademyResourceType.Guidance,
        "file_url": "/assets/academy/resources/idh_roadmap_overview.pdf",
    },
    {
        "id": 2,
        "name": "Income Measurement Guidance Tool.xlsx",
        "resource_type": AcademyResourceType.Tool,
        "file_url": "/assets/academy/resources/income_measurement_tool.xlsx",
    },
    {
        "id": 3,
        "name": "Global Living Wage Coalition Benchmark Database.url",
        "resource_type": AcademyResourceType.Organisation,
        "file_url": "https://www.globallivingwage.org",
    },
    {
        "id": 4,
        "name": "Farmer Household Survey Template.docx",
        "resource_type": AcademyResourceType.Template,
        "file_url": "/assets/academy/resources/household_survey_template.docx",
    },
    {
        "id": 5,
        "name": "Income Driver Calculator User Guide.pdf",
        "resource_type": AcademyResourceType.Guidance,
        "file_url": "/assets/academy/resources/idc_user_guide.pdf",
    },
    {
        "id": 6,
        "name": "Living Income Reference Price Estimation Model.xlsx",
        "resource_type": AcademyResourceType.Tool,
        "file_url": "/assets/academy/resources/lirp_estimation_model.xlsx",
    },
    {
        "id": 7,
        "name": "Cocoa & Coffee Farmer Segmentation Framework.pdf",
        "resource_type": AcademyResourceType.Guidance,
        "file_url": "/assets/academy/resources/farmer_segmentation.pdf",
    },
    {
        "id": 8,
        "name": "Sustainable Procurement Practices Assessment Checklist.xlsx",
        "resource_type": AcademyResourceType.Template,
        "file_url": "/assets/academy/resources/procurement_checklist.xlsx",
    },
    {
        "id": 9,
        "name": "Living Income Community of Practice Directory.url",
        "resource_type": AcademyResourceType.Organisation,
        "file_url": "https://www.livingincome.com",
    },
]

# ============================================================
# 3. DEFAULT DATA: 13 GLOSSARY TERMS
# ============================================================
DEFAULT_GLOSSARY_TERMS: List[Dict[str, Any]] = [
    {
        "id": 1,
        "name": "Living Income",
        "term_type": AcademyGlossaryTermType.Core,
        "definition": (
            "The net annual income required for a household in a particular "
            "place to afford a decent standard of living for all members of "
            "that household."
        ),
    },
    {
        "id": 2,
        "name": "Living Income Benchmark",
        "term_type": AcademyGlossaryTermType.Core,
        "definition": (
            "A credible, independent estimate of the net annual household "
            "income required to achieve a decent standard of living in a "
            "specific geographic area."
        ),
    },
    {
        "id": 3,
        "name": "Living Income Gap",
        "term_type": AcademyGlossaryTermType.Core,
        "definition": (
            "The difference between the living income benchmark and the "
            "actual net income currently earned by a smallholder farming "
            "household."
        ),
    },
    {
        "id": 4,
        "name": "Actual Household Income",
        "term_type": AcademyGlossaryTermType.Core,
        "definition": (
            "The total net revenue earned by all household members from "
            "farming operations, off-farm employment, remittances, and "
            "diversified business activities."
        ),
    },
    {
        "id": 5,
        "name": "Income Drivers",
        "term_type": AcademyGlossaryTermType.Core,
        "definition": (
            "The five fundamental economic levers determining farm income: "
            "production volume/yield, market price, farm size/land area, "
            "cost of production, and income diversification."
        ),
    },
    {
        "id": 6,
        "name": "Cost of Production",
        "term_type": AcademyGlossaryTermType.Finance,
        "definition": (
            "Total operational and capital expenditures incurred to produce a "
            "crop, including inputs, hired labor, machinery depreciation, "
            "and certification costs."
        ),
    },
    {
        "id": 7,
        "name": "Living Income Reference Price (LIRP)",
        "term_type": AcademyGlossaryTermType.Finance,
        "definition": (
            "The farm-gate price needed for a typical farm of viable size and "
            "productivity to earn a living income, assuming sustainable "
            "production practices."
        ),
    },
    {
        "id": 8,
        "name": "Return on Investment (ROI)",
        "term_type": AcademyGlossaryTermType.Finance,
        "definition": (
            "A metric comparing the financial and socioeconomic gains "
            "generated by a specific intervention against the capital "
            "invested."
        ),
    },
    {
        "id": 9,
        "name": "Farmer Cost Allocation",
        "term_type": AcademyGlossaryTermType.Finance,
        "definition": (
            "The distribution of shared program investments, input "
            "subsidies, or credit facilities across targeted farmer segments."
        ),
    },
    {
        "id": 10,
        "name": "Farmer Segmentation",
        "term_type": AcademyGlossaryTermType.Additional,
        "definition": (
            "Grouping smallholder farmers into distinct clusters based on "
            "farm size, asset endowment, yield potential, and dependency on "
            "the cash crop."
        ),
    },
    {
        "id": 11,
        "name": "Smart-Mix of Interventions",
        "term_type": AcademyGlossaryTermType.Additional,
        "definition": (
            "A tailored combination of procurement practices, technical "
            "assistance, productivity support, and price enhancements "
            "customized by segment."
        ),
    },
    {
        "id": 12,
        "name": "Anker Methodology",
        "term_type": AcademyGlossaryTermType.Additional,
        "definition": (
            "A widely accepted, rigorous methodology developed by Richard "
            "and Martha Anker to calculate living wage and living income "
            "benchmarks."
        ),
    },
    {
        "id": 13,
        "name": "Pre-Competitive Collaboration",
        "term_type": AcademyGlossaryTermType.Additional,
        "definition": (
            "Alliance between commercial competitors and stakeholders to "
            "address shared systemic challenges, such as living income gaps, "
            "without distorting market competition."
        ),
    },
]


# ============================================================
# 4. DEFAULT DATA: 6 MODULES, 20 CHAPTERS
# ============================================================
# Course structure of the Living Income Academy, one row per chapter in
# source/master/academy_curriculum.csv. Module fields are set on the first
# row of each module and may be left blank on the rest. Tags are listed by
# name (semicolon separated) from the 10 catalog tags above. `intro` is the
# chapter's fallback content; the designed screens ship with the frontend
# (pages/academy/chapters). Module reading time is the sum of its chapters.
CURRICULUM_FILE = os.path.join(MASTER_DIR, "academy_curriculum.csv")
MODULE_FIELDS = {
    "title": "module_title",
    "description": "module_description",
    "icon_theme": "module_icon_theme",
    "tags": "module_tags",
}


def _placeholder_html(title: str, intro: str) -> str:
    return f"<h2>{escape(title)}</h2><p>{escape(intro)}</p>"


def load_curriculum(
    file_path: str = CURRICULUM_FILE,
) -> Tuple[List[Dict[str, Any]], ...]:
    """Read the curriculum CSV into module, chapter and tag relation rows."""
    tag_ids = {tag["name"]: tag["id"] for tag in DEFAULT_TAGS}
    modules, chapters, relations = [], [], []

    def relate(names, line, module_id=None, chapter_id=None):
        for name in filter(None, (n.strip() for n in names.split(";"))):
            if name not in tag_ids:
                raise ValueError(f'Unknown tag "{name}" on CSV line {line}')
            relations.append(
                {
                    "id": len(relations) + 1,
                    "tag_id": tag_ids[name],
                    "module_id": module_id,
                    "chapter_id": chapter_id,
                }
            )

    def number(row, column, line):
        try:
            value = int(row[column])
        except ValueError:
            raise ValueError(
                f"{column} must be a number on CSV line {line}"
            ) from None
        if value < 1:
            raise ValueError(f"{column} must be 1 or more on CSV line {line}")
        return value

    # utf-8-sig also reads files re-saved from Excel, which add a BOM
    with open(file_path, newline="", encoding="utf-8-sig") as f:
        rows = [
            ({k: (v or "").strip() for k, v in row.items()}, line)
            for line, row in enumerate(csv.DictReader(f), start=2)
        ]

    by_module: Dict[int, Dict[str, Any]] = {}
    seen = set()
    for row, line in rows:
        module_id = number(row, "module_number", line)
        chapter_number = number(row, "chapter_number", line)
        if (module_id, chapter_number) in seen:
            raise ValueError(
                f"module {module_id} chapter {chapter_number} is listed "
                f"twice (CSV line {line})"
            )
        seen.add((module_id, chapter_number))
        if not row["chapter_title"]:
            raise ValueError(f"chapter_title is empty on CSV line {line}")
        module = by_module.setdefault(
            module_id, {"id": module_id, "line": line, "chapters": []}
        )
        for field, column in MODULE_FIELDS.items():
            if not row[column]:
                continue
            if module.get(field) not in (None, row[column]):
                raise ValueError(
                    f"module {module_id} has two {column} values "
                    f"(CSV line {line})"
                )
            module[field] = row[column]
        module["chapters"].append((row, line))

    for module_id, module in sorted(by_module.items()):
        if not module.get("title"):
            raise ValueError(f"module {module_id} needs a module_title")
        module_chapters = []
        for row, line in module["chapters"]:
            module_chapters.append(
                {
                    "id": len(chapters) + len(module_chapters) + 1,
                    "module_id": module_id,
                    "chapter_number": number(row, "chapter_number", line),
                    "title": row["chapter_title"],
                    "content_html": _placeholder_html(
                        row["chapter_title"], row["intro"]
                    ),
                    "estimated_minutes": number(
                        row, "estimated_minutes", line
                    ),
                    "tags": (row["chapter_tags"], line),
                }
            )
        modules.append(
            {
                "id": module_id,
                "order_index": module_id,
                "title": module["title"],
                "description": module.get("description"),
                "estimated_minutes": sum(
                    c["estimated_minutes"] for c in module_chapters
                ),
                "icon_theme": module.get("icon_theme"),
            }
        )
        relate(module.get("tags", ""), module["line"], module_id=module_id)
        chapters.extend(module_chapters)

    # Chapter tag relations follow all module ones
    for chapter in chapters:
        names, line = chapter.pop("tags")
        relate(names, line, chapter_id=chapter["id"])

    return modules, chapters, relations


DEFAULT_MODULES, DEFAULT_CHAPTERS, DEFAULT_TAG_RELATIONS = load_curriculum()


# ============================================================
# HELPER FUNCTIONS & SEEDING LOGIC
# ============================================================
def truncate_academy_tables(session: Session) -> None:
    """Topological truncation in reverse dependency order and sequence reset."""
    session.commit()
    for table in TABLES_IN_REVERSE_ORDER:
        session.execute(text(f'TRUNCATE TABLE "{table}" CASCADE;'))
        try:
            session.execute(
                text(f"ALTER SEQUENCE {table}_id_seq RESTART WITH 1;")
            )
        except Exception:
            pass
    session.commit()


def sync_table_sequence(session: Session, table: str) -> None:
    """Synchronize table autoincrement sequence with maximum ID."""
    try:
        session.execute(
            text(
                f"SELECT setval('{table}_id_seq', "
                f'(SELECT COALESCE(MAX(id), 1) FROM "{table}"));'
            )
        )
        session.commit()
    except Exception:
        pass


def load_csv(file_name: str) -> Optional[pd.DataFrame]:
    """Check if CSV exists in MASTER_DIR and is non-empty."""
    file_path = os.path.join(MASTER_DIR, file_name)
    if not os.path.exists(file_path):
        return None
    try:
        df = pd.read_csv(file_path)
        if df.empty:
            return None
        return df
    except Exception:
        return None


def seed_tags(session: Session) -> None:
    df = load_csv("academy_tags.csv")
    tags_to_insert = (
        df.to_dict(orient="records") if df is not None else DEFAULT_TAGS
    )

    for item in tags_to_insert:
        tag = AcademyTag(
            id=int(item["id"]) if "id" in item and pd.notna(item["id"]) else None,
            name=str(item["name"]),
            slug=str(item["slug"]),
            order_index=int(item.get("order_index", 0)),
        )
        session.add(tag)
    session.commit()
    sync_table_sequence(session, "academy_tag")
    print(f"[OK] Seeded {len(tags_to_insert)} academy tags.")


def truncate_academy_resources(session: Session) -> None:
    """Truncate only the academy_resource table and reset autoincrement sequence."""
    session.commit()
    session.execute(text('TRUNCATE TABLE "academy_resource" CASCADE;'))
    try:
        session.execute(
            text("ALTER SEQUENCE academy_resource_id_seq RESTART WITH 1;")
        )
    except Exception:
        pass
    session.commit()
    print("[OK] Truncated academy_resource table and reset sequence.")


def seed_resources(session: Session) -> None:
    df = load_csv("academy_resources.csv")
    resources_to_insert = (
        df.to_dict(orient="records") if df is not None else DEFAULT_RESOURCES
    )

    for item in resources_to_insert:
        res_type_raw = item["resource_type"]
        res_type = (
            res_type_raw
            if isinstance(res_type_raw, AcademyResourceType)
            else AcademyResourceType(str(res_type_raw))
        )
        name_val = item.get("name") if pd.notna(item.get("name")) else item.get("title")
        file_url_val = item.get("file_url") if pd.notna(item.get("file_url")) else item.get("url")
        author_val = (
            str(item["author"]).strip()
            if "author" in item and pd.notna(item["author"]) and str(item["author"]).strip()
            else None
        )
        resource = AcademyResource(
            id=int(item["id"]) if "id" in item and pd.notna(item["id"]) else None,
            name=str(name_val),
            author=author_val,
            resource_type=res_type,
            file_url=str(file_url_val),
        )
        session.add(resource)
    session.commit()
    sync_table_sequence(session, "academy_resource")
    print(f"[OK] Seeded {len(resources_to_insert)} academy resources.")


def seed_glossary_terms(session: Session) -> None:
    df = load_csv("academy_glossary.csv")
    terms_to_insert = (
        df.to_dict(orient="records")
        if df is not None
        else DEFAULT_GLOSSARY_TERMS
    )

    for item in terms_to_insert:
        term_type_raw = item["term_type"]
        term_type = (
            term_type_raw
            if isinstance(term_type_raw, AcademyGlossaryTermType)
            else AcademyGlossaryTermType(str(term_type_raw))
        )
        glossary_term = AcademyGlossaryTerm(
            id=int(item["id"]) if "id" in item and pd.notna(item["id"]) else None,
            name=str(item["name"]),
            term_type=term_type,
            definition=str(item["definition"]),
        )
        session.add(glossary_term)
    session.commit()
    sync_table_sequence(session, "academy_glossary_term")
    print(f"[OK] Seeded {len(terms_to_insert)} academy glossary terms.")


def seed_modules(session: Session) -> None:
    df = load_csv("academy_modules.csv")
    modules_to_insert = (
        df.to_dict(orient="records") if df is not None else DEFAULT_MODULES
    )

    for item in modules_to_insert:
        module = AcademyModule(
            id=int(item["id"]) if "id" in item and pd.notna(item["id"]) else None,
            order_index=int(item["order_index"]),
            title=str(item["title"]),
            description=(
                str(item["description"])
                if pd.notna(item.get("description"))
                else None
            ),
            estimated_minutes=int(item.get("estimated_minutes", 16)),
            icon_theme=(
                str(item["icon_theme"])
                if pd.notna(item.get("icon_theme"))
                else None
            ),
        )
        session.add(module)
    session.commit()
    sync_table_sequence(session, "academy_module")
    print(f"[OK] Seeded {len(modules_to_insert)} academy modules.")


def seed_chapters(session: Session) -> None:
    df = load_csv("academy_chapters.csv")
    chapters_to_insert = (
        df.to_dict(orient="records") if df is not None else DEFAULT_CHAPTERS
    )

    for item in chapters_to_insert:
        chapter = AcademyChapter(
            id=int(item["id"]) if "id" in item and pd.notna(item["id"]) else None,
            module_id=int(item["module_id"]),
            chapter_number=int(item["chapter_number"]),
            title=str(item["title"]),
            content_html=(
                str(item["content_html"])
                if pd.notna(item.get("content_html"))
                else None
            ),
            estimated_minutes=int(item.get("estimated_minutes", 5)),
        )
        session.add(chapter)
    session.commit()
    sync_table_sequence(session, "academy_chapter")
    print(f"[OK] Seeded {len(chapters_to_insert)} academy chapters.")


def seed_tag_relations(session: Session) -> None:
    df = load_csv("academy_tag_relations.csv")
    relations_to_insert = (
        df.to_dict(orient="records")
        if df is not None
        else DEFAULT_TAG_RELATIONS
    )

    for item in relations_to_insert:
        mod_id = (
            int(item["module_id"])
            if pd.notna(item.get("module_id")) and item.get("module_id") is not None
            else None
        )
        ch_id = (
            int(item["chapter_id"])
            if pd.notna(item.get("chapter_id")) and item.get("chapter_id") is not None
            else None
        )
        relation = AcademyTagRelation(
            id=int(item["id"]) if "id" in item and pd.notna(item["id"]) else None,
            tag_id=int(item["tag_id"]),
            module_id=mod_id,
            chapter_id=ch_id,
        )
        session.add(relation)
    session.commit()
    sync_table_sequence(session, "academy_tag_relation")
    print(f"[OK] Seeded {len(relations_to_insert)} academy tag relations.")


def seed_academy(session: Session) -> None:
    print("[INFO] Starting Academy Seeder...")
    truncate_academy_tables(session)
    seed_tags(session)
    seed_resources(session)
    seed_glossary_terms(session)
    seed_modules(session)
    seed_chapters(session)
    seed_tag_relations(session)
    print("[DONE] Academy Seeder completed successfully.")


def run() -> None:
    import argparse
    parser = argparse.ArgumentParser(description="Academy Data Seeder")
    parser.add_argument(
        "--resources-only",
        action="store_true",
        help="Truncate and reseed only the academy_resource table",
    )
    args, _ = parser.parse_known_args()

    Base.metadata.create_all(bind=engine)
    session = SessionLocal()
    try:
        if args.resources_only:
            print("[INFO] Starting Academy Resources Seeder (resources only)...")
            truncate_academy_resources(session)
            seed_resources(session)
            print("[DONE] Academy Resources Seeder completed successfully.")
        else:
            seed_academy(session=session)
    finally:
        session.close()


if __name__ == "__main__":
    run()
