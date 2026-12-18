# [LIACD-BE02] Academy Curriculum & Glossary Master Templates — Feature Specification

> **GitHub Issue**: Linked to Epic [#843](https://github.com/akvo/IDH-IDC/issues/843) (`[EPIC] - LI Academy` / `BE-02`), [#850](https://github.com/akvo/IDH-IDC/issues/850) (`[LIACD-006] Technical Resources & Glossary`), and [#907](https://github.com/akvo/IDH-IDC/issues/907) (`[LIACD-014] Academy resources page input`)  
> **Target Branch**: `feature/843-academy-content-master-templates`  
> **Status**: Revised by [#931](https://github.com/akvo/IDH-IDC/issues/931) — curriculum CSV implemented; non-destructive upsert, glossary CSV and CLI flags pending ([#935](https://github.com/akvo/IDH-IDC/issues/935))  
> **Related Prior Specs**:
> - `docs/features/001_living_income_academy_spec.md` (`BE-02: Master CSVs (HTML Content) & Academy Seeder`)
> - `docs/features/020_academy_resources_page_input_spec.md` (`[LIACD-014]` — standalone `academy_resources.csv`)
> - `docs/AKVO_RAG_KB_INGESTION_GUIDE.md` (`module-{X}-chapter-{Y}-{slug}` naming parity)
>
> **Path & Folder Standard**:
> - Stored in `docs/features/025_academy_content_master_templates_spec.md`.
> - Uses strictly project-root-relative paths (`frontend/src/...`, `backend/...`, `docs/...`).

---

## 0. Revision (#931): Chapter Screens as React Components

The final course material is designed chapter pages (Claude Design): 20 chapters, 228 screens with tabs, step trackers, hover bars, flip cards and links that jump to another screen. Shipping these as HTML in `content_html` does not work: `DOMPurify` strips the scripts and event handlers the interactions need. So this spec changes as follows:

| Original plan | Revised (implemented in #931) |
| :--- | :--- |
| Lesson bodies as `backend/source/master/academy_chapters/*.html`, loaded into `academy_chapter.content_html` | Lesson bodies as JSON data in `frontend/src/pages/academy/chapters/content/module-{X}/chapter-{Y}.json`, rendered by reusable React primitives and widgets; colours and type sizes come from design tokens |
| `content_file` / `content_html` CSV columns | `intro` column: a short fallback stored as `content_html` (title + intro) for chapters without designed screens |
| 27 chapters, 35 tag relations | 20 chapters (one per designed chapter page), 32 tag relations |
| Zero frontend changes | New chapter renderer in `frontend/src/pages/academy/chapters/` |

**Trade-offs accepted**
- Changing lesson content means editing chapter JSON and shipping a frontend release (reviewed and tested in CI), not dropping in an HTML file. If editors later need to publish without a release, the same JSON can be served from the backend.
- `academy_chapter.content_html` no longer holds the full lesson text. Chatbot / RAG ingestion uses the 20 per-chapter PDFs (`module-{X}-chapter-{Y}-{slug}.pdf`) already uploaded to akvo-rag, so no text extraction from JSON is needed.

**Still to do ([#935](https://github.com/akvo/IDH-IDC/issues/935))**: non-destructive upsert seeding that preserves `academy_user_chapter_progress`, the standalone `academy_glossary.csv`, and the `--curriculum-only` / `--glossary-only` / `--reset-progress` flags (sections 4.2 and 4.3). Sections below are updated to the revised design.

---

## 1. Overview & 5W1H Requirements Discovery

### Purpose & Key Principle
Complete and modernize **`BE-02`** from `docs/features/001_living_income_academy_spec.md` so IDH content editors can update **Living Income Academy curriculum metadata** (titles, reading times, tags, intros) and **Glossary Definitions** without touching Python code, juggling relational database IDs (`tag_id`, `module_id`, `chapter_id`), or wiping active learners' course progress (`academy_user_chapter_progress`).

### 5W1H Analysis
- **Who**:
  - *IDH Curriculum Authors & Knowledge Managers*: Filling out the course metadata sheet and maintaining glossary definitions independently (designed lesson screens are frontend chapter JSON, section 0).
  - *Developers / DevOps*: Running deterministic, non-destructive seed commands (`--curriculum-only`, `--glossary-only`, `--resources-only`, or full `seeder.academy`).
  - *Active Academy Learners*: Retaining 100% of their completed/in-progress chapter records (`academy_user_chapter_progress`) across content updates.
- **What**:
  1. **Unified Course Material Template (`backend/source/master/academy_curriculum.csv`)**:
     - Single human-readable CSV (1 row per chapter, 20 rows across 6 modules) containing module metadata, chapter metadata, human-readable semicolon-separated tag names (`module_tags`, `chapter_tags`), and a short `intro` fallback.
     - Designed lesson screens ship with the frontend as chapter JSON (see section 0).
  2. **Standalone Glossary Template (`backend/source/master/academy_glossary.csv`)**:
     - Completely decoupled from course material (`id,name,term_type,definition` where `term_type` ∈ `Core`, `Finance`, `Additional`), pre-populated with current 13 terms.
  3. **Smart Normalization & Non-Destructive Upsert Seeder (`backend/seeder/academy.py`)**:
     - Automatically splits `academy_curriculum.csv` into normalized `academy_module` (auto-summing `estimated_minutes` from chapters), `academy_chapter` (fallback `content_html` built from title + `intro`), and `academy_tag_relation` (tag names resolved to the 10 catalog tags).
     - Replaces destructive `TRUNCATE TABLE "academy_user_chapter_progress" CASCADE` with **non-destructive Upsert** (`BE-02` TAC #3 compliance), plus granular CLI flags: `--curriculum-only`, `--glossary-only`, `--resources-only`, and `--reset-progress` (explicit opt-in for clean test/dev resets only).
- **Where**:
  - **Master Templates**:
    - `backend/source/master/academy_curriculum.csv` (Course Material: Modules + Chapters + Tags)
    - `frontend/src/pages/academy/chapters/content/module-{X}/chapter-{Y}.json` (20 designed chapters, section 0)
    - `backend/source/master/academy_glossary.csv` (Standalone Glossary)
    - `backend/source/master/academy_resources.csv` *(Existing — untouched)*
  - **Backend Seeder & Tests**:
    - `backend/seeder/academy.py`
    - `backend/tests/test_academy_seeder.py`
- **When**: Executed whenever curriculum metadata (titles, reading times, tags, intros) or glossary entries change, or during `./dc.sh exec backend ./seed_master.sh`.
- **Why**:
  1. Eliminates 4 cross-referenced ID CSVs (`modules`, `chapters`, `tags`, `tag_relations`) that are error-prone for non-technical editors.
  2. Keeps titles, reading times and tags out of Python dictionaries and numeric `tag_id`s.
  3. Fixes a critical `[DATA]` bug in `backend/seeder/academy.py` where re-seeding wiped `academy_user_chapter_progress` and reset Admin User Statistics to `0%`.
- **How**: CSV reader loads `academy_curriculum.csv` → deterministic Python normalizer upserts `AcademyTag` (by `slug`), `AcademyModule` (by `order_index`), `AcademyChapter` (by `(module_id, chapter_number)`), and syncs `AcademyTagRelation` → standalone `seed_glossary_terms()` upserts `AcademyGlossaryTerm` from `academy_glossary.csv`.

### 1b. Domain Glossary (Ubiquitous Language)
| Master File / Domain | Database Table(s) Populated | Coupling Rule |
| :--- | :--- | :--- |
| **`academy_curriculum.csv`** | `academy_module`, `academy_chapter`, `academy_tag_relation` | Unified authoring source for course metadata (lesson screens: frontend chapter JSON); split by `seeder.academy` into 4 normalized tables while preserving `academy_user_chapter_progress`. |
| **`academy_glossary.csv`** | `academy_glossary_term` | **100% standalone** from course material (`--glossary-only` supported). |
| **`academy_resources.csv`** *(Existing)* | `academy_resource` | **100% standalone** from course material (`--resources-only` supported). |

---

## 2. Current Implementation Audit & Zero-Duplication Matrix

| Requirement / Asset | Existing Codebase Asset | Current Status | Delta Action Required | Anti-Duplication Guardrail |
| :--- | :--- | :--- | :--- | :--- |
| **Resources Master CSV** | `backend/source/master/academy_resources.csv` | Live with 48 vetted IDH items & `--resources-only` flag | **None (Keep 100% intact)** | **DO NOT** merge `academy_resources.csv` into curriculum or alter its schema. |
| **Glossary Master CSV** | `backend/seeder/academy.py` (`DEFAULT_GLOSSARY_TERMS`) | Hardcoded in Python; `load_csv("academy_glossary.csv")` exists but file is missing & uses `TRUNCATE` | Export `academy_glossary.csv`, convert `seed_glossary_terms()` to upsert, add `--glossary-only` CLI flag | **DO NOT** link glossary rows to modules or chapters. |
| **Course Curriculum** | `backend/seeder/academy.py` (`load_curriculum` → `DEFAULT_MODULES`, `DEFAULT_CHAPTERS`, `DEFAULT_TAG_RELATIONS`) | **Done (#931)**: read from `academy_curriculum.csv`; still truncates `academy_user_chapter_progress` on every run | Non-destructive upsert + `--curriculum-only` CLI flag (#935) | **DO NOT** create new DB tables or Alembic migrations — existing normalized schema (`AcademyModule`, `AcademyChapter`, `AcademyTag`, `AcademyTagRelation`) remains 100% unchanged. |
| **Frontend Chapter Reader** | `frontend/src/pages/academy/ModuleLearningPage.js` + `frontend/src/pages/academy/chapters/` | **Done (#931)**: renders designed chapter JSON as React components; falls back to sanitized `content_html` | None | **DO NOT** change API contracts (`GET /academy/modules`, `GET /academy/chapters/{id}`). |

---

## 3. Architecture Overview

1. **Domain 1 — Course Curriculum**: Content editor edits `backend/source/master/academy_curriculum.csv` → `seeder.academy --curriculum-only` reads CSV rows, validates required fields and tag names, upserts `academy_tag`, `academy_module`, `academy_chapter`, and replaces `academy_tag_relation` in-place without deleting `academy_user_chapter_progress`.
2. **Domain 2 — Standalone Glossary**: Content editor updates `backend/source/master/academy_glossary.csv` → `seeder.academy --glossary-only` upserts `academy_glossary_term` by `id` / `name` and removes stale rows omitted from the CSV.

```mermaid
sequenceDiagram
    autonumber
    actor Author as "IDH Content Editor"
    participant CurrCSV as "academy_curriculum.csv"
    participant GlossCSV as "academy_glossary.csv"
    participant Seeder as "seeder.academy (Normalizer & Upsert)"
    participant DB as "PostgreSQL (Normalized Academy Tables)"

    Note over Author,DB: Domain 1 - Course Curriculum
    Author->>CurrCSV: Updates module/chapter titles, minutes, readable tags & intros
    Author->>Seeder: ./dc.sh exec backend python -m seeder.academy --curriculum-only
    Seeder->>CurrCSV: Read 20 rows & validate required columns and tag names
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

### 4.1 Template 1: Unified Course Material (`backend/source/master/academy_curriculum.csv`)

#### A. `backend/source/master/academy_curriculum.csv` Schema (One Row per Chapter, Zero DB Foreign Keys)

| Column | Required? | Type / Format | Example | Seeder Normalization Rule |
| :--- | :---: | :--- | :--- | :--- |
| `module_number` | Yes | Integer (`1..N`) | `1` | Maps to `AcademyModule.order_index`. Must be consistent across rows of the same module. |
| `module_title` | Yes *(1st row of module)* | String (`<=255`) | `The concept of Living Income` | Populates `AcademyModule.title`. Module columns are set on the first row of each `module_number`; later rows leave them blank or repeat them identically (a different value is rejected). |
| `module_description` | No | Text | `Establish a solid foundation...` | Populates `AcademyModule.description`. |
| `module_icon_theme` | No | String (`blue`, `green`, `pink`, `purple`, `cyan`, `yellow`) | `blue` | Populates `AcademyModule.icon_theme`. |
| `module_tags` | No | Semicolon-separated tag names | `Income measurement; Income gap` | Split on `;`, trimmed, auto-slugified (`income-measurement`), upserted into `academy_tag`, and linked via `academy_tag_relation(module_id=...)`. |
| `chapter_number` | Yes | Integer (`1..M` within module) | `1` | Maps to `AcademyChapter.chapter_number` under that module. |
| `chapter_title` | Yes | String (`<=255`) | `Why Living Income Matters to Farmers and Companies` | Populates `AcademyChapter.title`. |
| `estimated_minutes` | Yes | Integer (`>=1`) | `5` | Populates `AcademyChapter.estimated_minutes`. `AcademyModule.estimated_minutes` is automatically computed as the sum of its chapters' `estimated_minutes`. |
| `chapter_tags` | No | Semicolon-separated tag names | `Income measurement` | Split on `;`, trimmed, upserted into `academy_tag`, and linked via `academy_tag_relation(chapter_id=...)`. |
| `intro` | Yes | Plain text | `Before building a strategy, it helps to understand...` | Stored HTML-escaped as `content_html` (`<h2>title</h2><p>intro</p>`), the fallback shown when a chapter has no designed screens. |

Tag names must match the 10 catalog tags (e.g. `Climate & resilience`). Unknown tag names, a missing `module_title` or `chapter_title`, a number column that is not a whole number of 1 or more, and a repeated `(module_number, chapter_number)` fail the seed with the CSV line number. Files re-saved from Excel (UTF-8 with BOM) are read as-is.

#### B. Designed chapter screens
- Ship with the frontend as `frontend/src/pages/academy/chapters/content/module-{X}/chapter-{Y}.json` (section 0); no HTML lesson files on the backend.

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
     - Upserts `AcademyChapter` by `(module_id, chapter_number)`, updating `title`, fallback `content_html`, and `estimated_minutes` **in-place** so `chapter.id` and **all `academy_user_chapter_progress` rows for existing chapters survive intact**. Removes only chapters explicitly deleted from the CSV.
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
  - No file paths are read from the CSV, so there is no path traversal surface; `intro` text is HTML-escaped before it is stored.
  - Fail fast with descriptive row/column validation errors if `term_type` or a tag name is invalid.

---

## 5. Frontend Implementation
- **Chapter renderer (#931)**: `frontend/src/pages/academy/chapters/` renders each designed chapter's JSON as React components (primitives `box`, `image`, `link`, `svg`; widgets `tabs`, `tab`, `panel`, `flip`, `jump`), styled by tokens in `_chapter-tokens.scss`. `ModuleLearningPage.js` lazy-loads a chapter's JSON and falls back to sanitized `content_html` for chapters without one.
- `CourseOverviewPage.js` and `components/GlossaryTable.js` are unchanged and consume the same FastAPI responses.

---

## 6. Acceptance Criteria

### User Acceptance Criteria (UAC)
- [x] **UAC-1.1**: IDH / content managers have a single unified `academy_curriculum.csv` to update Modules, Chapters, reading times, Tags and intros without managing relational IDs (#931).
- [ ] **UAC-1.2**: IDH / content managers have a standalone `academy_glossary.csv` decoupled from course curriculum.
- [ ] **UAC-1.3**: Updating chapter titles, reading times, tags, intros or glossary entries and re-running `python -m seeder.academy` preserves 100% of existing learners' `academy_user_chapter_progress` completion records.

### Technical Acceptance Criteria (TAC)
- [ ] **TAC-1.1**: `academy_curriculum.csv` (20 rows, done in #931) and `academy_glossary.csv` (13 rows) exist under `backend/source/master/` and match current curriculum counts (`6` modules, `20` chapters, `10` tags, `32` tag relations, `13` glossary terms).
- [ ] **TAC-1.2**: `backend/seeder/academy.py` supports `--curriculum-only`, `--glossary-only`, `--resources-only`, and `--reset-progress`, and auto-sums module `estimated_minutes` from its chapters (auto-sum done in #931).
- [ ] **TAC-1.3**: `./dc.sh exec backend pytest tests/test_academy_seeder.py -v`, full `./dc.sh exec backend pytest -v`, and `./dc.sh exec backend flake8` pass with `>= 80%` coverage.

---

## 7. Verification & Testing

### 7.1 Automated Tests (Docker Mandate)
All commands must be executed inside Docker via `./dc.sh exec`:
- **Updated Test Suite (`backend/tests/test_academy_seeder.py`)**:
  - Verify seeding from `academy_curriculum.csv` + `academy_glossary.csv` produces exact counts (`6` modules, `20` chapters, `10` tags, `32` tag relations, `48` resources, `13` glossary terms).
  - **Progress Survival Test**: Verify that after a learner completes Chapter 1, modifying a chapter's title/intro and re-running `seed_academy(session)` retains the `AcademyUserChapterProgress` record (`count >= 1`, `status == completed`).
  - Verify `--curriculum-only` and `--glossary-only` isolated updates, and `ValueError` rejection of unknown tag names, missing module titles and conflicting module values (done in #931).
- **Commands**:
  - `./dc.sh exec backend pytest tests/test_academy_seeder.py -v`
  - `./dc.sh exec backend pytest -v`
  - `./dc.sh exec backend flake8`

### 7.2 Manual Verification Steps
1. Run `./dc.sh exec backend python -m seeder.academy --curriculum-only` and `./dc.sh exec backend python -m seeder.academy --glossary-only`.
2. Edit a chapter title or `estimated_minutes` in `backend/source/master/academy_curriculum.csv`, re-run `--curriculum-only`, reload `/academy`, and verify the change shows while chapter progress remains intact.

---

## 8. Epic & Vibe Coding Estimation ⏱️

> Break complex tasks into atomic units (≤4h each) using the 3-part breakdown: **Vibe Coding (Dev)** + **Automated Testing** + **QA & Review** = **Total Est. Time**.

- **Confidence Level**: High
- **Dependencies**: None (zero schema migrations, zero frontend edits)

| Task ID | Component & Description | Vibe Coding (Dev) | Automated Testing | QA & Review | Total Est. Time | Priority |
| :--- | :--- | :---: | :---: | :---: | :---: | :--- |
| **T-001** | **Master Templates Generation**: Export `academy_curriculum.csv` (done in #931) and standalone `academy_glossary.csv` in `backend/source/master/` | 25m | 10m | 10m | **45m (0.75h)** | Must Have |
| **T-002** | **Normalizer & Non-Destructive Upsert Seeder**: Refactor `backend/seeder/academy.py` to upsert `academy_curriculum.csv` rows (CSV loader done in #931) without wiping `academy_user_chapter_progress`, and add `--curriculum-only` / `--glossary-only` / `--reset-progress` CLI flags | 35m | 30m | 15m | **80m (1.33h)** | Must Have |
| **Total** | **End-to-End Delivery** | **60m** | **40m** | **25m** | **125m (~2.1h)** | — |

---

## 9. Implementation Checklist
- [ ] TDD Red-Green-Refactor followed
- [ ] Backend `pytest` & `flake8` clean
- [ ] Feature spec in `docs/features/025_academy_content_master_templates_spec.md` and `task.md` synced
- [ ] Security audit verified (CSV inputs validated; chapter renderer allowlists tags, SVG attributes and URLs)
