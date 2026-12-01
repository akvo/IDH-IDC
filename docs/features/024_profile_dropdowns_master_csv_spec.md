# [TLSA-017] Profile Dropdowns Master CSVs & Admin Company Matching — Feature Specification

> **GitHub Issue**: `#TBD` — `[TLSA-017] Profile Dropdowns Master CSVs & Admin Company Matching`  
> **Target Branch**: `feature/TBD-profile-dropdowns-master-csv`  
> **Status**: Approved — Ready for Implementation  
> **Related Prior Specs**:
> - `docs/features/021_shared_my_profile_page_spec.md` (`[TLSA-014]`)
> - `docs/features/022_getting_an_account_spec.md` (`[TLSA-015]`)
> - `docs/features/019_joint_admin_page_user_stats_spec.md` (`[TLSA-013]`)
>
> **Path & Folder Standard**:
> - Stored in `docs/features/024_profile_dropdowns_master_csv_spec.md`.
> - Uses strictly project-root-relative paths (`frontend/src/...`, `backend/...`, `docs/features/...`).

---

## 1. Overview & 5W1H Requirements Discovery

### Purpose & Key Principle
Per product stakeholder confirmation (Jildemarie Brouwer / IDH), User Profile **Region**, **Sector**, and **Company Type** dropdowns are distinct from sub-national Living Income Benchmark regions (`backend/source/master/regions.csv`) and must be maintained via **dedicated master CSV templates** seeded into PostgreSQL (ready for future Admin CRUD without code edits). Additionally, when an IDH Admin links an existing Academy user to an official IDC `Company` via **Edit User** (`/admin/user/:id`), the UI must surface the learner's self-reported organisation (`user_profile.company_name`) just as **Add User** (`/admin/user/new`) already does.

### 5W1H Analysis
- **Who**:
  - *IDH Knowledge / Platform Managers*: Updating macro-regions, sectors, and company types via clean CSV files without touching React code.
  - *IDH Platform Administrators*: Matching Academy learners' self-reported organisations to official IDC `Company` records when granting IDC access.
  - *Academy Learners & IDC Invitees*: Selecting profile attributes on `/register`, `/invitation/:token`, and `/profile` (`/academy/profile`).
- **What**:
  1. Three dedicated master CSV templates (`profile_regions.csv`, `profile_sectors.csv`, `profile_company_types.csv`) in `backend/source/master/`.
  2. PostgreSQL lookup table (`profile_dropdown_option`) + Alembic migration + idempotent seeder (`backend/seeder/profile_dropdowns.py`) wired into `backend/seed_master.sh`.
  3. Expose seeded options in `config.min.js` (`window.master.profile_regions`, `window.master.profile_sectors`, `window.master.profile_company_types`) via `generate_config_file()`, with safe fallback in `frontend/src/store/static.js`.
  4. Expose `academy_company` (`user.profile.company_name`) in `GET /user/{user_id}` (`UserDetailDict` / `to_user_detail`) and display `Self-reported organisation: <name>` inside the `Company` card on `frontend/src/pages/admin/users/UserForm.js` during **Edit User**.
- **Where**:
  - **Master CSVs**: `backend/source/master/profile_regions.csv`, `backend/source/master/profile_sectors.csv`, `backend/source/master/profile_company_types.csv`
  - **Backend**: `backend/models/profile_dropdown_option.py`, `backend/models/__init__.py`, `backend/models/user_profile.py`, `backend/alembic/versions/2026_12_01_0930-f6a7b8c9d0e1_create_profile_dropdown_option_table.py`, `backend/seeder/profile_dropdowns.py`, `backend/seed_master.sh`, `backend/core/config.py`, `backend/models/user.py`
  - **Frontend**: `frontend/src/store/static.js`, `frontend/src/pages/admin/users/UserForm.js`
- **When**: Seeder runs on master data updates (`./seed_master.sh` or `python -m seeder.profile_dropdowns`); `generate_config_file()` runs on seeder completion and backend startup (`backend/main.py`).
- **Why**: Decouples learner macro-regions from sub-national agricultural benchmark zones, lets IDH update pending dropdown lists via simple CSV drops, and closes the visibility gap when admins match companies on Edit User.
- **How**: Three 3-column CSVs (`id,name,order_index`) → `seeder.profile_dropdowns` upserts/syncs `profile_dropdown_option` by `category` → `generate_config_file()` injects arrays into `window.master` → `frontend/src/store/static.js` hydrates `PRESET_*` constants with fallback defaults.

