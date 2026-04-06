### Erp Lab

Frappe/ERPNext lab app: **tracks**, **scenarios**, **tasks** (with resources and prerequisites), **submissions**, and **Python verifiers** from Desk.

**Roles:** **Lab Trainee** — do assignments; **Lab Author** — curriculum + run verifiers on any submission; **Lab Admin** — coaching/reports without editing curriculum (see [OPERATOR.md](docs/OPERATOR.md)).

**Docs:** [Usage & flow](docs/USAGE.md) · [Install & operations](docs/OPERATOR.md)

Seeded tracks include **FOUNDATIONS**, **STOCK-OPS**, **ACCOUNTS-LEDGER**, **MFG-INTRO**, **FRAPPE-BUILD**, plus optional **HRMS** / **CRM** orientation labs when those apps are installed. Artefact checks live in `erp_lab.verifiers.artefacts`.

**API (common):** `erp_lab.api.lab_progress.get_my_lab_progress` — summary for current user; `erp_lab.api.lab_checker.run_lab_verifier` — run the task checker.

### DocTypes

| DocType | Purpose |
|--------|---------|
| **Lab Track** | Curriculum area; curator notes; canonical links. |
| **Lab Scenario** | Business context, objectives, fixture notes. |
| **Lab Task** | Assignment; resources; prerequisites; verifier (`erp_lab…`). |
| **Lab Resource Line** | Child: title, kind (e.g. Video), URL, coach notes. |
| **Lab Prerequisite Line** | Child: prior **Lab Task** required before verify. |
| **Lab Submission** | Trainee work; snippets/artifacts; verifier output. |

### Install

```bash
cd $PATH_TO_YOUR_BENCH
bench get-app $URL_OF_THIS_REPO --branch develop   # or use local apps/erp_lab
bench install-app erp_lab
bench migrate
bench build --app erp_lab
```

Assign **Lab Trainee** (and Desk access). Open **`/training`** or the **ERP Lab** workspace. Details: [OPERATOR.md](docs/OPERATOR.md).

### Contributing

```bash
cd apps/erp_lab
pre-commit install
```

Hooks: ruff, eslint, prettier, pyupgrade.

### License

MIT
