# [TLSA-017] Profile Dropdowns Master CSVs, Extended Profile Fields & Admin Company Matching — Feature Specification

> **GitHub Issue**: [#925](https://github.com/akvo/IDH-IDC/issues/925) — `[TLSA-017] Profile Dropdowns Master CSVs, Extended Profile Fields & Admin Company Matching`  
> **Target Branch**: `feature/925-profile-dropdowns-master-csv`  
> **Status**: Phase 1 Research Complete — Ready for Implementation  
> **Related Prior Specs**:
> - `docs/features/021_shared_my_profile_page_spec.md` (`[TLSA-014]`)
> - `docs/features/022_getting_an_account_spec.md` (`[TLSA-015]`)
> - `docs/features/019_joint_admin_page_user_stats_spec.md` (`[TLSA-013]`)
> - `docs/features/003_academy_public_registration_spec.md`
>
> **Path & Folder Standard**:
> - Stored in `docs/features/024_profile_dropdowns_master_csv_spec.md`.
> - Uses strictly project-root-relative paths (`frontend/src/...`, `backend/...`, `docs/features/...`).

---

## 1. Overview & 5W1H Requirements Discovery

### Purpose & Key Principle
Incorporates partner (IDH / Jildemarie Brouwer) email feedback and master dropdown CSV attachments into the User Profile & Registration data model. User Profile dropdowns that do not exist in IDC (**Company Type**, **Sector**, **Primary Region**, and **Job Role**) are decoupled from IDC benchmark regions (`regions.csv`) and managed via **4 dedicated `profile_*.csv` templates** seeded into PostgreSQL (`profile_dropdown_option`), while **IDH Business Unit** and **Main Commodity(ies)** reuse IDC's existing `business_unit` (`backend/source/master/business_unit.csv`) and `commodity` (`backend/source/master/commodities.csv`) tables enhanced with an `is_active` boolean flag. This preserves all legacy IDC Case/User FKs (`is_active=false` for deprecated items) while maintaining a single source of truth across both IDC and Academy. Multi-select **Country** reuses IDC's existing `countries.csv` (209 countries) independently of Primary Region. All lists are exposed via `config.min.js` (`window.master`). Additionally, **Edit User** (`/admin/user/:id`) surfaces the learner's self-reported organisation (`user_profile.company_name`) alongside the official IDC `Company` selector.

### 5W1H Analysis
- **Who**:
  - *IDH Knowledge / Platform Managers*: Maintaining the 4 `profile_*.csv` templates, `business_unit.csv`, and `commodities.csv` via clean CSV updates without editing code or breaking existing IDC cases/permissions.
  - *IDH Platform Administrators*: Matching Academy learners' self-reported organisations to official IDC `Company` records on both Add User and Edit User.
  - *IDH Internal Staff Learners (`@idhtrade.org`, `@idh.org`, `user_type == "internal"`, or self-reported `Organisation name == "IDH"` exact case-insensitive)*: Optionally selecting their **IDH Business Unit** during registration, invitation completion, or profile editing.
  - *External Academy Learners & IDC Invitees*: Completing mandatory profile fields (**Organisation name**, **Organisation type**, **Sector**, **Primary region**, **Country**, **Main commodity(ies)**, **Job role**) with **IDH Business Unit** hidden and rejected server-side.
- **What**:
  1. **4 Master Profile CSVs + Updated `business_unit.csv` & `commodities.csv`** under `backend/source/master/`:
     - `profile_regions.csv` (11 macro-regions)
     - `profile_sectors.csv` (8 sectors)
     - `profile_company_types.csv` (9 company types)
     - `profile_job_roles.csv` (8 functional roles)
     - `business_unit.csv` (`id,name,is_active`: legacy `1..8` marked `is_active=false`; 15 new partner units `9..23` marked `is_active=true`)
     - `commodities.csv` (`id,group_id,name,group_name,is_active`: 4 deprecated items `1035 Vegetables`, `1037 Nuts`, `1040 Corn`, `1046 Fruit trees` marked `is_active=false`; `1012 Pepper` → `Bell pepper / capsicum` and `1039 Sugar snaps` → `Peas (sugar snap, mangetout)`; existing Livestock/Timber `1008`, `1009`, `1018`, `1043`, `1044`, `1048` kept `is_active=true`; 34 new partner commodities `1049..1082` added as `is_active=true`, deduplicating `Groundnut`/`Peanut` → `Groundnut / peanut`; total 83 rows: 79 active, 4 inactive)
  2. **Database & Migrations**:
     - Lookup table `profile_dropdown_option` + idempotent seeder `backend/seeder/profile_dropdowns.py` wired into `backend/seed_master.sh`.
     - Add `is_active` (`Boolean`, non-null, default `true`) to `business_unit` (`backend/models/business_unit.py` + `backend/seeder/business_unit.py`) and `commodity` (`backend/models/commodity.py` + `backend/seeder/commodity.py`).
     - Extend `user_profile` table with `countries` (`JSONB`, default `[]`), `job_role` (`String(100)`, nullable), and `idh_business_unit` (`String(125)`, nullable).
  3. **Config Bridge (`backend/core/config.py`)**:
     - Include `is_active` in `window.master.business_units` and `window.master.commodity_categories[*].commodities`, and expose `profile_regions`, `profile_sectors`, `profile_company_types`, and `profile_job_roles` in `window.master` via `json.dumps(...)` (with direct CSV fallback).
  4. **Backend API & Security Enforcement**:
     - Persist `countries`, `job_role`, and `idh_business_unit` across `POST /user/register-academy`, invitation completion (`POST /user/invitation/{token}`), and `PUT /academy/profile`.
     - Enforce `is_idh_staff(email, user_type)` server-side so non-IDH users cannot set `idh_business_unit`.
     - Expose `academy_company` (`user.profile.company_name`) in `GET /user/{user_id}` (`UserDetailDict` / `to_user_detail`).
  5. **Frontend Forms & Admin UI**:
     - Update labels (`"Organisation name"`, `"Organisation type"`, `"Primary region"`, `"Main commodity(ies)"` multi-select with no cap from active `window.master.commodity_categories`), align `AdditionalInfoCard` `"Country"` and `"Main commodity(ies)"` to both use `MultiTagSelector` (checkbox + removable tags, from `window.master.countries` **not** filtered by Primary region), add `"Job role"` (distinguished from read-only `"Account role"` in `MyProfilePage`), and conditionally show `"IDH Business Unit"` (optional, active `window.master.business_units`) only for IDH staff/emails.
     - Filter IDC Case commodity dropdowns (`focusCommodityOptions`, `commodityOptions`) and Profile `commodityNameOptions` to active commodities (`is_active !== false`) while keeping full `commodities` list for historical Case display; provide `getOptionsWithInactiveFallback(allOptions, selectedValues)` so both `CaseForm.js` (Edit Case) and `UserForm.js` (Edit User) display legacy inactive items already saved on existing records without allowing them on new records.
     - Show `Self-reported organisation: <name>` inside the `Company` card on `/admin/user/:id`.
- **Where**:
  - **Master CSVs**: `backend/source/master/profile_regions.csv`, `profile_sectors.csv`, `profile_company_types.csv`, `profile_job_roles.csv`, `business_unit.csv`, `commodities.csv`
  - **Backend**: `backend/models/profile_dropdown_option.py`, `backend/models/business_unit.py`, `backend/models/commodity.py`, `backend/models/__init__.py`, `backend/models/user_profile.py`, `backend/models/user.py`, `backend/alembic/versions/*`, `backend/seeder/profile_dropdowns.py`, `backend/seeder/business_unit.py`, `backend/seeder/commodity.py`, `backend/seed_master.sh`, `backend/core/config.py`, `backend/db/academy/crud_profile.py`, `backend/routes/user.py`
  - **Frontend**: `frontend/src/store/static.js`, `frontend/src/pages/login/components/ProfileFormFields.js`, `frontend/src/pages/login/utils.js`, `frontend/src/pages/login/InvitationRegister.js`, `frontend/src/pages/academy/components/AdditionalInfoCard.js`, `frontend/src/pages/academy/components/MultiTagSelector.js`, `frontend/src/pages/academy/MyProfilePage.js`, `frontend/src/components/profile/IncompleteProfileAlert.js`, `frontend/src/pages/admin/users/UserForm.js`, `frontend/src/pages/cases/components/CaseForm.js`
- **When**: Seeder runs via `./dc.sh exec backend ./seed_master.sh` or `python -m seeder.profile_dropdowns` / `python -m seeder.business_unit` / `python -m seeder.commodity`; `generate_config_file()` runs on seeder completion and backend startup (`backend/main.py`).
- **Why**: Aligns toolkit onboarding & learner analytics with IDH's exact taxonomy without breaking legacy IDC cases (`commodity` FKs via soft-deactivation `is_active=false`), IDC admin permissions (`business_unit` FKs via `is_active=false`), or benchmark zones (`region` FKs), while keeping a single source of truth for both Commodities and IDH Business Units across IDC and Academy.
- **How**: Four 3-column `profile_*.csv` files + updated `business_unit.csv` & `commodities.csv` (`is_active`) → seeders upsert `profile_dropdown_option`, `business_unit`, & `commodity` → `generate_config_file()` writes `window.master` → `static.js` hydrates `PRESET_*` (filtering active `business_units`), active `commodityNameOptions` / `commodityOptions` / `focusCommodityOptions`, and `countryNameOptions` → forms validate & submit extended `user_profile` payload.

### 1b. Domain Glossary (Ubiquitous Language)
| Term | Exact Codebase Identifier | Meaning & Guardrail |
| :--- | :--- | :--- |
| **Benchmark Region** | `Region` (`region` table, `backend/source/master/regions.csv`) | Sub-national agricultural zones (e.g., `"Cocoa growing regions / South Bahia"`). **Never** mix with Profile Primary Region. |
| **IDC & Profile Commodity (Shared)** | `Commodity` (`commodity` table, `backend/source/master/commodities.csv`) | Single source of truth for both IDC Case `focus_commodity` / `case_commodity` and Profile `commodities`. Deprecated items (`Corn`, `Nuts`, `Vegetables`, `Fruit trees`) stay in DB with `is_active=false` so legacy cases stay intact; new partner commodities (`1049..1082`) are `is_active=true`. |
| **IDH Business Unit (Shared)** | `BusinessUnit` (`business_unit` table, `backend/source/master/business_unit.csv`) | Single source of truth for both IDC `user_business_unit` permissions and Profile `idh_business_unit`. Legacy `1..8` stay in DB with `is_active=false`; new `9..23` are `is_active=true`. |
| **Profile Dropdown Option** | `ProfileDropdownOption` (`profile_dropdown_option` table) | Master lookup options for `category` ∈ `{"region", "sector", "company_type", "job_role"}`. |
| **Profile Country** | `UserProfile.countries` (`JSONB`, from `countries.csv`) | Multi-select country names (`209` countries from IDC); **never** filtered by `region_name`. |
| **Job Role vs. System Role** | `UserProfile.job_role` vs. `User.role` | Functional role (`Sustainability / Impact`, `Finance`, etc.) vs. RBAC permission role (`super_admin`, `admin`, `user`). Never conflate. |
| **IDH Staff Learner** | `is_idh_staff(email, user_type, company_name)` / `isIdhLearner(...)` | `user_type == "internal"` OR email ends with `@idhtrade.org` or `@idh.org` OR exact trimmed case-insensitive `company_name == "IDH"` (never grants RBAC permissions; controls only `idh_business_unit` profile eligibility). |
| **Self-Reported Organisation** | `UserProfile.company_name` (`academy_company` in Admin DTOs) | Free-text string typed by the user on sign-up/profile; **never** creates rows in `company`. |
| **Official IDC Company** | `Company` (`company` table, `User.company` FK) | Tenant entity owning IDC cases and permissions, linked exclusively by IDH Admins. |

---

## 2. Current Implementation Audit & Zero-Duplication Matrix

| Requirement / Element | Existing Codebase Asset | Current Status | Delta Action Required | Anti-Duplication Guardrail |
| :--- | :--- | :--- | :--- | :--- |
| **Master Config Bridge** | `backend/core/config.py` | Generates `config.min.js` with `countries`, `currencies`, `commodity_categories`, `business_units` | Include `is_active` in `business_units` and `commodity_categories[*].commodities`; add `profile_regions`, `profile_sectors`, `profile_company_types`, `profile_job_roles` via `json.dumps()` + CSV fallback | **DO NOT** create a new runtime HTTP endpoint for static dropdown strings; reuse `window.master`. |
| **Frontend Preset Store** | `frontend/src/store/static.js` | Hardcodes `PRESET_COMPANY_TYPES`, `PRESET_SECTORS`, `PRESET_REGIONS`; derives `commodityNameOptions` from IDC `commodities` | Hydrate 4 `profile_*` lists from `window.master` with `DEFAULT_PRESET_*` fallbacks; derive `PRESET_IDH_BUSINESS_UNITS` from active `window.master.business_units`; filter `focusCommodityOptions`, `commodityOptions`, and sorted unique `commodityNameOptions` from active `commodities` (keeping full `commodities` for historical Case lookup); add `getOptionsWithInactiveFallback`, `countryNameOptions`, and `isIdhEmail(email)` | **DO NOT** duplicate commodity lists or break historical IDC Case commodity label rendering. |
| **Registration & Profile Fields** | `ProfileFormFields.js`, `AdditionalInfoCard.js`, `MultiTagSelector.js`, `MyProfilePage.js`, `InvitationRegister.js` | Missing `countries`, `job_role`, `idh_business_unit`; labels say `"Company name"`, `"Company type"`, `"Region"`, and `"Commodities"` | Rename to `"Organisation name"`, `"Organisation type"`, `"Primary region"`, and `"Main commodity(ies)"` (reusing `commodityNameOptions`); align My Profile `"Country"` & `"Main commodity(ies)"` on generic `MultiTagSelector` (renamed from `CommodityTagSelector`); add `"Job role"` (single) and conditional `"IDH Business Unit"` (optional, active `business_units`); keep `"Account role"` read-only in `MyProfilePage` | **DO NOT** overwrite `User.role` or duplicate `getOptionsWithFallback`; reuse `static.js` helpers and `MultiTagSelector`. |
| **Admin Self-Reported Org & Legacy Fallbacks** | `backend/models/user.py`, `frontend/src/pages/admin/users/UserForm.js`, `frontend/src/pages/cases/components/CaseForm.js` | Missing `academy_company` on `Edit User`; `UserForm` & `CaseForm` lack inactive-option fallback for historical records | Add `academy_company` to `UserDetailDict` / `to_user_detail`; render `self-reported-org` on `UserForm.js`; apply `getOptionsWithInactiveFallback` to `UserForm.js` (`businessUnits`) and `CaseForm.js` (`focus_commodity` / `case_commodities`) | **DO NOT** make an extra API call to `/academy/profile` from `UserForm.js`; reuse one shared `getOptionsWithInactiveFallback` helper. |

---

## 3. Architecture Overview

1. **Track A — 4 Profile CSVs, Updated `business_unit.csv` & `commodities.csv` + Config Bridge**: Partner CSV lists populate `backend/source/master/profile_*.csv` + `business_unit.csv` (`is_active`) + `commodities.csv` (`is_active`) → seeders upsert PostgreSQL tables → `generate_config_file()` serializes `window.master` (including `is_active` flags on `business_units` & `commodity_categories` + `countries`) via `json.dumps()`.
2. **Track B — Extended User Profile & IDH Staff Guard**: Sign-up (`/register`), Invitation (`/invitation/:token`), and Profile (`/profile`) capture `countries` (`JSONB`), `job_role`, and conditional `idh_business_unit` (shown when `user.internal_user || isIdhEmail(email)`). Backend `is_idh_staff()` validates and nullifies `idh_business_unit` if submitted by external users.
3. **Track C — Admin Company Matching on Edit User**: `GET /user/{id}` returns `academy_company` from `user.profile.company_name`, allowing admins to match the official IDC `Company` on `/admin/user/:id`, while `UserForm.js` preserves legacy assigned business units on edit.

```mermaid
sequenceDiagram
    autonumber
    actor Author as "IDH / Developer"
    actor Learner as "Learner (IDH or External)"
    actor Admin as "IDH Admin"
    participant CSV as "4 profile_*.csv + business_unit.csv + commodities.csv + countries.csv"
    participant Seeder as "profile_dropdowns, business_unit & commodity seeders"
    participant Config as "config.py (window.master)"
    participant UI as "React Forms & UserForm"
    participant API as "FastAPI (Auth & Profile)"
    participant DB as "PostgreSQL"

    Note over Author,Config: Track A - Master CSV Dropdown Pipeline
    Author->>CSV: Maintains 4 profile_*.csv files + business_unit.csv + commodities.csv (is_active)
    Author->>Seeder: ./dc.sh exec backend ./seed_master.sh
    Seeder->>DB: Upsert profile_dropdown_option, business_unit, & commodity (with is_active)
    Seeder->>Config: generate_config_file() via json.dumps()
    Config-->>UI: Hydrates window.master (4 profile lists, active/inactive business_units & commodities, countries)

    Note over Learner,DB: Track B - Extended Profile & IDH Staff Guard
    Learner->>UI: Fills Primary region, Country (multi), Main commodity(ies) (multi), Job role, [+ IDH Business Unit if IDH email/internal]
    UI->>API: POST /user/register-academy or PUT /academy/profile
    API->>API: is_idh_staff(email, user_type) strips idh_business_unit if external
    API->>DB: Persist user_profile (region_name, countries, commodities, job_role, idh_business_unit)

    Note over Admin,DB: Track C - Admin Company Matching on Edit User
    Admin->>UI: Opens /admin/user/:id & toggles Grant IDC Access
    UI->>API: GET /user/:id -> user.to_user_detail (includes academy_company)
    API-->>UI: { ..., company: null, academy_company: "Unicef" }
    UI-->>Admin: Renders Self-reported organisation below IDC Company Select
```

---

## 4. Backend Implementation

### 4.1 Four Master Profile CSVs + Updated `business_unit.csv` & `commodities.csv` (`backend/source/master/`)
- **CSV Delimiter & Encoding Standard**: All 4 `profile_*.csv` files, `business_unit.csv`, and `commodities.csv` MUST use **comma-separated UTF-8 (`,`)** (note: IDC's existing `countries.csv` remains semicolon-delimited `;`). Seeders read with `encoding="utf-8-sig"` to tolerate Excel UTF-8 BOMs and fail fast with a clear column-mismatch error if a file is accidentally exported with `;`.
- **Schema**: Each `profile_*.csv` uses `id,name,order_index,is_active` (`order_index` optional — defaults to CSV row number `idx + 1`; `is_active` optional — defaults to `true`), while `business_unit.csv` and `commodities.csv` add `is_active`:

1. **`backend/source/master/profile_regions.csv`** (`11` items):
   - `Global`, `West Africa`, `East Africa`, `Southern Africa`, `Latin America & Caribbean`, `Southeast Asia`, `South Asia`, `East Asia`, `Europe`, `North America`, `Middle East & North Africa`.
2. **`backend/source/master/profile_sectors.csv`** (`8` items):
   - `Agriculture`, `Food & Beverage`, `Apparel & Textiles`, `Retail & Consumer Goods`, `Financial Services`, `Development & Philanthropy`, `Technology & Data`, `Other`.
3. **`backend/source/master/profile_company_types.csv`** (`9` items):
   - `Private Sector`, `NGO`, `Government / Public Sector`, `Cooperative / Farmer Organization`, `Research / Academia`, `Financial Institution`, `Multilateral / Donor`, `Consultancy`, `Other`.
4. **`backend/source/master/profile_job_roles.csv`** (`8` items — Partner Column F `Role`):
   - `Sustainability / Impact`, `Sourcing / Procurement`, `Programme / Project management`, `Monitoring, evaluation and learning`, `Research`, `Finance`, `Management / Leadership`, `Other`.
5. **`backend/source/master/business_unit.csv`** (`id,name,is_active` — Single Source of Truth for IDH Business Units):
   - Rows `1..8` (legacy IDC business units: `Agricommodities`, `Landscapes`, `Strategy and Insights`, `Textiles and Manufacturing`, `Farmfit Business Support`, `Farmfit Intelligence`, `Materials`, `Value Chain Transformation`) → `is_active=false` (preserves all existing `user_business_unit` FKs and historical IDC permissions).
   - Rows `9..23` (15 latest IDH Business Units from Partner Column G: `Africa Food System Transformation`, `(Business) Partnerships`, `Climate & Nature`, `Cocoa`, `Coffee`, `Cotton`, `Dutch Action Plan`, `IDH Solutions`, `Income, Jobs & GESI`, `India Market`, `IDH Invest`, `Knowledge & Data`, `LABS`, `Monitoring & Evaluation`, `Palm`) → `is_active=true`.
6. **`backend/source/master/commodities.csv`** (`id,group_id,name,group_name,is_active` — Single Source of Truth for IDC & Profile Commodities, `83` rows total: `79` active, `4` inactive):
   - **Soft-deactivated (`is_active=false`, 4 rows)**: `1035 Vegetables`, `1037 Nuts`, `1040 Corn`, `1046 Fruit trees` (preserves all existing IDC Case FKs).
   - **Renamed (`is_active=true`)**: `1012 Pepper` → `Bell pepper / capsicum`, `1039 Sugar snaps` → `Peas (sugar snap, mangetout)`.
   - **Existing Livestock/Timber retained active (`is_active=true`)**: `1008 Pigs`, `1009 Chickens`, `1018 Trees for timber`, `1043 Cattle`, `1044 Bees`, `1048 NTFP`.
   - **New Partner Commodities appended (`id 1049..1082`, `is_active=true`, 34 rows, deduplicating `Groundnut`/`Peanut` → `Groundnut / peanut`)**:
     - `100 Crop` (`29`): `Banana`, `Barley`, `Berries`, `Cardamom`, `Chickpea`, `Cinnamon`, `Citrus (orange, lemon, lime)`, `Cloves`, `Coconut`, `Cowpea`, `Cut flowers`, `Garlic`, `Grapes`, `Green / French beans`, `Groundnut / peanut`, `Hibiscus`, `Lentil`, `Nutmeg`, `Papaya`, `Passion fruit`, `Pigeon pea`, `Rapeseed / canola`, `Rooibos`, `Sesame`, `Shea`, `Sugarcane`, `Sweet potato`, `Teff`, `Yam`.
     - `101 Aquaculture` (`1`): `Pangasius`.
     - `102 Livestock` (`3`): `Dairy / milk`, `Honey`, `Poultry / eggs`.
     - `103 Timber` (`1`): `Timber / forestry products`.
7. **Country List**: Reuses existing `backend/source/master/countries.csv` (`209` countries) already exposed via `window.master.countries`.

### 4.2 Database Models & Migrations
- **Model File 1**: `backend/models/profile_dropdown_option.py` (registered in `backend/models/__init__.py`)
  - Table: `profile_dropdown_option`
  - Columns:
    - `id`: `Integer`, `primary_key=True`, `autoincrement=True`
    - `category`: `String(50)`, `nullable=False`, `index=True` (`"region"`, `"sector"`, `"company_type"`, `"job_role"`)
    - `csv_id`: `Integer`, `nullable=False`
    - `name`: `String(125)`, `nullable=False`
    - `order_index`: `Integer`, `nullable=False`, `default=0`
    - `is_active`: `Boolean`, `nullable=False`, `default=True`, `server_default=sa.text("true")`
  - Constraints:
    - `UniqueConstraint("category", "csv_id", name="uq_profile_dropdown_category_csv_id")`
    - `UniqueConstraint("category", "name", name="uq_profile_dropdown_category_name")`
- **Model File 2**: `backend/models/business_unit.py`
  - Add `is_active = Column(Boolean, nullable=False, default=True, server_default=sa.text("true"))` to `BusinessUnit`.
  - Update `BusinessUnitDict`, `BusinessUnit.__init__`, `BusinessUnit.serialize`, and `BusinessUnitBase` to include `is_active: bool`.
- **Model File 3**: `backend/models/commodity.py`
  - Add `is_active = Column(Boolean, nullable=False, default=True, server_default=sa.text("true"))` to `Commodity`.
  - Update `CommodityDict`, `SimplifiedCommodityDict`, `Commodity.__init__`, `Commodity.serialize`, `Commodity.simplify`, and `CommodityBase` to include `is_active: bool` (so `CommodityCategory.serialize_with_commodities` exposes `is_active` inside `window.master.commodity_categories`).
- **Model File 4**: `backend/models/user_profile.py`
  - Add new nullable/defaulted columns (preserving existing rows seamlessly):
    - `countries = Column(pg.JSONB, nullable=False, default=list, server_default="[]")`
    - `job_role = Column(String(100), nullable=True)`
    - `idh_business_unit = Column(String(125), nullable=True)`
  - Add inline legacy comment above `UserProfile.region_id` noting it is unused/legacy (points to sub-national benchmark `region.id`) while `region_name` holds Primary Region.
  - Update `UserProfileDict`, `UserProfile.__init__`, `to_dict()`, `UserProfileBase`, and `UserProfileUpdatePayload` to include `countries: List[str]`, `job_role: Optional[str]`, and `idh_business_unit: Optional[str]`.
- **Migration Files**:
  1. `backend/alembic/versions/2026_12_08_0900-f6a7b8c9d0e1_create_profile_dropdown_option_table.py` (`down_revision = "e5f6a1b2c3d4"`) — idempotent `inspector.has_table("profile_dropdown_option")` guard.
  2. `backend/alembic/versions/2026_12_08_0905-a7b8c9d0e1f2_add_country_role_bu_to_user_profile.py` (`down_revision = "f6a7b8c9d0e1"`) — idempotent `inspector.get_columns(...)` checks adding `countries`, `job_role`, `idh_business_unit` to `user_profile` and `is_active` (`Boolean`, `server_default=sa.text("true")`) to `business_unit` and `commodity`.
- **Architectural Design Rationale**:
  1. **Why 1 unified `profile_dropdown_option` table instead of 4 separate tables**:
     - **Identical flat schema**: `region`, `sector`, `company_type`, and `job_role` share the exact same structure (`category`, `csv_id`, `name`, `order_index`, `is_active`) with no category-specific columns or relational rules.
     - **DRY maintainability**: Requires 1 SQLAlchemy model, 1 migration, 1 seeder (`backend/seeder/profile_dropdowns.py`), and 1 loader loop (`backend/core/config.py`) instead of 4 duplicated stacks.
     - **Zero-migration extensibility**: Adding a future profile dropdown category only needs a new CSV file plus 1 mapping entry in `PROFILE_DROPDOWN_FILES` and `PROFILE_DROPDOWN_CONFIG_MAP`, with no new table or migration.
     - **Clean isolation from IDC core tables**: Keeps profile `Primary region` separate from IDC's sub-national benchmark `region` table (`regions.csv`), while `business_unit` and `commodity` stay in their existing FK-referenced tables used by IDC cases and user permissions.
     - **Author-friendly CSV separation**: Keeping 4 separate `profile_*.csv` files lets non-technical maintainers edit lists in Excel without managing a `category` column.
     - **When to split**: Only extract a category into its own table if it later requires custom attributes, parent-child hierarchy, or mandatory relational FKs.
  2. **Why `user_profile` stores selected values as strings / JSONB string arrays (not FKs)**:
     - **Backwards compatibility**: Matches existing `user_profile` columns (`company_type`, `sector`, `region_name`, `commodities`) and Academy API contracts without requiring a lossy legacy data-backfill migration.
     - **Resilience to CSV edits**: Future label updates or soft-deactivations (`is_active=false`) never break historical user profiles (`getOptionsWithFallback` and `MultiTagSelector` preserve saved labels).
     - **Simpler multi-select & exports**: `countries` and `commodities` stay flat JSONB arrays without extra join tables.

### 4.3 Seeders & `config.min.js` Generation
- **Excel-Safe Seeder & `--dry-run` Contract** (shared across `profile_dropdowns.py`, `business_unit.py`, and `commodity.py`):
  - Read CSVs using `pd.read_csv(..., encoding="utf-8-sig")` so Excel UTF-8 BOM (`\ufeff`) never breaks column headers.
  - Validate required columns upfront (failing with a descriptive message if missing, e.g., when Excel exports with `;` instead of `,`) and reject duplicate names/IDs before DB writes.
  - Support `--dry-run` CLI flag to print `added / updated / deactivated` counts without committing changes to PostgreSQL or rewriting `config.min.js`.
- **Seeder File 1**: `backend/seeder/profile_dropdowns.py` (appended to `backend/seed_master.sh`)
  - Maps all 4 categories (`"region"`, `"sector"`, `"company_type"`, `"job_role"`) to `profile_*.csv`.
  - Strips whitespace, skips blank rows, auto-fills `order_index = row_index + 1` when omitted, upserts by `(category, csv_id)`, **soft-deactivates** (`is_active=False`) rows omitted from the CSV for that category (never hard-deleting, keeping consistency with `business_unit` and `commodity`), commits (unless `--dry-run`), and calls `generate_config_file()`.
- **Seeder File 2**: `backend/seeder/business_unit.py`
  - Reads `is_active` column from `business_unit.csv` (defaulting to `True` if column is omitted for backwards compatibility, parsing `"false"` / `0` / `False` cleanly), updates both `bu.name` and `bu.is_active` on upsert, supports `--dry-run`, and calls `generate_config_file()`.
- **Seeder File 3**: `backend/seeder/commodity.py`
  - Reads `is_active` column from `commodities.csv` (defaulting to `True` if omitted), updates `commodity.commodity_category`, `commodity.name`, and `commodity.is_active` on upsert, supports `--dry-run`, and calls `generate_config_file()`.
- **Config File**: `backend/core/config.py`
  - Helper `get_profile_dropdown_master(session)` queries active `ProfileDropdownOption` rows (`is_active == True`) ordered by `(order_index, id)` with direct CSV fallback when a category is unseeded.
  - Serializes `master` dictionary using `json.dumps(...)` instead of Python `str({...})` so apostrophes/slashes/special characters never break JavaScript syntax.
  - `window.master.business_units` includes `{"id": bu.id, "name": bu.name, "is_active": bu.is_active}` (ordered by `id`).
  - `window.master.commodity_categories[*].commodities` includes `{"id": c.id, "name": c.name, "is_active": c.is_active}`.
  - Adds to `window.master`:
    - `profile_regions: string[]`
    - `profile_sectors: string[]`
    - `profile_company_types: string[]`
    - `profile_job_roles: string[]`

### 4.4 API Routes, Validation & Security Guards
- **IDH Staff Helper (`backend/models/user.py`)**:
  ```python
  IDH_EMAIL_DOMAINS = ("@idhtrade.org", "@idh.org")
  IDH_ORGANISATION_NAMES = ("idh",)

  def is_idh_organisation(company_name: Optional[str]) -> bool:
      return (company_name or "").strip().lower() in IDH_ORGANISATION_NAMES

  def is_idh_staff(
      email: Optional[str],
      user_type: Optional[UserType] = None,
      company_name: Optional[str] = None,
  ) -> bool:
      if user_type in (UserType.internal, UserType.internal.value):
          return True
      normalized = (email or "").strip().lower()
      if any(normalized.endswith(domain) for domain in IDH_EMAIL_DOMAINS):
          return True
      return is_idh_organisation(company_name)
  ```
- **Registration & Invitation (`backend/models/user.py`, `frontend/src/pages/login/`, `backend/routes/user.py`)**:
  - Extend `UserRegisterAcademy` and invitation profile completion payload with:
    - `countries: List[str]` (stripped, deduplicated)
    - `job_role: Optional[str]` (stripped, max 100)
    - `idh_business_unit: Optional[str]` (accepted/stored **only** if `is_idh_staff(email, user_type, company_name=profile.company_name)` is `True`; forced to `None` otherwise `[SEC]`).
- **Profile Update (`PUT /academy/profile` in `backend/db/academy/crud_profile.py`)**:
  - Persist cleaned `countries` (stripped, deduplicated list), `job_role`, and `idh_business_unit` (forced to `None` / cleared if `not is_idh_staff(user.email, user.user_type, company_name=profile.company_name)` `[SEC]`).
- **Admin User Detail (`GET /user/{user_id}` in `backend/models/user.py`)**:
  - Add `academy_company: Optional[str]` to `UserDetailDict` and `User.to_user_detail` populated from `self.profile.company_name if (hasattr(self, "profile") and self.profile) else None`.

---

## 5. Frontend Implementation

### 5.1 State Management & Preset Store (`frontend/src/store/static.js`)
- Preserve default arrays (`DEFAULT_PRESET_COMPANY_TYPES`, `DEFAULT_PRESET_SECTORS`, `DEFAULT_PRESET_REGIONS`, `DEFAULT_PRESET_JOB_ROLES`, `DEFAULT_PRESET_IDH_BUSINESS_UNITS`) for tests/offline fallbacks.
- Hydrate from `window.master`:
  - `PRESET_COMPANY_TYPES`, `PRESET_SECTORS`, `PRESET_REGIONS`, `PRESET_JOB_ROLES` from `window.master?.profile_*`
  - `PRESET_IDH_BUSINESS_UNITS` from `(window.master?.business_units || []).filter((bu) => bu.is_active !== false).map((bu) => bu.name)` (falling back to `DEFAULT_PRESET_IDH_BUSINESS_UNITS` when empty)
  - Keep full `commodities` array for legacy Case label lookup, derive `activeCommodities = commodities.filter((c) => c.is_active !== false)`, and update `focusCommodityOptions`, `commodityOptions`, and sorted unique `commodityNameOptions` to use `activeCommodities` (so Profile `"Main commodity(ies)"` and IDC Create Case share one single source of truth)
  - Export `getOptionsWithInactiveFallback(activeOptions, allOptions, selectedValues)` returning `activeOptions` plus any inactive option whose `value` is in `selectedValues` (used by `UserForm.js` for legacy inactive `business_units` and `CaseForm.js` for legacy inactive `commodities` when editing historical records)
  - `countryNameOptions` (from `window.master?.countries`, unique sorted country names `{ label, value }`)
- Export `isIdhEmail(email)`, `isIdhOrganisation(companyName)` (exact trimmed case-insensitive `"IDH"` match), and `isIdhLearner({ email, internalUser, companyName })` for live form conditional visibility across Sign-up, Invitation, and My Profile.
- Update `useCompanyNames()` (`ensureIdhCompanyOption`) in `frontend/src/pages/login/utils.js` so `"IDH"` is always included in Organisation name `AutoComplete` suggestions (even if missing from `/company/options`).

### 5.2 Registration, Invitation & Profile Forms
- **Sign-Up & Invitation (`frontend/src/pages/login/components/ProfileFormFields.js`, `frontend/src/pages/login/utils.js`, `frontend/src/pages/login/InvitationRegister.js`)**:
  - Update `PROFILE_FIELDS` in `utils.js` to include `"countries"`, `"job_role"`, `"idh_business_unit"`.
  - Rename labels:
    - `company_name` → `"Organisation name*"` (`ProfileFormFields.js`, `InvitationRegister.js`)
    - `company_type` → `"Organisation type*"` (Sign-up only)
    - `region_name` → `"Primary region*"` (single-select)
    - `commodities` → `"Main commodity(ies)*"` (`Select mode="multiple"`, `commodityNameOptions`, no cap)
  - Add fields:
    - `countries` → `"Country*"` (`Select mode="multiple"`, `countryNameOptions`, required min 1, **not** filtered by `Primary region`)
    - `job_role` → `"Role*"` (`Select`, `PRESET_JOB_ROLES`, required)
    - `idh_business_unit` → `"IDH Business Unit"` (`Select allowClear`, `PRESET_IDH_BUSINESS_UNITS`, **optional**, rendered ONLY when `isIdhUser` is true via watched `email`, watched `company_name`, or `internal_user`). When `isIdhUser` turns false, clear `idh_business_unit` so stale values are never submitted.
- **Shared Profile (`frontend/src/pages/academy/components/AdditionalInfoCard.js`, `MultiTagSelector.js`, `MyProfilePage.js`, `frontend/src/components/profile/IncompleteProfileAlert.js`)**:
  - Rename `"Company name"` → `"Organisation name"` (backed by `AutoComplete` with `useCompanyNames()` including `"IDH"`), `"Company type"` → `"Organisation type"`, `"Region"` → `"Primary region"`, and `"Commodities"` → `"Main commodity(ies)"`.
  - Render both `"Country"` (`countryNameOptions`, required min 1) and `"Main commodity(ies)"` (`commodityNameOptions`, required min 1) with the generalized `MultiTagSelector` component (checkbox + removable tags, preserving any legacy saved values missing from `optionList`).
  - Add `"Job role"` (single-select, required) and conditional `"IDH Business Unit"` (optional, visible when `isIdhLearner(...)` or official `idhCompanyName == "IDH"`). Clear `idh_business_unit` while editing when eligibility drops.
  - Rename the existing read-only RBAC `role` input label to `"Account role"` so it does not collide visually with `"Job role"`.
  - Keep `getOptionsWithFallback` for all single-selects.
  - Include `countries`, `job_role`, `idh_business_unit` in `MyProfilePage.js` form population, incomplete-profile detection (`MANDATORY_PROFILE_FIELDS` in `MyProfilePage.js` + `isUserProfileIncomplete` in `IncompleteProfileAlert.js` for `countries` and `job_role`), and `PUT /academy/profile` save payload.

### 5.3 Admin Edit User & Legacy IDC Case Fallbacks (`frontend/src/pages/admin/users/UserForm.js`, `frontend/src/pages/cases/components/CaseForm.js`)
- **`UserForm.js`**:
  - Build `businessUnitOptions` using `getOptionsWithInactiveFallback(...)` against `window.master.business_units` so new/edited users only see active partner units (`is_active !== false`), while any legacy inactive unit already assigned to the edited user stays visible with its human-readable name.
  - Capture `academy_company` from `GET /user/${userId}` into `selfReportedOrg` state and render `self-reported-org` inside `<Card title="Company">`:
    ```jsx
    {(academyMatch?.academy_company || selfReportedOrg) && (
      <p className="self-reported-org" data-testid="self-reported-org">
        Self-reported organisation:{" "}
        <strong>{academyMatch?.academy_company || selfReportedOrg}</strong>
      </p>
    )}
    ```
- **`CaseForm.js`**:
  - Use `getOptionsWithInactiveFallback(...)` for `focus_commodity` and `case_commodities` so editing an older IDC Case that previously referenced `Corn (1040)` or `Vegetables (1035)` still displays the commodity name cleanly instead of a raw ID, while preventing inactive commodities from being picked on new Cases.

---

## 6. Acceptance Criteria

### User Acceptance Criteria (UAC)
- [ ] **UAC-1.1**: Sign-up (`/register`), Invitation (`/invitation/:token`), and My Profile (`/profile`, `/academy/profile`) display `"Organisation name"`, `"Organisation type"` (Sign-up & My Profile), `"Primary region"` (single choice), `"Country"` (multi-select from all 209 IDC countries, unfiltered by region — matching the `"Main commodity(ies)"` `MultiTagSelector` on My Profile), `"Main commodity(ies)"` (multi-select without cap using the 79 active commodities from `commodities.csv`), `"Role"` / `"Job role"` (8 partner roles), and `"Sector"`.
- [ ] **UAC-1.2**: `"IDH Business Unit"` (15 active partner units, optional) is visible **only** to IDH internal/matching learners (`internal_user`, `@idhtrade.org` / `@idh.org` email, or exact `"IDH"` Organisation name) and hidden for external users.
- [ ] **UAC-1.3**: Updating any of the 4 `backend/source/master/profile_*.csv` files, `business_unit.csv` (`is_active`), or `commodities.csv` (`is_active`) and running the seeders updates the live dropdown options without touching React code or breaking existing IDC cases/business units; legacy saved user values still render via fallback.
- [ ] **UAC-1.4**: On **Edit User** (`/admin/user/:id`) and **Edit Case**, legacy inactive items (`business_units` or `commodities` with `is_active=false`) already saved on the record continue to display their human-readable names, while new selections only show active options; `UserForm.js` also displays `Self-reported organisation: <name>` in the `Company` card.

### Technical Acceptance Criteria (TAC)
- [ ] **TAC-1.1**: Both Alembic migrations (`profile_dropdown_option` table with `is_active`, and `user_profile` / `business_unit` / `commodity` column additions) are idempotent (`upgrade` / `downgrade` safe); `seeder.profile_dropdowns`, `seeder.business_unit`, and `seeder.commodity` read with `encoding="utf-8-sig"`, auto-fill `order_index`, soft-deactivate removed rows, and support `--dry-run`.
- [ ] **TAC-1.2**: `backend/core/config.py` uses `json.dumps()` for `var master=...;` to safely escape apostrophes, slashes, and UTF-8 characters.
- [ ] **TAC-1.3**: `[SEC]` Server-side `is_idh_staff()` guard strips/rejects `idh_business_unit` for external users across registration, invitation, and profile update endpoints; `UserProfile.job_role` never affects `User.role`.
- [ ] **TAC-1.4**: `./dc.sh exec backend pytest -v`, `./dc.sh exec backend flake8`, `./dc.sh exec frontend yarn test:ci`, `./dc.sh exec frontend yarn lint`, and `./dc.sh exec frontend yarn build` pass with `>= 80%` coverage on modified files.

---

## 7. Verification & Testing

### 7.1 Automated Tests (Docker Mandate)
All commands must be executed inside Docker via `./dc.sh exec`:
- **Backend Hermetic Tests** (`backend/tests/test_1038_profile_dropdowns.py`, `backend/tests/test_1031_academy_registration.py`, `backend/tests/test_1033_user_profile.py`):
  - Seeder upsert, ordering (`order_index` explicit & auto-assigned), UTF-8 BOM (`\ufeff`) handling, delimiter/missing-column validation, `--dry-run` non-persistence, and soft-deactivation (`is_active=False`) across all 4 `profile_*.csv` files, `seeder.business_unit` (`8` legacy `false`, `15` new `true`), and `seeder.commodity` (`4` deprecated `false`, `79` active `true`).
  - `get_profile_dropdown_master()` active-only DB read + CSV fallback + `json.dumps` quote safety, and `window.master.business_units` / `commodity_categories` `is_active` payload.
  - `is_idh_staff()` server-side enforcement: `@idhtrade.org`, `@idh.org`, and `user_type=internal` retain `idh_business_unit`; external domains have `idh_business_unit` cleared to `None`.
  - `countries` (`JSONB`) and `job_role` persistence on register, invitation, and `PUT /academy/profile`.
  - `GET /user/{id}` returns `academy_company` from `UserProfile.company_name`.
- **Frontend Unit Tests**:
  - `frontend/src/store/__tests__/staticProfilePresets.test.js`: verifies all 4 `window.master.profile_*` overrides, active-only `PRESET_IDH_BUSINESS_UNITS` filtering, active-only `commodityNameOptions` / `commodityOptions` / `focusCommodityOptions` filtering (while preserving full `commodities`), `getOptionsWithInactiveFallback`, defaults fallback, `countryNameOptions`, `isIdhEmail`, and `getOptionsWithFallback`.
  - `frontend/src/pages/login/__tests__/Register.test.js`, `InvitationRegister.test.js`: verifies `"Primary region"`, `"Main commodity(ies)"`, `"Country"` multi-select, `"Role"`, and conditional `"IDH Business Unit"` visibility on IDH vs non-IDH email.
  - `frontend/src/pages/academy/__tests__/MyProfilePage.test.js`: verifies extended fields load, validate, save, and hide `"IDH Business Unit"` for externals.
  - `frontend/src/pages/admin/users/__tests__/UserForm.test.js` & `CaseForm` tests: verifies `Self-reported organisation` renders on Edit User and inactive legacy `business_unit` / `commodity` stays readable when already assigned.
- **Commands**:
  - `./dc.sh exec backend pytest -v`
  - `./dc.sh exec backend flake8`
  - `./dc.sh exec frontend yarn test:ci`
  - `./dc.sh exec frontend yarn lint`
  - `./dc.sh exec frontend yarn build`

### 7.2 Manual Verification Steps
1. Run `./dc.sh exec backend alembic upgrade head` and `./dc.sh exec backend ./seed_profile_dropdowns.sh --dry-run` (to preview commodity, business unit, and profile dropdown changes without running unrelated seeders in `seed_master.sh`), then re-run `./dc.sh exec backend ./seed_profile_dropdowns.sh`.
2. Open `/register`, enter a non-IDH email (`jane@coop.org`) and verify `"IDH Business Unit"` is hidden, `"Country"` allows multi-select across any regions, and `"Main commodity(ies)"` allows unlimited selections from the 79 active commodities.
3. Change email on `/register` to `staff@idhtrade.org` (and test an internal user on `/profile`) and verify `"IDH Business Unit"` appears with the 15 active partner units.
4. Open `/admin/user/:id` for an Academy-only user with a self-reported `company_name`, toggle **Grant IDC Access**, and verify `Self-reported organisation: <name>` appears in the `Company` card.

### 7.3 Data Maintenance Runbook (Future CSV Updates)
1. **Edit Comma-Separated UTF-8 CSV & Dry-Run**: Update the relevant CSV (`profile_*.csv`, `business_unit.csv`, or `commodities.csv` using `,` delimiter — mark deprecated entries `is_active=false` rather than deleting rows tied to legacy Cases/Users), then preview diffs with `--dry-run`:
   - `./dc.sh exec backend ./seed_profile_dropdowns.sh --dry-run` (or individual seeder flags)
2. **Apply to Database**: Re-run `./dc.sh exec backend ./seed_profile_dropdowns.sh` (or `./seed_master.sh` for full master seed), which also regenerates `config.min.js` locally.
3. **Refresh Staging / Production Pods (K8s)**: Because `window.master` is served from `config.min.js` generated on backend startup (`backend/main.py`), trigger a backend deployment rollout restart in staging/prod after seeding so all live pods serve the updated `config.min.js` immediately. *(Existing user profile text values outside the updated CSV remain safely visible via `getOptionsWithFallback`.)*

---

## 8. Epic & Vibe Coding Estimation ⏱️

> Break complex tasks into atomic units (≤4h each) using the 3-part breakdown: **Vibe Coding (Dev)** + **Automated Testing** + **QA & Review** = **Total Est. Time**.

- **Confidence Level**: High
- **Dependencies**: None (all 4 `profile_*.csv` lists, `business_unit.csv`, `commodities.csv`, and `countries.csv` are ready)

| Task ID | Component & Description | Vibe Coding (Dev) | Automated Testing | QA & Review | Total Est. Time | Priority |
| :--- | :--- | :---: | :---: | :---: | :---: | :--- |
| **T-001** | **4 Profile CSVs + `business_unit.csv` & `commodities.csv` (`is_active`) + DB Models + 2 Alembic Migrations**: Create `profile_*.csv` (regions, sectors, company_types, job_roles), update `business_unit.csv`/`BusinessUnit` & `commodities.csv`/`Commodity` (`is_active`), `ProfileDropdownOption` model (`is_active`), `UserProfile` (`countries`, `job_role`, `idh_business_unit`), and idempotent migrations | 40m | 20m | 15m | **75m (1.25h)** | Must Have |
| **T-002** | **Seeders (`utf-8-sig`, `--dry-run`, Soft-Deactivate) + `config.min.js` + Backend APIs & `is_idh_staff` Guard**: Implement `seeder/profile_dropdowns.py`, update `seeder/business_unit.py` & `seeder/commodity.py`, `seed_master.sh`, `config.py` (`json.dumps` + CSV fallback), `crud_profile.py`, `routes/user.py`, and `academy_company` in `User.to_user_detail` | 50m | 35m | 20m | **105m (1.75h)** | Must Have |
| **T-003** | **Frontend Preset Store + Auth/Profile Forms**: Hydrate `static.js` (`PRESET_*`, active `PRESET_IDH_BUSINESS_UNITS`, active `commodityNameOptions`/`commodityOptions`/`focusCommodityOptions`, `getOptionsWithInactiveFallback`, `countryNameOptions`, `isIdhEmail`) and update `ProfileFormFields.js`, `utils.js`, `InvitationRegister.js`, `AdditionalInfoCard.js`, `MultiTagSelector.js`, `MyProfilePage.js` | 50m | 35m | 20m | **105m (1.75h)** | Must Have |
| **T-004** | **Admin Edit User & Legacy Case Fallbacks**: Display `academy_company` in `UserForm.js` `Company` card and apply `getOptionsWithInactiveFallback` to `UserForm.js` (`businessUnits`) & `CaseForm.js` (`focus_commodity`/`case_commodities`) + tests | 25m | 20m | 10m | **55m (0.92h)** | Must Have |
| **Total** | **End-to-End Delivery** | **165m** | **110m** | **65m** | **340m (5.67h)** | — |

---

## 9. Implementation Checklist
- [ ] TDD Red-Green-Refactor followed
- [ ] Backend `pytest` & `flake8` clean
- [ ] Frontend `yarn test:ci`, `yarn lint`, & `yarn build` clean
- [ ] Feature spec in `docs/features/024_profile_dropdowns_master_csv_spec.md` and `task.md` synced
- [ ] Security audit verified (`is_idh_staff` server-side enforcement; `job_role` isolated from RBAC `User.role`; `json.dumps` config escaping)

---

## 10. Technical Audit (Phase 1 Research Findings)
- **Registration & Invitation Schemas (`backend/models/user.py`, `backend/routes/user.py`)**:
  - `UserRegisterAcademy` (`backend/models/user.py:601`) and `CompleteInvitationRequest` (`backend/models/user.py:671`) are validated and persisted in `backend/routes/user.py:462` (`POST /user/register-academy`) and `backend/routes/user.py:830` (invitation completion). Both handlers must persist `countries`, `job_role`, and `is_idh_staff`-gated `idh_business_unit`.
- **Commodity `is_active` Propagation (`backend/models/commodity_category.py`, `backend/models/commodity.py`)**:
  - `CommodityCategory.serialize_with_commodities` (`backend/models/commodity_category.py:61`) delegates directly to `c.simplify`. Adding `"is_active": self.is_active` to `Commodity.simplify` automatically includes `is_active` inside `window.master.commodity_categories` in `config.min.js`.
- **Profile Completeness Parity (`frontend/src/pages/academy/MyProfilePage.js`, `frontend/src/components/profile/IncompleteProfileAlert.js`)**:
  - `MANDATORY_PROFILE_FIELDS` (`MyProfilePage.js:29-35`) and `isUserProfileIncomplete` (`IncompleteProfileAlert.js:9-65`) must stay synchronized when adding mandatory `countries` and `job_role` checks.
- **Legacy Case Commodity Fallback (`frontend/src/pages/cases/components/CaseForm.js`)**:
  - `CaseForm.js` consumes `commodityOptions` (line `144` for secondary commodities) and `focusCommodityOptions` (line `652` for `focus_commodity`). Wrapping both with `getOptionsWithInactiveFallback` against watched form selections keeps legacy inactive IDs (`1035`, `1037`, `1040`, `1046`) readable on Case edit while hiding them for new Cases.
