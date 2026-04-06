# ERP Lab — install & operations

## Install & migrate

Same requirements as Frappe (MariaDB, Redis). From the bench root:

```bash
bench start   # or ensure redis + mariadb are up
bench --site <yoursite> migrate
bench build --app erp_lab
```

Fresh install: `bench install-app erp_lab`, then `migrate` and `build` as above.

### Bootstrap on install / migrate

`erp_lab.setup.after_install` delegates to `erp_lab.setup.bootstrap.run_bootstrap()`, which runs **idempotent** phases in order: roles and Custom DocPerms, Lab Settings and stock fixtures, ERP Lab workspace shell (if missing), curriculum seed and upgrades, then a workspace layout patch. Re-running migrate is expected in production; steps create missing rows and patch layout but avoid duplicating named curriculum documents.

## What migrate creates

**DocTypes:** Lab Track, Lab Scenario, Lab Task (child tables: resources, prerequisites), Lab Submission, Lab Settings (Single), Lab Onboarding Progress, Lab Lesson Feedback, Lab Training Event.

| Role | Curriculum | Submissions | Notes |
|------|------------|-------------|--------|
| **Lab Trainee** | Read-only masters; report/export/import off on those DocTypes | Own rows only (`if_owner`); full CRUD | Permissions re-sync on every migrate |
| **Lab Author** | Full curriculum | Read all; no edit; **Run verifier** on any | |
| **Lab Admin** | Read + report/export | Read/export all | Coach APIs/reports; no curriculum edits |

### Where **Lab Admin** is enforced in code

Use this role for L&D or team leads who need **cohort visibility** but must **not** edit curriculum (unlike **Lab Author**).

- **Custom DocPerm** (migrate): read curriculum with report/export; read/export **Lab Submission**; read **Lab Settings** (see `erp_lab.setup.bootstrap`).
- **Coach-only APIs and actions:** `get_cohort_lab_progress`, `get_coach_dashboard_stats`, `run_lab_verifier` on others’ submissions, `trainer_set_submission_status` — same gate as Lab Author / System Manager in `lab_progress.py`, `coach_analytics.py`, `lab_checker.py`, `lab_trainer.py`.
- **Desk JS:** trainer buttons on **Lab Submission** (`lab_submission.js`).
- **Training Hub / lesson:** coach report links and optional **Curriculum (Desk)** / **Lab Task (Desk)** shortcuts (`training.py`, `training_lesson.py`, `training_hub.js`).
- **Script reports:** **Lab Progress By Trainee**, **Lab Learners At Risk** — role listed in each report JSON.
- **Not** a curriculum editor: `has_permission` / hooks still block writes unless **Lab Author** or **System Manager** (or **Administrator**).

**Lab Settings** DocType permissions include **Lab Author** + **System Manager** for write; **Lab Admin** gets **read** via Custom DocPerm only (cannot change email toggles).

**Workspace:** **ERP Lab** — shortcuts (Training Hub, Lab tasks, My submissions), link cards (masters, docs, coach reports). Layout is **patched on migrate** from code; heavy manual edits to the workspace may be overwritten.

**Website:** **`/training`** — hub (`training.py`, `training.html`). **`/training/task/<task_code>`** — lesson + in-portal submission UI (`training_lesson.py`, `training_lesson.html`); **`/training/track/<track_code>`** — track overview. Routes are in **`website_route_rules`** in `hooks.py`. By default only signed-in users see the hub; enabling **`Lab Settings` → Allow guest curriculum read** allows **Guest** to load those pages and whitelisted portal APIs for **published** tasks on **active** tracks only (no submissions). After changing routes or hooks, run **`bench clear-cache`**. Run **`bench build --app erp_lab`** after JS/CSS changes.

### Training Hub search index (SQLite FTS)

Curriculum full-text search uses Frappe’s SQLite search (`hooks.sqlite_search` → `erp_lab.search.lab_sqlite_search.LabSQLiteSearch`). After install or bulk curriculum changes, build or rebuild the index:

```bash
bench --site <yoursite> execute frappe.search.sqlite_search.build_index
```

If the index is missing, the hub search box shows a short admin hint instead of results.

### Guest curriculum read

- **Lab Settings** → **Allow guest curriculum read** (off by default). When on, **Guest** can read published curriculum JSON and lesson pages; submission and feedback APIs remain login-only.
- **Analytics:** guest sessions may still record **hub_view** / **lesson_view** / **lesson_leave** (see **Lab Training Event**). Disable guest read if you want no anonymous telemetry.

### Curriculum health and link audit

- **Report:** **Lab Curriculum Health** (Script Report) — inactive tracks, broken links, prerequisite issues, URL schemes, prerequisite cycle hints.
- **Link audit:** whitelisted method **`erp_lab.api.lab_link_audit.run_curriculum_link_audit`** (coach-only) — HTTP checks with short timeouts; results cached in **Lab Settings** `link_check_cache` JSON. Requires the Python **`requests`** package on the bench environment.

### Portal analytics

**Lab Training Event** stores coarse portal events. Coaches can use **`get_training_activity_summary`** or build reports in Desk. This is operational telemetry, not a compliance audit trail; align retention and notices with your privacy policy.

**Fixtures (best effort):** Item Group `ERP Lab Sandbox`, Item `LAB-STOCK-DEMO-01` (when defaults exist). Warehouse **ERP Lab Main Store** under default Company when present.

**Seeded tasks** (names in `erp_lab.constants`):

- **FOUNDATIONS:** LAB-001-HELLO, LAB-002-PREREQ  
- **STOCK-OPS:** LAB-003-STOCK-SCOUT, LAB-004-LAB-WAREHOUSE  
- **ACCOUNTS-LEDGER:** LAB-005-CHART-SCOUT  
- **MFG-INTRO:** LAB-006-BOM-INTRO  
- **FRAPPE-BUILD:** LAB-007-CUSTOM-DT (`Lab Custom Ticket`), LAB-008-DESK-PAGE (`erp-lab-build-page`)  
- **HRMS / CRM:** orientation labs when those apps are installed; module-specific labs auto-pass if the app is missing

## Empty ERP Lab workspace

1. `bench --site <site> migrate` (applies workspace content patch).
2. User needs Desk access and **Lab Task** read (e.g. **Lab Trainee**).

## Lab Settings & email

**Lab Settings** (Erp Lab): toggles for Failed / Passed / Needs Review / prerequisite-unlocked emails. Logic: `erp_lab/submission_notifications.py`. Site config **`erp_lab_disable_submission_failed_email`** still disables Failed emails if set.

## Trainee flow

1. Assign **Lab Trainee** + Desk access.
2. Open **`/training`** → **Open lesson** for each task (primary path). Desk list **Continue lab** and submission **View** go to the **lesson URL** for trainees, not the Lab Task form.
3. On the lesson page (or Desk submission form): fill work, **Submitted** → **Run verifier**.

**My progress** on a task uses `get_my_lab_progress`. Verifier path must be under `erp_lab.*`. **Expected custom DocType name** / **Expected Desk Page name** on the task drive artefact checks in `erp_lab.verifiers.artefacts`.

## Prerequisites

If a task has **Prerequisites**, every listed task must have a **Passed** submission for that user before **Run verifier** succeeds.

## Tests

```bash
bench --site <yoursite> run-tests --app erp_lab
```

## Extending curriculum

- Add tracks/scenarios/tasks in Desk or fixtures; set **Verifier dotted path** to `erp_lab…` callables in `erp_lab/verifiers/`.
- Shared seed names: `erp_lab.constants`.
