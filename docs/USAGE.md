# ERP Lab — usage

Hands-on curriculum on your Frappe site: authors define tracks/tasks; trainees work in Desk (and locally), then **Run verifier** on **Lab Submission**. Install, roles, migrate: [OPERATOR.md](OPERATOR.md).

## Training Hub (`/training`)

Default: logged-in Desk users (guests are sent to login). Operators can turn on **optional guest curriculum read** in **Lab Settings** so anonymous visitors can browse **published** lessons on **active** tracks only (no submissions, no feedback, no Desk shortcuts). Build assets after UI changes: `bench build --app erp_lab`.

- **Getting started** — checklist (hub visit + pass the **first published lab** in your site’s curriculum order); hub visit recorded automatically (signed-in users only for checklist progress).
- **Search** — with an empty search box, the hub loads the full catalog. With text, the hub calls **full-text search** over lesson content (SQLite FTS; site operators must build the search index once — see [OPERATOR.md](OPERATOR.md)). Plain keywords still match task code, title, and track fields in the catalog view.
- **Continue learning** — opens the **lesson** for the next task not passed (same order as Desk).
- **Per track** — scenarios, tasks, prerequisites, resource links, status; primary action **Open lesson** (`/training/task/<task_code>`). The **Lab Task** DocType link is shown only to **Lab Author / Lab Admin / System Manager** (curriculum coaching), not to trainees.

### Lesson pages (`/training/task/<task_code>`)

Full **instructions** (markdown, sanitized HTML), **acceptance criteria**, **reference links**, **prerequisites** (linked to other lessons), **structured resources**, and **Desk shortcuts** (module list views, tree views) so you can do ERPNext/Frappe work in Desk, then return here.

**Your submission** on the same page: start or continue your **Lab Submission**, **Save**, mark **Submitted**, **Run verifier**, and read **checker output**. Trainees are not nudged toward the **Lab Task** or **Lab Submission** DocType forms; coaches still see optional Desk links. **Simple mode** (default) hides author-only verifier metadata; turn it off to see expected DocType/Page hints and verifier path.

**Lesson feedback** — after the main content, optional **Rate this lesson** (stars + short comment) for coaches; one row per user per task.

**Draft vs published** — **Lab Task** **Portal status** controls visibility on the Training Hub: **Draft** tasks are hidden from trainees and guests; **Lab Author** / **System Manager** (and the same cohort that can edit curriculum) still see them in the portal.

**Analytics (lightweight)** — the hub and lesson pages send coarse **hub_view**, **lesson_view**, and **lesson_leave** events (with approximate dwell time on leave). Events are stored in **Lab Training Event**; coaches can aggregate via Desk or `get_training_activity_summary`. This is best-effort telemetry, not an audit log; discuss retention and privacy with your organization.

Shortcut: **ERP Lab** workspace → Training Hub.

## Typical flow

1. Open **`/training`** → **Open lesson** on a task (respect **Prerequisites** order).
2. Use **Desk** links from the lesson when the task tells you to change data, DocTypes, scripts, or reports.
3. On the lesson page, fill **Lab Submission** fields → **Save** → **Mark submitted** → **Run verifier** (or use **Lab Task** / **Lab Submission** in Desk if you prefer).
4. **Passed** / **Failed** / **Needs Review**; details in **Checker output** on the lesson or submission form.

**Permissions:** Trainees read curriculum only; hooks block curriculum writes even if permissions drift. Trainees edit **only their** submissions. **Lab Author** edits curriculum and can run verifier on any submission. **Lab Admin** — coaching/reports, read curriculum, no curriculum edits.

**Lab Settings:** email toggles for outcomes and prerequisite unlock. Legacy: `erp_lab_disable_submission_failed_email` in `site_config.json` disables Failed emails.

## DocTypes (quick reference)

| DocType | Role |
|---------|------|
| **Lab Track** | Chapter: ordering, active, curator playbook, canonical links. |
| **Lab Scenario** | Story/context: objectives, industry, fixtures; tasks may link here. |
| **Lab Task** | One assignment: code, type, instructions, **ERPNext module focus**, **skills**, verifier path (`erp_lab…`), optional expected DocType/Page names for artefact checks; child tables below. |
| **Lab Resource Line** | Per-task links: kind (e.g. **Video**), URL, coach notes. |
| **Lab Prerequisite Line** | Prior **Lab Task** that must be **Passed** before verify. |
| **Lab Submission** | Attempt: trainee, task, status, score, snippets, checker output. |

**Video:** add a resource row, Kind **Video**, paste watch URL; use coach notes for scope.

## Desk shortcuts

- **Lab Task** form (if you open it): trainees see **Open lesson (Training Hub)** first—use it to get the full guided page instead of reading the raw DocType.
- **Lab Submission** form: trainees get **Open lesson (Training Hub)** under View (not **Open lab task**). Coaches still get **Open lab task**.
- **Lab Task** list **Continue lab**: sends trainees to the next task’s **lesson** URL; coaches still open the Lab Task form.
- **Lab Task list:** `?lab_track=TRACK-CODE` (track **name**, e.g. `FOUNDATIONS`) filters by track.
- **Continue lab** (list) — first active-track task not passed (`get_my_lab_progress`).
- **New submission for me** / **My progress** / **Open lab task** / **Run verifier** — on task and submission forms.

## APIs (integrations)

| Callable | Purpose |
|----------|--------|
| `erp_lab.api.portal.get_portal_curriculum` | JSON curriculum; optional `q` filter; guest allowed when **Lab Settings** guest read is on |
| `erp_lab.api.portal_search.search_training` | SQLite FTS hits → task_code, title, snippet; guest allowed when guest read is on |
| `erp_lab.api.portal_lesson.get_portal_task_lesson` | Full lesson JSON + current user’s submission row; `simple_mode`; guest read strips submission |
| `erp_lab.api.portal_submission.ensure_my_lab_submission` | Create Draft submission for current user + task if missing |
| `erp_lab.api.portal_submission.save_my_lab_submission` | Save allowed fields + Draft/Submitted for own submission |
| `erp_lab.api.portal_feedback.submit_lab_lesson_feedback` | Upsert **Lab Lesson Feedback** for current user + task |
| `erp_lab.api.lab_progress.get_my_lab_progress` | Current user’s progress rows |
| `erp_lab.api.onboarding.touch_training_hub` | Record hub visit (Training Hub) |
| `erp_lab.api.portal_analytics.record_training_event` | Insert **Lab Training Event** (whitelisted; guests only when guest read is on, limited event types) |
| `erp_lab.api.coach_analytics.get_coach_dashboard_stats` | Coach summary metrics |
| `erp_lab.api.coach_analytics.get_training_activity_summary` | Coach-only aggregates from **Lab Training Event** |
| `erp_lab.api.lab_checker.run_lab_verifier` | Run checker for a submission |

## Authors: new verifiers

Implement callables under `erp_lab.verifiers` (`builtin`, `artefacts`, or new modules). **Verifier dotted path** on **Lab Task** must start with `erp_lab.`. Use **Expected custom DocType name** / **Expected Desk Page name** when checks need exact names. Constants: `erp_lab.constants`. Tests: [OPERATOR.md](OPERATOR.md).