### 1b. Domain Glossary (Ubiquitous Language)
| Term | Exact Codebase Identifier | Meaning & Guardrail |
| :--- | :--- | :--- |
| **Benchmark Region** | `Region` (`region` table, `backend/source/master/regions.csv`) | Sub-national agricultural zones (e.g., `"Cocoa growing regions / South Bahia"`). **Never** mix with Profile Regions. |
| **Profile Dropdown Option** | `ProfileDropdownOption` (`profile_dropdown_option` table) | Lookup options for `category` ∈ `{"region", "sector", "company_type"}` seeded from the 3 `profile_*.csv` files. |
| **Self-Reported Organisation** | `UserProfile.company_name` (`academy_company` in Admin DTOs) | Free-text string typed by the user on sign-up/profile; **never** creates rows in `company`. |
| **Official IDC Company** | `Company` (`company` table, `User.company` FK) | Tenant entity owning IDC cases and permissions, linked exclusively by IDH Admins. |

---

## 2. Current Implementation Audit & Zero-Duplication Matrix

| Requirement / Element | Existing Codebase Asset | Current Status | Delta Action Required | Anti-Duplication Guardrail |
| :--- | :--- | :--- | :--- | :--- |
| **Master Config Bridge** | `backend/core/config.py` | Generates `config.min.js` with `window.master` | Append `profile_regions`, `profile_sectors`, `profile_company_types` from `ProfileDropdownOption` (falling back to CSV if table is empty on fresh boot) | **DO NOT** create a new runtime HTTP endpoint just to fetch static dropdown strings; reuse `window.master`. |
| **Frontend Preset Constants** | `frontend/src/store/static.js` | Exports hardcoded `PRESET_COMPANY_TYPES`, `PRESET_SECTORS`, `PRESET_REGIONS`, and `getOptionsWithFallback` | Hydrate `PRESET_*` from `window.master?.profile_*` when non-empty, falling back to `DEFAULT_PRESET_*` | **DO NOT** touch `ProfileFormFields.js` or `AdditionalInfoCard.js` imports — keeping `PRESET_*` export names makes all forms consume CSV values automatically. |
| **Admin Self-Reported Org** | `backend/models/user.py`, `frontend/src/pages/admin/users/UserForm.js` | Works on `Add User` via `academyMatch.academy_company`; missing on `Edit User` (`GET /user/{id}`) | Add `academy_company: Optional[str]` to `UserDetailDict` / `to_user_detail`; render `self-reported-org` hint on `UserForm.js` when editing a user too | **DO NOT** make an extra API call to `/academy/profile` from `UserForm.js`; include `academy_company` directly in `to_user_detail`. |

---

## 3. Architecture Overview

1. **Track A — Master CSV Dropdown Pipeline**: IDH/developers update `profile_regions.csv`, `profile_sectors.csv`, or `profile_company_types.csv` in `backend/source/master/` → `seeder.profile_dropdowns` upserts/syncs `profile_dropdown_option` by `(category, csv_id)` → `generate_config_file()` writes `window.master.profile_regions`, `window.master.profile_sectors`, and `window.master.profile_company_types` into `config.min.js` → `frontend/src/store/static.js` hydrates `PRESET_*` with fallback defaults.
2. **Track B — Admin Company Matching on Edit User**: Admin opens `/admin/user/:id` → `GET /user/{id}` returns `UserDetailDict` including `academy_company` from `user.profile.company_name` → `UserForm.js` displays `Self-reported organisation: <name>` beneath the IDC `Company` selector (including when toggling **Grant IDC Access**).

