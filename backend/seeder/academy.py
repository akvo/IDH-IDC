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
# 4. DEFAULT DATA: 6 MODULES, 27 CHAPTERS
# ============================================================
# Course structure of the Living Income Academy prototype (Claude Design).
# Chapter content is a placeholder built from the design's chapter blurb
# until the designed chapter screens are ported. Tags reuse the 10 catalog
# tags above (by id) so the course filters stay the same.
CURRICULUM: List[Dict[str, Any]] = [
    {
        "title": "The concept of Living Income",
        "description": (
            "The introduction module: what living income is, why it matters "
            "and how the movement came about."
        ),
        "icon_theme": "blue",
        "tag_ids": [1, 2],
        "chapters": [
            {
                "title": "Why living income matters to farmers and companies",
                "minutes": 6,
                "blurb": (
                    "The case from both sides: household viability for "
                    "farmers, supply security for companies."
                ),
                "tag_ids": [2],
            },
            {
                "title": "What is living income and why is it useful?",
                "minutes": 5,
                "blurb": (
                    "The definition, how it differs from minimum wage and "
                    "poverty lines, and what it lets you measure."
                ),
                "tag_ids": [1],
            },
            {
                "title": "Living income and other impact areas",
                "minutes": 6,
                "blurb": (
                    "How income interacts with child labour, deforestation "
                    "and gender outcomes."
                ),
                "tag_ids": [5, 10],
            },
            {
                "title": "The living income movement",
                "minutes": 5,
                "blurb": (
                    "Who set the agenda, which commitments exist, and where "
                    "the sector is heading."
                ),
                "tag_ids": [],
            },
        ],
    },
    {
        "title": "Laying the Groundwork",
        "description": (
            "Align on the “why”, “what” and “who” "
            "of living incomes: a solid foundation, internal alignment and "
            "understanding in priority areas."
        ),
        "icon_theme": "green",
        "tag_ids": [4],
        "chapters": [
            {
                "title": "Where to start (materiality)",
                "minutes": 6,
                "blurb": (
                    "Work out where living income risk is material to your "
                    "business before committing resources."
                ),
                "tag_ids": [4],
            },
            {
                "title": "Internal buy-in",
                "minutes": 8,
                "blurb": (
                    "Who needs to agree, what they each care about, and how "
                    "to get procurement in the room."
                ),
                "tag_ids": [6],
            },
        ],
    },
    {
        "title": "Measuring & Analysis",
        "description": (
            "Understand where you are, and where you need to go: credible "
            "benchmarks, income gaps and verification options."
        ),
        "icon_theme": "pink",
        "tag_ids": [1, 3, 9],
        "chapters": [
            {
                "title": "Intro",
                "minutes": 4,
                "blurb": (
                    "What a defensible gap figure needs, and the sequence "
                    "this module follows."
                ),
                "tag_ids": [1],
            },
            {
                "title": "Identify the living income benchmark",
                "minutes": 8,
                "blurb": (
                    "Find an existing benchmark for your region, or decide "
                    "when a new study is warranted."
                ),
                "tag_ids": [3],
            },
            {
                "title": "Design and conduct a baseline study",
                "minutes": 12,
                "blurb": (
                    "Sampling, instruments and fieldwork choices that keep "
                    "your data usable."
                ),
                "tag_ids": [1, 9],
            },
            {
                "title": "Adjust benchmark",
                "minutes": 6,
                "blurb": (
                    "Bring an older benchmark to the current year with a "
                    "credible national index."
                ),
                "tag_ids": [3],
            },
            {
                "title": (
                    "Analysis: assessing the income gap and current challenges"
                ),
                "minutes": 12,
                "blurb": (
                    "Compare actual household income to the benchmark and "
                    "read what drives the gap."
                ),
                "tag_ids": [2],
            },
            {
                "title": "Verify and Align Stakeholders",
                "minutes": 8,
                "blurb": (
                    "Test your numbers with suppliers and partners before "
                    "you build a programme on them."
                ),
                "tag_ids": [4],
            },
        ],
    },
    {
        "title": "Building the Business Case",
        "description": (
            "Understand value and enable investment: align stakeholders on "
            "the value proposition and mobilise resources."
        ),
        "icon_theme": "purple",
        "tag_ids": [4, 6],
        "chapters": [
            {
                "title": "Align stakeholders on the value proposition",
                "minutes": 8,
                "blurb": (
                    "Bring internal and external stakeholders behind the "
                    "strategic priorities before asking for budget."
                ),
                "tag_ids": [],
            },
            {
                "title": "Building the Business Case",
                "minutes": 10,
                "blurb": (
                    "Turn living income from a compliance topic into a "
                    "commercial argument leadership recognises."
                ),
                "tag_ids": [6],
            },
            {
                "title": "Design your strategy and mobilise resources",
                "minutes": 10,
                "blurb": (
                    "Turn the business case into a resourced living income "
                    "strategy with owners and milestones."
                ),
                "tag_ids": [],
            },
        ],
    },
    {
        "title": "Implementing Solutions",
        "description": (
            "Take coordinated, targeted action to close the living income "
            "gap with a smart-mix of interventions that improve income "
            "drivers."
        ),
        "icon_theme": "cyan",
        "tag_ids": [6, 7, 8],
        "chapters": [
            {
                "title": "Address challenges based on due diligence assessment",
                "minutes": 8,
                "blurb": (
                    "Translate your salient risks into a shortlist of things "
                    "worth acting on."
                ),
                "tag_ids": [4],
            },
            {
                "title": (
                    "Design and implement interventions to address key "
                    "challenges and narrow the gap"
                ),
                "minutes": 14,
                "blurb": (
                    "Compare interventions on cost, evidence and time to "
                    "effect, then sequence them."
                ),
                "tag_ids": [8],
            },
            {
                "title": "Procurement",
                "minutes": 10,
                "blurb": (
                    "Contracts, premiums and sourcing terms that move "
                    "household income."
                ),
                "tag_ids": [6, 7],
            },
            {
                "title": "Scale Solutions",
                "minutes": 8,
                "blurb": (
                    "What has to be true before a pilot is worth scaling "
                    "across your supply base."
                ),
                "tag_ids": [],
            },
            {
                "title": "Policy advocacy / systemic shifts",
                "minutes": 8,
                "blurb": (
                    "Where company action stops and sector or policy change "
                    "has to take over."
                ),
                "tag_ids": [],
            },
            {
                "title": "Track progress",
                "minutes": 6,
                "blurb": (
                    "The small set of indicators worth following between "
                    "full measurement rounds."
                ),
                "tag_ids": [1],
            },
            {
                "title": "Pilot / programme monitoring and evaluation",
                "minutes": 10,
                "blurb": (
                    "Design evaluation into the pilot so you can tell effect "
                    "from coincidence."
                ),
                "tag_ids": [1],
            },
            {
                "title": "Scaled monitoring",
                "minutes": 8,
                "blurb": (
                    "Keep measurement affordable once the programme covers "
                    "thousands of households."
                ),
                "tag_ids": [9],
            },
        ],
    },
    {
        "title": "Reporting & Sharing Insights",
        "description": (
            "Build trust, share what you’ve learned, and learn from "
            "others through transparent reporting that supports broader "
            "advocacy."
        ),
        "icon_theme": "yellow",
        "tag_ids": [2, 4],
        "chapters": [
            {
                "title": "Due diligence reporting",
                "minutes": 8,
                "blurb": (
                    "What CSDDD and comparable regimes expect you to be able "
                    "to show."
                ),
                "tag_ids": [4],
            },
            {
                "title": "Sustainability reports",
                "minutes": 8,
                "blurb": (
                    "Report income progress honestly, including what has not "
                    "worked yet."
                ),
                "tag_ids": [],
            },
            {
                "title": "Lessons learned / sector insights",
                "minutes": 6,
                "blurb": (
                    "Which findings are worth sharing beyond your own supply "
                    "chain."
                ),
                "tag_ids": [],
            },
            {
                "title": "DD Summary",
                "minutes": 6,
                "blurb": (
                    "A one-page summary of your due diligence position for "
                    "internal sign-off."
                ),
                "tag_ids": [4],
            },
        ],
    },
]


