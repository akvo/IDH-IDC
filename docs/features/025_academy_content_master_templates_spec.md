# [LIACD-BE02] Academy Curriculum HTML & Glossary Master Templates — Feature Specification

> **GitHub Issue**: Linked to Epic [#843](https://github.com/akvo/IDH-IDC/issues/843) (`[EPIC] - LI Academy` / `BE-02`), [#850](https://github.com/akvo/IDH-IDC/issues/850) (`[LIACD-006] Technical Resources & Glossary`), and [#907](https://github.com/akvo/IDH-IDC/issues/907) (`[LIACD-014] Academy resources page input`)  
> **Target Branch**: `feature/843-academy-content-master-templates`  
> **Status**: Approved — Ready for Implementation  
> **Related Prior Specs**:
> - `docs/features/001_living_income_academy_spec.md` (`BE-02: Master CSVs (HTML Content) & Academy Seeder`)
> - `docs/features/020_academy_resources_page_input_spec.md` (`[LIACD-014]` — standalone `academy_resources.csv`)
> - `docs/AKVO_RAG_KB_INGESTION_GUIDE.md` (`module-{X}-chapter-{Y}-{slug}` naming parity)
>
> **Path & Folder Standard**:
> - Stored in `docs/features/025_academy_content_master_templates_spec.md`.
> - Uses strictly project-root-relative paths (`frontend/src/...`, `backend/...`, `docs/...`).

---

## 1. Overview & 5W1H Requirements Discovery

### Purpose & Key Principle
Complete and modernize **`BE-02`** from `docs/features/001_living_income_academy_spec.md` so IDH content editors can deliver and update final **Living Income Academy Course Material (HTML)** and **Glossary Definitions** without touching Python code, juggling relational database IDs (`tag_id`, `module_id`, `chapter_id`), or wiping active learners' course progress (`academy_user_chapter_progress`).

### 5W1H Analysis
- **Who**:
  - *IDH Curriculum Authors & Knowledge Managers*: Filling out the course metadata sheet, dropping per-chapter `.html` files into a clean folder, and maintaining glossary definitions independently.
  - *Developers / DevOps*: Running deterministic, non-destructive seed commands (`--curriculum-only`, `--glossary-only`, `--resources-only`, or full `seeder.academy`).
  - *Active Academy Learners*: Retaining 100% of their completed/in-progress chapter records (`academy_user_chapter_progress`) across content updates.
- **What**:
  1. **Unified Course Material Template (`backend/source/master/academy_curriculum.csv`) + HTML Folder (`backend/source/master/academy_chapters/*.html`)**:
     - Single human-readable CSV (1 row per chapter, currently 27 rows across 6 modules) containing module metadata, chapter metadata, human-readable semicolon-separated tag names (`module_tags`, `chapter_tags`), `content_file` (`academy_chapters/module-1-chapter-1.html`), and optional inline `content_html` fallback.
     - 27 clean, version-controlled `.html` files pre-populated from current `DEFAULT_CHAPTERS` so final HTML lessons can be dropped in file-by-file without CSV quote-escaping headaches.
  2. **Standalone Glossary Template (`backend/source/master/academy_glossary.csv`)**:
     - Completely decoupled from course material (`id,name,term_type,definition` where `term_type` ∈ `Core`, `Finance`, `Additional`), pre-populated with current 13 terms.
  3. **Smart Normalization & Non-Destructive Upsert Seeder (`backend/seeder/academy.py`)**:
     - Automatically splits `academy_curriculum.csv` into normalized `academy_tag` (auto-slugified), `academy_module` (auto-summing `estimated_minutes` from chapters unless explicitly overridden), `academy_chapter` (loading HTML from `content_file` or inline `content_html`), and `academy_tag_relation`.
     - Replaces destructive `TRUNCATE TABLE "academy_user_chapter_progress" CASCADE` with **non-destructive Upsert** (`BE-02` TAC #3 compliance), plus granular CLI flags: `--curriculum-only`, `--glossary-only`, `--resources-only`, and `--reset-progress` (explicit opt-in for clean test/dev resets only).
- **Where**:
  - **Master Templates**:
    - `backend/source/master/academy_curriculum.csv` (Course Material: Modules + Chapters + Tags)
    - `backend/source/master/academy_chapters/module-{X}-chapter-{Y}.html` (27 HTML lesson files)
    - `backend/source/master/academy_glossary.csv` (Standalone Glossary)
    - `backend/source/master/academy_resources.csv` *(Existing — untouched)*
  - **Backend Seeder & Tests**:
    - `backend/seeder/academy.py`
    - `backend/tests/test_academy_seeder.py`
- **When**: Executed whenever IDH delivers final HTML lessons or glossary updates, or during `./dc.sh exec backend ./seed_master.sh`.
- **Why**:
  1. Eliminates 4 cross-referenced ID CSVs (`modules`, `chapters`, `tags`, `tag_relations`) that are error-prone for non-technical editors.
  2. Avoids stuffing multi-page HTML strings into single spreadsheet cells.
  3. Fixes a critical `[DATA]` bug in `backend/seeder/academy.py` where re-seeding wiped `academy_user_chapter_progress` and reset Admin User Statistics to `0%`.
- **How**: Pandas/CSV reader loads `academy_curriculum.csv` + external `.html` files → deterministic Python normalizer upserts `AcademyTag` (by `slug`), `AcademyModule` (by `order_index`), `AcademyChapter` (by `(module_id, chapter_number)`), and syncs `AcademyTagRelation` → standalone `seed_glossary_terms()` upserts `AcademyGlossaryTerm` from `academy_glossary.csv`.

### 1b. Domain Glossary (Ubiquitous Language)
| Master File / Domain | Database Table(s) Populated | Coupling Rule |
| :--- | :--- | :--- |
| **`academy_curriculum.csv` + `academy_chapters/*.html`** | `academy_module`, `academy_chapter`, `academy_tag`, `academy_tag_relation` | Unified authoring source for all course material; split by `seeder.academy` into 4 normalized tables while preserving `academy_user_chapter_progress`. |
| **`academy_glossary.csv`** | `academy_glossary_term` | **100% standalone** from course material (`--glossary-only` supported). |
| **`academy_resources.csv`** *(Existing)* | `academy_resource` | **100% standalone** from course material (`--resources-only` supported). |

---

## 2. Current Implementation Audit & Zero-Duplication Matrix

| Requirement / Asset | Existing Codebase Asset | Current Status | Delta Action Required | Anti-Duplication Guardrail |
| :--- | :--- | :--- | :--- | :--- |
| **Resources Master CSV** | `backend/source/master/academy_resources.csv` | Live with 48 vetted IDH items & `--resources-only` flag | **None (Keep 100% intact)** | **DO NOT** merge `academy_resources.csv` into curriculum or alter its schema. |
| **Glossary Master CSV** | `backend/seeder/academy.py` (`DEFAULT_GLOSSARY_TERMS`) | Hardcoded in Python; `load_csv("academy_glossary.csv")` exists but file is missing & uses `TRUNCATE` | Export `academy_glossary.csv`, convert `seed_glossary_terms()` to upsert, add `--glossary-only` CLI flag | **DO NOT** link glossary rows to modules or chapters. |
| **Course Curriculum & HTML** | `backend/seeder/academy.py` (`DEFAULT_TAGS`, `DEFAULT_MODULES`, `DEFAULT_CHAPTERS`, `DEFAULT_TAG_RELATIONS`) | Hardcoded in Python; truncates `academy_user_chapter_progress` on every run | Export `academy_curriculum.csv` + `academy_chapters/*.html`; add normalizer & non-destructive upsert + `--curriculum-only` CLI flag | **DO NOT** create new DB tables or Alembic migrations — existing normalized schema (`AcademyModule`, `AcademyChapter`, `AcademyTag`, `AcademyTagRelation`) remains 100% unchanged. |
| **Frontend HTML Reader** | `frontend/src/pages/academy/ModuleLearningPage.js` | Renders `content_html` sanitized with `DOMPurify` | **Zero frontend changes required** | **DO NOT** modify frontend components or API contracts (`GET /academy/modules`, `GET /academy/chapters/{id}`). |

---

## 3. Architecture Overview

1. **Domain 1 — Course Curriculum & HTML Lessons**: Content editor places `.html` lesson files in `backend/source/master/academy_chapters/` and edits `backend/source/master/academy_curriculum.csv` → `seeder.academy --curriculum-only` reads CSV rows, validates required fields and `content_file` paths, upserts `academy_tag`, `academy_module`, `academy_chapter`, and replaces `academy_tag_relation` in-place without deleting `academy_user_chapter_progress`.
2. **Domain 2 — Standalone Glossary**: Content editor updates `backend/source/master/academy_glossary.csv` → `seeder.academy --glossary-only` upserts `academy_glossary_term` by `id` / `name` and removes stale rows omitted from the CSV.

```mermaid
sequenceDiagram
    autonumber
    actor Author as "IDH Content Editor"
    participant CurrCSV as "academy_curriculum.csv"
    participant HTMLDir as "academy_chapters/*.html"
    participant GlossCSV as "academy_glossary.csv"
    participant Seeder as "seeder.academy (Normalizer & Upsert)"
    participant DB as "PostgreSQL (Normalized Academy Tables)"

    Note over Author,DB: Domain 1 - Course Curriculum & HTML Lessons
    Author->>HTMLDir: Drops final HTML files (module-1-chapter-1.html ...)
    Author->>CurrCSV: Updates module/chapter titles, minutes, & readable tags
    Author->>Seeder: ./dc.sh exec backend python -m seeder.academy --curriculum-only
    Seeder->>CurrCSV: Read 27 rows & validate required columns
    Seeder->>HTMLDir: Load HTML per row (content_file -> fallback content_html)
    Seeder->>DB: 1. Upsert academy_tag (auto-slugify tag names, preserve Tag order)
    Seeder->>DB: 2. Upsert academy_module by order_index (auto-sum chapter minutes)
    Seeder->>DB: 3. Upsert academy_chapter by (module_id, chapter_number) - IDs & Progress KEPT
    Seeder->>DB: 4. Sync academy_tag_relation for modules & chapters

    Note over Author,DB: Domain 2 - Standalone Glossary
    Author->>GlossCSV: Updates terms & definitions (Core / Finance / Additional)
    Author->>Seeder: ./dc.sh exec backend python -m seeder.academy --glossary-only
    Seeder->>DB: Upsert academy_glossary_term by id/name & remove deleted rows
```

---

## 4. Backend Implementation

### 4.1 Template 1: Unified Course Material (`backend/source/master/academy_curriculum.csv` + `academy_chapters/*.html`)

#### A. `backend/source/master/academy_curriculum.csv` Schema (One Row per Chapter, Zero DB Foreign Keys)

| Column | Required? | Type / Format | Example | Seeder Normalization Rule |
| :--- | :---: | :--- | :--- | :--- |
| `module_number` | Yes | Integer (`1..N`) | `1` | Maps to `AcademyModule.order_index`. Must be consistent across rows of the same module. |
| `module_title` | Yes *(1st row of module)* | String (`<=255`) | `The Concept of Living Income` | Populates `AcademyModule.title` (taken from first row of each `module_number` or repeated identically). |
| `module_description` | No | Text | `Establish a solid foundation...` | Populates `AcademyModule.description`. |
| `module_icon_theme` | No | String (`blue`, `green`, `pink`, `purple`, `cyan`, `yellow`) | `blue` | Populates `AcademyModule.icon_theme`. |
| `module_tags` | No | Semicolon-separated tag names | `Income measurement; Income gap` | Split on `;`, trimmed, auto-slugified (`income-measurement`), upserted into `academy_tag`, and linked via `academy_tag_relation(module_id=...)`. |
| `chapter_number` | Yes | Integer (`1..M` within module) | `1` | Maps to `AcademyChapter.chapter_number` under that module. |
| `chapter_title` | Yes | String (`<=255`) | `Why Living Income Matters to Farmers and Companies` | Populates `AcademyChapter.title`. |
| `estimated_minutes` | Yes | Integer (`>=1`) | `5` | Populates `AcademyChapter.estimated_minutes`. `AcademyModule.estimated_minutes` is automatically computed as the sum of its chapters' `estimated_minutes`. |
| `chapter_tags` | No | Semicolon-separated tag names | `Income measurement` | Split on `;`, trimmed, upserted into `academy_tag`, and linked via `academy_tag_relation(chapter_id=...)`. |
| `content_file` | Recommended | Relative path under `backend/source/master/` | `academy_chapters/module-1-chapter-1.html` | Seeder reads UTF-8 HTML directly from `MASTER_DIR / content_file`. Path traversal outside `MASTER_DIR` is strictly rejected (`[SEC]`). |
| `content_html` | Fallback | Raw HTML string | *(Empty when `content_file` is set)* | Used only if `content_file` is blank, allowing short inline HTML snippets if desired. |

#### B. `backend/source/master/academy_chapters/module-{X}-chapter-{Y}.html`
- Naming convention mirrors `docs/AKVO_RAG_KB_INGESTION_GUIDE.md` (`module-1-chapter-1.html` .. `module-6-chapter-4.html`).
- Pre-populated with clean, indented semantic HTML from current `DEFAULT_CHAPTERS` (`<h2>`, `<p>`, `<div class="callout-box">`, `<ul>`, `<div class="key-takeaways">`) so content editors have an immediate visual & structural HTML reference.

---

### 4.2 Template 2: Standalone Glossary (`backend/source/master/academy_glossary.csv`)

| Column | Required? | Type / Allowed Values | Example |
| :--- | :---: | :--- | :--- |
| `id` | Yes | Integer (`1..N`) | `1` |
| `name` | Yes | String (`<=255`) | `Living Income` |
| `term_type` | Yes | Enum: `Core`, `Finance`, `Additional` | `Core` |
| `definition` | Yes | Text | `The net annual income required for a household in a particular place to afford a decent standard of living for all members of that household.` |

---

### 4.3 Non-Destructive Upsert & CLI Modes (`backend/seeder/academy.py`)
- **Zero Database Migrations Required**: All PostgreSQL tables (`academy_module`, `academy_chapter`, `academy_tag`, `academy_tag_relation`, `academy_glossary_term`, `academy_resource`, `academy_user_chapter_progress`) remain unchanged.
- **Safe Upsert Semantics (`BE-02` TAC #3 Fix)**:
  1. **`seed_curriculum(session)`**:
     - Upserts `AcademyTag` by `slug` (`slugify`: lowercase alphanumeric + hyphens), preserving canonical tag ordering (`DEFAULT_TAG_ORDER` for the 10 standard tags, appending any newly introduced tags in appearance order).
     - Upserts `AcademyModule` by `order_index` (`module_number`), updating `title`, `description`, `icon_theme`, and `estimated_minutes` (sum of chapter minutes) **in-place** so `module.id` never changes. Removes modules no longer in CSV.
     - Upserts `AcademyChapter` by `(module_id, chapter_number)`, updating `title`, `content_html`, and `estimated_minutes` **in-place** so `chapter.id` and **all `academy_user_chapter_progress` rows for existing chapters survive intact**. Removes only chapters explicitly deleted from the CSV.
     - Replaces `AcademyTagRelation` cleanly for the seeded modules/chapters.
  2. **`seed_glossary_terms(session)`**:
     - Upserts `AcademyGlossaryTerm` by `id` (or `name` when `id` omitted) and removes stale glossary rows deleted from `academy_glossary.csv`.
  3. **`seed_resources(session)`**:
     - Upserts `AcademyResource` by `id` from `academy_resources.csv` and removes stale resource rows without needing `TRUNCATE CASCADE`.
  4. **CLI Flags (`python -m seeder.academy`)**:
     - *(No flags)*: Non-destructively seeds Curriculum + Glossary + Resources (preserving `academy_user_chapter_progress`).
     - `--curriculum-only`: Updates Modules, Chapters, Tags, and Tag Relations only.
     - `--glossary-only`: Updates Glossary Terms only.
     - `--resources-only`: Updates Technical Resources only *(backward-compatible)*.
     - `--reset-progress`: Explicit opt-in flag for local dev/reset when intentionally wiping `academy_user_chapter_progress`.
- **`[SEC]` Guardrails**:
  - Resolve `os.path.realpath(os.path.join(MASTER_DIR, content_file))` and verify it starts with `os.path.realpath(MASTER_DIR)` to block `../` path traversal.
  - Fail fast with descriptive row/column validation errors if `term_type` is invalid or `content_file` does not exist.

---

## 5. Frontend Implementation
- **Zero Frontend Code Changes Required**: `frontend/src/pages/academy/CourseOverviewPage.js`, `frontend/src/pages/academy/ModuleLearningPage.js` (`DOMPurify.sanitize`), and `frontend/src/pages/academy/components/GlossaryTable.js` already consume the exact FastAPI responses from `academy_module`, `academy_chapter`, `academy_tag`, and `academy_glossary_term`.

---

## 6. Acceptance Criteria

### User Acceptance Criteria (UAC)
- [ ] **UAC-1.1**: IDH / content managers have a single unified `academy_curriculum.csv` + `academy_chapters/*.html` folder to update Modules, Chapters, Tags, and HTML lesson bodies without managing relational IDs or escaping HTML inside CSV cells.
- [ ] **UAC-1.2**: IDH / content managers have a standalone `academy_glossary.csv` decoupled from course curriculum.
- [ ] **UAC-1.3**: Updating chapter HTML, titles, tags, or glossary entries and re-running `python -m seeder.academy` preserves 100% of existing learners' `academy_user_chapter_progress` completion records.

### Technical Acceptance Criteria (TAC)
- [ ] **TAC-1.1**: `academy_curriculum.csv` (27 rows), `academy_chapters/module-{X}-chapter-{Y}.html` (27 HTML files), and `academy_glossary.csv` (13 rows) exist under `backend/source/master/` and match current curriculum counts (`6` modules, `27` chapters, `10` tags, `35` tag relations, `13` glossary terms).
- [ ] **TAC-1.2**: `backend/seeder/academy.py` supports `--curriculum-only`, `--glossary-only`, `--resources-only`, and `--reset-progress`, blocks `content_file` path traversal outside `MASTER_DIR`, and auto-sums module `estimated_minutes` from its chapters.
- [ ] **TAC-1.3**: `./dc.sh exec backend pytest tests/test_academy_seeder.py -v`, full `./dc.sh exec backend pytest -v`, and `./dc.sh exec backend flake8` pass with `>= 80%` coverage.

---

## 7. Verification & Testing

### 7.1 Automated Tests (Docker Mandate)
All commands must be executed inside Docker via `./dc.sh exec`:
- **Updated Test Suite (`backend/tests/test_academy_seeder.py`)**:
  - Verify seeding from `academy_curriculum.csv` + `academy_chapters/*.html` + `academy_glossary.csv` produces exact counts (`6` modules, `27` chapters, `10` tags, `35` tag relations, `48` resources, `13` glossary terms).
  - **Progress Survival Test**: Verify that after a learner completes Chapter 1, modifying a chapter's HTML/title and re-running `seed_academy(session)` retains the `AcademyUserChapterProgress` record (`count >= 1`, `status == completed`).
  - Verify `--curriculum-only` and `--glossary-only` isolated updates, inline `content_html` fallback when `content_file` is empty, and `ValueError` rejection on path traversal (`../`).
- **Commands**:
  - `./dc.sh exec backend pytest tests/test_academy_seeder.py -v`
  - `./dc.sh exec backend pytest -v`
  - `./dc.sh exec backend flake8`

### 7.2 Manual Verification Steps
1. Run `./dc.sh exec backend python -m seeder.academy --curriculum-only` and `./dc.sh exec backend python -m seeder.academy --glossary-only`.
2. Edit a paragraph inside `backend/source/master/academy_chapters/module-1-chapter-1.html`, re-run `--curriculum-only`, reload `/academy/modules/1?chapter=1`, and verify the updated HTML renders while chapter progress remains intact.

---

## 8. Epic & Vibe Coding Estimation ⏱️

> Break complex tasks into atomic units (≤4h each) using the 3-part breakdown: **Vibe Coding (Dev)** + **Automated Testing** + **QA & Review** = **Total Est. Time**.

- **Confidence Level**: High
- **Dependencies**: None (zero schema migrations, zero frontend edits)

| Task ID | Component & Description | Vibe Coding (Dev) | Automated Testing | QA & Review | Total Est. Time | Priority |
| :--- | :--- | :---: | :---: | :---: | :---: | :--- |
| **T-001** | **Master Templates Generation**: Export `academy_curriculum.csv`, 27 `academy_chapters/module-X-chapter-Y.html` files, and standalone `academy_glossary.csv` in `backend/source/master/` | 25m | 10m | 10m | **45m (0.75h)** | Must Have |
| **T-002** | **Normalizer & Non-Destructive Upsert Seeder**: Refactor `backend/seeder/academy.py` to split `academy_curriculum.csv`, load external `.html` with path-traversal guard, upsert without wiping `academy_user_chapter_progress`, and add `--curriculum-only` / `--glossary-only` / `--reset-progress` CLI flags | 35m | 30m | 15m | **80m (1.33h)** | Must Have |
| **Total** | **End-to-End Delivery** | **60m** | **40m** | **25m** | **125m (~2.1h)** | — |

---

## 9. Implementation Checklist
- [ ] TDD Red-Green-Refactor followed
- [ ] Backend `pytest` & `flake8` clean
- [ ] Feature spec in `docs/features/025_academy_content_master_templates_spec.md` and `task.md` synced
- [ ] Security audit verified (path traversal blocked; inputs validated)