```mermaid
sequenceDiagram
    autonumber
    actor IDH as "IDH / Developer"
    participant CSV as "3 Master CSVs (profile_*.csv)"
    participant Seeder as "seeder.profile_dropdowns"
    participant DB as "PostgreSQL (profile_dropdown_option)"
    participant Config as "config.py (config.min.js)"
    participant UI as "React Forms & Admin UserForm"

    Note over IDH,Config: Track A - Master CSV Dropdown Pipeline
    IDH->>CSV: Updates profile_regions.csv, profile_sectors.csv, or profile_company_types.csv
    IDH->>Seeder: ./dc.sh exec backend python -m seeder.profile_dropdowns
    Seeder->>DB: Upsert & sync options by category and csv_id, ordered by order_index
    Seeder->>Config: generate_config_file()
    Config->>DB: Query ordered ProfileDropdownOption rows
    Config-->>UI: Writes window.master profile_regions, profile_sectors, profile_company_types
    UI->>UI: static.js hydrates PRESET_* (with getOptionsWithFallback for legacy values)

    Note over IDH,UI: Track B - Admin Company Matching on Edit User
    IDH->>UI: Opens /admin/user/:id and views Company card or toggles Grant IDC Access
    UI->>DB: GET /user/:id -> user.to_user_detail (includes academy_company)
    DB-->>UI: Returns company and academy_company
    UI-->>IDH: Renders Self-reported organisation below IDC Company Select
```

---

## 4. Backend Implementation

### 4.1 Three Master CSV Templates (`backend/source/master/`)
Each CSV uses a clean 3-column schema (`id,name,order_index`) pre-populated with current defaults until IDH supplies final wording:

1. **`backend/source/master/profile_regions.csv`**:
   - Rows `1..11`: `Global`, `West Africa`, `East Africa`, `Southern Africa`, `Latin America & Caribbean`, `Southeast Asia`, `South Asia`, `East Asia`, `Europe`, `North America`, `Middle East & North Africa`.
2. **`backend/source/master/profile_sectors.csv`**:
   - Rows `1..8`: `Agriculture`, `Food & Beverage`, `Apparel & Textiles`, `Retail & Consumer Goods`, `Financial Services`, `Development & Philanthropy`, `Technology & Data`, `Other`.
3. **`backend/source/master/profile_company_types.csv`**:
   - Rows `1..9`: `Private Sector`, `NGO`, `Government / Public Sector`, `Cooperative / Farmer Organization`, `Research / Academia`, `Financial Institution`, `Multilateral / Donor`, `Consultancy`, `Other`.

### 4.2 Database Models & Migrations
- **Model File**: `backend/models/profile_dropdown_option.py` (registered in `backend/models/__init__.py`)
  - Table: `profile_dropdown_option`
  - Columns:
    - `id`: `Integer`, `primary_key=True`, `autoincrement=True`
    - `category`: `String(50)`, `nullable=False`, `index=True` (`"region"`, `"sector"`, `"company_type"`)
    - `csv_id`: `Integer`, `nullable=False` (maps to CSV `id` per category)
    - `name`: `String(125)`, `nullable=False`
    - `order_index`: `Integer`, `nullable=False`, `default=0`
  - Constraints:
    - `UniqueConstraint("category", "csv_id", name="uq_profile_dropdown_category_csv_id")`
    - `UniqueConstraint("category", "name", name="uq_profile_dropdown_category_name")`
- **Legacy Column Note (`backend/models/user_profile.py`)**:
  - Add an inline comment above `UserProfile.region_id` noting it is legacy/unused (points to sub-national benchmark `region.id`) and `region_name` is the canonical macro-region field populated from `profile_regions.csv` (no destructive column drop needed).
- **Migration File**: `backend/alembic/versions/2026_12_01_0930-f6a7b8c9d0e1_create_profile_dropdown_option_table.py`
  - `down_revision = "e5f6a1b2c3d4"`
  - Idempotent `inspector.has_table("profile_dropdown_option")` and index guards in `upgrade()` / `downgrade()`.

### 4.3 Seeder & `config.min.js` Generation
- **Seeder File**: `backend/seeder/profile_dropdowns.py` (invoked in `backend/seed_master.sh`)
  - Maps each `category` (`"region"`, `"sector"`, `"company_type"`) to its CSV file (`profile_regions.csv`, `profile_sectors.csv`, `profile_company_types.csv`).
  - Strips whitespace from `name`, skips blank rows, upserts rows per `(category, csv_id)`, removes stale rows omitted from the CSV for that `category`, commits cleanly, and calls `generate_config_file()`.