def _placeholder_html(title: str, blurb: str) -> str:
    return f"<h2>{escape(title)}</h2><p>{escape(blurb)}</p>"


def _build_curriculum(
    curriculum: List[Dict[str, Any]],
) -> Tuple[List[Dict[str, Any]], ...]:
    """Flatten CURRICULUM into module, chapter and tag relation rows."""
    modules, chapters, relations = [], [], []

    def relate(tag_ids, module_id=None, chapter_id=None):
        for tag_id in tag_ids:
            relations.append(
                {
                    "id": len(relations) + 1,
                    "tag_id": tag_id,
                    "module_id": module_id,
                    "chapter_id": chapter_id,
                }
            )

    for module_id, module in enumerate(curriculum, start=1):
        modules.append(
            {
                "id": module_id,
                "order_index": module_id,
                "title": module["title"],
                "description": module["description"],
                "estimated_minutes": sum(
                    chapter["minutes"] for chapter in module["chapters"]
                ),
                "icon_theme": module["icon_theme"],
            }
        )
        relate(module["tag_ids"], module_id=module_id)

    for module_id, module in enumerate(curriculum, start=1):
        for number, chapter in enumerate(module["chapters"], start=1):
            chapter_id = len(chapters) + 1
            chapters.append(
                {
                    "id": chapter_id,
                    "module_id": module_id,
                    "chapter_number": number,
                    "title": chapter["title"],
                    "content_html": _placeholder_html(
                        chapter["title"], chapter["blurb"]
                    ),
                    "estimated_minutes": chapter["minutes"],
                }
            )
            relate(chapter["tag_ids"], chapter_id=chapter_id)

    return modules, chapters, relations


DEFAULT_MODULES, DEFAULT_CHAPTERS, DEFAULT_TAG_RELATIONS = _build_curriculum(
    CURRICULUM
)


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