- **Config File**: `backend/core/config.py`
  - Helper `get_profile_dropdown_master(session)` queries `ProfileDropdownOption` ordered by `(order_index, id)`. If the table has no rows for a category (e.g., fresh container before `seed_master.sh`), falls back to reading the corresponding CSV directly so `config.min.js` is never empty.
  - Serializes `master` dictionary using `json.dumps(...)` instead of Python `str({...})` so apostrophes or UTF-8 characters in future IDH labels never corrupt JavaScript syntax.
  - Adds keys to `window.master`:
    - `profile_regions: string[]`
    - `profile_sectors: string[]`
    - `profile_company_types: string[]`

### 4.4 API Routes & Admin User Detail Payload
- **Model File**: `backend/models/user.py`
- **Affected Endpoint**: `GET /user/{user_id}` (`backend/routes/user.py`)
- Update `UserDetailDict` and `User.to_user_detail`:
  - Add `academy_company: Optional[str]` populated from `self.profile.company_name if (hasattr(self, "profile") and self.profile) else None`.
- **Response Payload Example (`200 OK`)**:
  ```json
  {
    "id": 142,
    "fullname": "Jane Doe",
    "email": "jane@coop.org",
    "role": "user",
    "all_cases": 0,
    "active": 1,
    "organisation": 1,
    "company": null,
    "academy_company": "Cooperative Farmers Union",
    "tags": [],
    "business_units": [],
    "cases": [],
    "user_type": "external_regular",
    "tools": ["academy"]
  }
  ```

---

## 5. Frontend Implementation

### 5.1 State Management & Preset Store (`frontend/src/store/static.js`)
- Preserve current arrays as `DEFAULT_PRESET_COMPANY_TYPES`, `DEFAULT_PRESET_SECTORS`, and `DEFAULT_PRESET_REGIONS`.
- Export `PRESET_COMPANY_TYPES`, `PRESET_SECTORS`, and `PRESET_REGIONS` resolved via helper:
  ```js
  const resolveMasterList = (masterList, fallback) =>
    Array.isArray(masterList) && masterList.length > 0 ? masterList : fallback;
  ```
- Zero changes needed in `frontend/src/pages/login/components/ProfileFormFields.js` or `frontend/src/pages/academy/components/AdditionalInfoCard.js`; `getOptionsWithFallback` continues to preserve legacy saved values if IDH renames CSV items later.

### 5.2 Pages & Components (`frontend/src/pages/admin/users/UserForm.js`)
- Capture `academy_company` from `GET /user/${userId}` into component state (e.g., `selfReportedOrg`, cleared cleanly when creating a new user or resetting).
- Update the `self-reported-org` element inside `<Card title="Company">`:
  ```jsx
  {(academyMatch?.academy_company || selfReportedOrg) && (
    <p className="self-reported-org" data-testid="self-reported-org">
      Self-reported organisation:{" "}
      <strong>{academyMatch?.academy_company || selfReportedOrg}</strong>
    </p>
  )}
  ```

---

## 6. Acceptance Criteria

### User Acceptance Criteria (UAC)
- [ ] **UAC-1.1**: Updating `profile_regions.csv`, `profile_sectors.csv`, or `profile_company_types.csv` and running the seeder updates dropdown choices across `/register`, `/invitation/:token`, and `/profile` (`/academy/profile`).
- [ ] **UAC-1.2**: If IDH renames or removes a dropdown option in the CSV later, existing users with a previously saved value still see their saved value displayed in their profile without data loss.
- [ ] **UAC-1.3**: When an IDH Admin opens **Edit User** (`/admin/user/:id`) and views the `Company` card (including when toggling **Grant IDC Access** on an Academy-only user), the learner's `Self-reported organisation` is displayed underneath the IDC Company selector.

### Technical Acceptance Criteria (TAC)
- [ ] **TAC-1.1**: `profile_dropdown_option` migration is idempotent (`upgrade` / `downgrade` safe) and `seeder.profile_dropdowns` handles updates, additions, and removals cleanly.
- [ ] **TAC-1.2**: `backend/core/config.py` uses `json.dumps()` for `var master=...;` to safely escape quotes/special characters in CSV labels.
- [ ] **TAC-1.3**: `./dc.sh exec backend pytest -v`, `./dc.sh exec backend flake8`, `./dc.sh exec frontend yarn test:ci`, `./dc.sh exec frontend yarn lint`, and `./dc.sh exec frontend yarn build` pass with `>= 80%` coverage on modified files.

---

## 7. Verification & Testing

### 7.1 Automated Tests (Docker Mandate)
All commands must be executed inside Docker via `./dc.sh exec`:
- **Backend Hermetic Tests** (`backend/tests/test_1038_profile_dropdowns.py`):
  - Seeder upsert, ordering (`order_index`), whitespace trimming, and stale-row removal across all 3 CSVs.
  - `get_profile_dropdown_master()` DB read + CSV fallback + `json.dumps` quote safety (e.g., `"Farmer's Co-op"`).
  - `GET /user/{id}` returns `academy_company` from `UserProfile.company_name` (`None` when profile absent).
- **Frontend Unit Tests**:
  - `frontend/src/store/__tests__/staticProfilePresets.test.js`: verifies `window.master.profile_*` override, empty-array fallback to defaults, and `getOptionsWithFallback` legacy value preservation.
  - `frontend/src/pages/admin/users/__tests__/UserForm.test.js`: verifies `Self-reported organisation` renders on Edit User when toggling **Grant IDC Access**.
- **Commands**:
  - `./dc.sh exec backend pytest -v`
  - `./dc.sh exec backend flake8`
  - `./dc.sh exec frontend yarn test:ci`
  - `./dc.sh exec frontend yarn lint`
  - `./dc.sh exec frontend yarn build`

### 7.2 Manual Verification Steps
1. Run `./dc.sh exec backend alembic upgrade head` and `./dc.sh exec backend python -m seeder.profile_dropdowns`.
2. Edit a row in `backend/source/master/profile_regions.csv`, re-run the seeder, hard-refresh `/register` and `/profile`, and verify the updated Region option appears.
3. Open `/admin/user/:id` for an Academy-only user with a self-reported `company_name`, toggle **Grant IDC Access**, and verify `Self-reported organisation: <name>` appears in the `Company` card.

---

## 8. Epic & Vibe Coding Estimation ⏱️

> Break complex tasks into atomic units (≤4h each) using the 3-part breakdown: **Vibe Coding (Dev)** + **Automated Testing** + **QA & Review** = **Total Est. Time**.

- **Confidence Level**: High
- **Dependencies**: None (pre-populated with current presets; ready for IDH's final CSV swap anytime)

| Task ID | Component & Description | Vibe Coding (Dev) | Automated Testing | QA & Review | Total Est. Time | Priority |
| :--- | :--- | :---: | :---: | :---: | :---: | :--- |
| **T-001** | **Master CSVs + DB Model + Alembic Migration**: Create `profile_regions.csv`, `profile_sectors.csv`, `profile_company_types.csv`, `ProfileDropdownOption` model, and migration | 25m | 15m | 10m | **50m (0.8h)** | Must Have |
| **T-002** | **Seeder + `config.min.js` Serialization + `to_user_detail`**: Implement `seeder/profile_dropdowns.py`, `seed_master.sh`, `config.py` (`json.dumps` + CSV fallback), and `academy_company` in `User.to_user_detail` | 30m | 25m | 15m | **70m (1.2h)** | Must Have |
| **T-003** | **Frontend `static.js` Hydration + `UserForm.js` Self-Reported Org**: Wire `window.master.profile_*` with fallback and display `academy_company` in Edit User `Company` card | 20m | 25m | 15m | **60m (1.0h)** | Must Have |
| **Total** | **End-to-End Delivery** | **75m** | **65m** | **40m** | **180m (3.0h)** | — |

---

## 9. Implementation Checklist
- [ ] TDD Red-Green-Refactor followed
- [ ] Backend `pytest` & `flake8` clean
- [ ] Frontend `yarn test:ci`, `yarn lint`, & `yarn build` clean
- [ ] Feature spec in `docs/features/024_profile_dropdowns_master_csv_spec.md` and `task.md` synced
- [ ] Security audit verified (no hardcoded secrets; inputs validated)
