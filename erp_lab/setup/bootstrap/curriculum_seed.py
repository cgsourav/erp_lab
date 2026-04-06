# Copyright (c) 2026, Unicom and contributors
# License: MIT. See license.txt

"""Seeded tracks, tasks, curriculum upgrades, and workspace link extensions. Idempotent."""

import json

import frappe

from erp_lab.constants import (
	LAB_EXPECT_CUSTOM_DOCTYPE,
	LAB_EXPECT_DESK_PAGE,
	LAB_FIXTURE_WAREHOUSE_NAME,
	LAB_SANDBOX_ITEM_CODE,
	LAB_SANDBOX_ITEM_GROUP,
)


def _ensure_demo_lab_content():
	if frappe.db.exists("Lab Track", "FOUNDATIONS"):
		return

	track = frappe.get_doc(
		{
			"doctype": "Lab Track",
			"track_code": "FOUNDATIONS",
			"title": "Frappe & ERPNext foundations",
			"description": (
				"<p>Orientation for developers: DocTypes, hooks, desk, and ERPNext modules — the base camp for every other track.</p>"
				"<p>Open each task via <strong>Open lesson</strong> on the Training Hub: you will see this track summary, the scenario story, learning objectives, then the lab assignment, resources, and your submission in one place. Use Desk when the instructions tell you to open forms, lists, or builders.</p>"
			),
			"sort_order": 10,
			"is_active": 1,
			"curator_playbook": "Week 1: complete LAB-001 and LAB-002 in order. Pair-read **Structured resources** on LAB-001 before the submission.",
			"canonical_links": "https://docs.frappe.io/framework/user/en/basics\nhttps://docs.erpnext.com/docs/user/manual/en/introduction",
		}
	)
	track.insert(ignore_permissions=True)

	scenario = frappe.get_doc(
		{
			"doctype": "Lab Scenario",
			"scenario_code": "HELLO-ERP",
			"title": "First sale in a greenfield company",
			"lab_track": track.name,
			"industry": "Generic retail",
			"difficulty": "Beginner",
			"sort_order": 1,
			"narrative": (
				"You join a company that just enabled **Stock** and **Selling**. Before touching the lab checklist, map how master data flows: Item and Warehouse define what can move; Customer and Sales Order (or direct invoice) start the revenue side; **Stock Ledger Entry** rows explain physical movement while GL entries capture valuation.\n\n"
				"In this track you are building a mental model only—your first submission is a written map, not a data migration."
			),
			"objectives": "<ul><li>Know where Item, Warehouse, Customer, and Sales Invoice fit.</li><li>Understand Stock Ledger vs accounting entries.</li><li>Locate official docs for Stock and Selling from the lesson page.</li></ul>",
			"constraints_and_assumptions": "- FIFO-oriented stock; single billing company.\n- No subcontracting or landed cost in this scenario.",
			"process_stakeholders": "- Ops: receipts and cycle counts.\n- Finance: invoicing, AR, period close.",
			"fixture_notes": (
				"Use a **training** company with Stock and Selling enabled. Explore standard DocTypes only unless the task asks for custom work."
			),
		}
	)
	scenario.insert(ignore_permissions=True)

	task = frappe.get_doc(
		{
			"doctype": "Lab Task",
			"task_code": "LAB-001-HELLO",
			"title": "Map the stack in your own words",
			"lab_track": track.name,
			"lab_scenario": scenario.name,
			"task_type": "Mixed",
			"difficulty": "Beginner",
			"sequence": 1,
			"estimated_hours": 1.0,
			"instructions": """1. List **five** ERPNext DocTypes you will touch for: create Item, receive stock, sell to customer, post invoice.
2. In **Lab Submission**, write your list in Solution notes and link any internal wiki URL in Artifact.
3. Run **Run verifier** (button or `erp_lab.api.lab_checker.run_lab_verifier`) after saving as Submitted.

Optional stretch: enable developer mode and locate the Python controller for **Sales Invoice**.""",
			"acceptance_criteria": "- Submission exists with status Submitted.\n- Verifier returns passed (ERPNext installed + substantive solution notes).",
			"verifier_dotted_path": "erp_lab.verifiers.builtin.verify_foundations_lab001",
			"erpnext_module": "Mixed",
			"skills_covered": "DocTypes, Stock/Selling mental model, desk navigation",
			"lab_resources": [
				{
					"title": "Frappe — DocTypes & metadata",
					"resource_kind": "Frappe Framework",
					"url": "https://docs.frappe.io/framework/user/en/basics/doctypes",
					"coach_notes": "Skim fields, controllers, and hooks mentally map to ERPNext docs.",
				},
				{
					"title": "ERPNext — Stock module",
					"resource_kind": "ERPNext module",
					"url": "https://docs.erpnext.com/docs/user/manual/en/stock",
					"coach_notes": "Item → Warehouse → Stock Entry / Receipt flow.",
				},
				{
					"title": "ERPNext — Selling",
					"resource_kind": "ERPNext module",
					"url": "https://docs.erpnext.com/docs/user/manual/en/selling",
					"coach_notes": "Customer to Sales Invoice linkage with stock.",
				},
			],
		}
	)
	task.insert(ignore_permissions=True)


def _ensure_stock_track_and_lab003():
	if frappe.db.exists("Lab Task", "LAB-003-STOCK-SCOUT"):
		return
	if not frappe.db.exists("Lab Track", "FOUNDATIONS") or not frappe.db.exists("Lab Task", "LAB-001-HELLO"):
		return

	if not frappe.db.exists("Lab Track", "STOCK-OPS"):
		track = frappe.get_doc(
			{
				"doctype": "Lab Track",
				"track_code": "STOCK-OPS",
				"title": "Stock & Item master (industrial depth)",
				"description": "<p>Hands-on Item master, UOM, and reading real ERPNext stock data. Builds on foundations.</p>",
				"sort_order": 20,
				"is_active": 1,
				"curator_playbook": "Ensure sandbox Item exists (migrate seeds LAB-STOCK-DEMO-01). Optional: open Stock Ledger for this item after a receipt drill.",
				"canonical_links": "https://docs.erpnext.com/docs/user/manual/en/stock/item\nhttps://docs.erpnext.com/docs/user/manual/en/stock/stock-ledger",
			}
		)
		track.insert(ignore_permissions=True)

	scenario_name = "STOCK-FLOOR"
	if not frappe.db.exists("Lab Scenario", scenario_name):
		sc = frappe.get_doc(
			{
				"doctype": "Lab Scenario",
				"scenario_code": "STOCK-FLOOR",
				"title": "3PL handoff and SKU truth",
				"lab_track": "STOCK-OPS",
				"industry": "Warehouse / distribution",
				"difficulty": "Intermediate",
				"sort_order": 1,
				"narrative": "Operations relies on a single **Item** master: wrong UOM or stock flag breaks WMS feeds and finance.",
				"objectives": "<ul><li>Open a real Item and explain stock vs non-stock behaviour.</li><li>Relate Item to future Stock Ledger entries.</li></ul>",
				"constraints_and_assumptions": "- Serialized/batch optional; focus on basic stock item.\n- Default UOM is Nos.",
				"process_stakeholders": "- Warehouse lead: master data quality.\n- ERP dev: validations and custom fields.",
				"fixture_notes": f"Sandbox item `{LAB_SANDBOX_ITEM_CODE}` is seeded when migrate runs (Item Group `{LAB_SANDBOX_ITEM_GROUP}`). If missing, create manually before running the verifier.",
			}
		)
		sc.insert(ignore_permissions=True)

	sc_row = frappe.db.get_value("Lab Scenario", {"scenario_code": "STOCK-FLOOR"}, "name")

	task = frappe.get_doc(
		{
			"doctype": "Lab Task",
			"task_code": "LAB-003-STOCK-SCOUT",
			"title": "Scout the sandbox Item master",
			"lab_track": "STOCK-OPS",
			"lab_scenario": sc_row,
			"task_type": "ERPNext Module",
			"difficulty": "Intermediate",
			"sequence": 1,
			"estimated_hours": 1.0,
			"erpnext_module": "Stock",
			"skills_covered": "Item master, UOM, is_stock_item, reading seeded fixtures",
			"instructions": f"""1. Open **Item** `{LAB_SANDBOX_ITEM_CODE}` in Desk (seeded by **erp_lab** after migrate when possible).
2. In your **Lab Submission** **Solution notes** (≥ 100 characters), include:
   - The exact item code `{LAB_SANDBOX_ITEM_CODE}`
   - **item_name**, **stock_uom**, and **is_stock_item** as shown on the form
   - One sentence on how this Item would appear in a stock-led transaction
3. Optional: paste a short **Python / JS / Jinja** sketch under **Python / JS / Jinja snippets** (e.g. `frappe.get_doc("Item", "{LAB_SANDBOX_ITEM_CODE}")`).
4. Set status **Submitted**, then **Run verifier**.""",
			"acceptance_criteria": f"- Prerequisite **LAB-001-HELLO** passed.\n- Notes reference `{LAB_SANDBOX_ITEM_CODE}` and pass automated checks.\n- Demo Item exists in database.",
			"verifier_dotted_path": "erp_lab.verifiers.builtin.verify_stock_scout_lab",
			"prerequisites": [{"prerequisite": "LAB-001-HELLO"}],
			"lab_resources": [
				{
					"title": "Item master (user manual)",
					"resource_kind": "ERPNext module",
					"url": "https://docs.erpnext.com/docs/user/manual/en/stock/item",
					"coach_notes": "Field-level depth for developers customizing Item.",
				},
				{
					"title": "Stock Ledger",
					"resource_kind": "ERPNext module",
					"url": "https://docs.erpnext.com/docs/user/manual/en/stock/stock-ledger",
					"coach_notes": "Connects Item to ledger rows after transactions.",
				},
				{
					"title": "Frappe — get_doc / ORM",
					"resource_kind": "Frappe Framework",
					"url": "https://docs.frappe.io/framework/user/en/api/document",
					"coach_notes": "Use in Server Scripts and custom app code.",
				},
			],
		}
	)
	task.insert(ignore_permissions=True)


def _ensure_extended_curriculum():
	"""Additional tracks: stock fixture warehouse, accounts, manufacturing, custom DocType + Desk Page."""
	_ensure_lab_task_lab004_warehouse()
	_ensure_accounts_ledger_track()
	_ensure_mfg_intro_track()
	_ensure_frappe_build_track()


def _ensure_lab_task_lab004_warehouse():
	if frappe.db.exists("Lab Task", "LAB-004-LAB-WAREHOUSE"):
		return
	if not frappe.db.exists("Lab Task", "LAB-003-STOCK-SCOUT"):
		return
	scn = frappe.db.get_value("Lab Scenario", {"scenario_code": "STOCK-FLOOR"}, "name")
	frappe.get_doc(
		{
			"doctype": "Lab Task",
			"task_code": "LAB-004-LAB-WAREHOUSE",
			"title": "Use the seeded lab warehouse",
			"lab_track": "STOCK-OPS",
			"lab_scenario": scn,
			"task_type": "ERPNext Module",
			"difficulty": "Intermediate",
			"sequence": 2,
			"estimated_hours": 0.75,
			"erpnext_module": "Stock",
			"skills_covered": "Warehouse master, company linkage, stock receipt mental model",
			"instructions": f"""1. Confirm **Warehouse** **{LAB_FIXTURE_WAREHOUSE_NAME}** exists for your default **Company** (created by erp_lab migrate when a company exists).
2. In **Solution notes** (≥60 characters), outline how you would post a **Stock Entry** (Material Receipt) into this warehouse for item `{LAB_SANDBOX_ITEM_CODE}`.
3. Set **Submitted** and **Run verifier**.""",
			"acceptance_criteria": "- Prerequisite **LAB-003-STOCK-SCOUT** passed.\n- Fixture warehouse present.\n- Notes describe receipt flow.",
			"verifier_dotted_path": "erp_lab.verifiers.artefacts.verify_lab_fixture_warehouse",
			"prerequisites": [{"prerequisite": "LAB-003-STOCK-SCOUT"}],
			"lab_resources": [
				{
					"title": "Warehouse",
					"resource_kind": "ERPNext module",
					"url": "https://docs.erpnext.com/docs/user/manual/en/stock/warehouse",
					"coach_notes": "Company-scoped warehouse naming.",
				},
				{
					"title": "Stock Entry",
					"resource_kind": "ERPNext module",
					"url": "https://docs.erpnext.com/docs/user/manual/en/stock/stock-entry",
					"coach_notes": "Material Receipt vs other purposes.",
				},
			],
		}
	).insert(ignore_permissions=True)


def _ensure_accounts_ledger_track():
	if frappe.db.exists("Lab Track", "ACCOUNTS-LEDGER"):
		return
	if not frappe.db.exists("Lab Task", "LAB-001-HELLO"):
		return

	track = frappe.get_doc(
		{
			"doctype": "Lab Track",
			"track_code": "ACCOUNTS-LEDGER",
			"title": "Accounts & chart depth",
			"description": "<p>Connect ERPNext accounting structure to how developers customize GL, COA, and postings.</p>",
			"sort_order": 30,
			"is_active": 1,
			"curator_playbook": "Use a real training company. Pair this block with a Journal Entry drill after COA reading.",
			"canonical_links": "https://docs.erpnext.com/docs/user/manual/en/accounts/chart-of-accounts\nhttps://docs.erpnext.com/docs/user/manual/en/accounts/journal-entry",
		}
	)
	track.insert(ignore_permissions=True)

	sc = frappe.get_doc(
		{
			"doctype": "Lab Scenario",
			"scenario_code": "ACC-MONTH-END",
			"title": "Month-end close pressure",
			"lab_track": "ACCOUNTS-LEDGER",
			"industry": "Corporate finance",
			"difficulty": "Intermediate",
			"sort_order": 1,
			"narrative": "Finance needs confidence that the **chart of accounts** and default accounts align before freeze.",
			"objectives": "<ul><li>Navigate COA for the default company.</li><li>Explain how Item/Stock posts touch GL at a high level.</li></ul>",
			"constraints_and_assumptions": "- Perpetual inventory may be enabled; focus on reading structure, not full close.",
			"process_stakeholders": "- Controller: COA integrity.\n- ERP dev: custom accounts and validations.",
			"fixture_notes": "Requires at least one **Company** and a populated chart (standard ERPNext setup).",
		}
	)
	sc.insert(ignore_permissions=True)

	frappe.get_doc(
		{
			"doctype": "Lab Task",
			"task_code": "LAB-005-CHART-SCOUT",
			"title": "Scout the chart of accounts",
			"lab_track": "ACCOUNTS-LEDGER",
			"lab_scenario": sc.name,
			"task_type": "ERPNext Module",
			"difficulty": "Intermediate",
			"sequence": 1,
			"estimated_hours": 1.25,
			"erpnext_module": "Accounts",
			"skills_covered": "COA, Account doc, company defaults",
			"instructions": """1. Open **Chart of Accounts** for your default **Company**.
2. In **Solution notes** (≥100 characters), name three **Account** types you see (e.g. Asset, Expense) and one account you would extend with a **Custom Field** for reporting.
3. Mention the word **account** explicitly.
4. **Submitted** → **Run verifier**.""",
			"acceptance_criteria": "- **LAB-001-HELLO** passed.\n- Active accounts exist for the company.\n- Notes meet length and content checks.",
			"verifier_dotted_path": "erp_lab.verifiers.artefacts.verify_chart_scout_lab",
			"prerequisites": [{"prerequisite": "LAB-001-HELLO"}],
			"lab_resources": [
				{
					"title": "Chart of Accounts",
					"resource_kind": "ERPNext module",
					"url": "https://docs.erpnext.com/docs/user/manual/en/accounts/chart-of-accounts",
					"coach_notes": "Tree, groups, ledgers.",
				},
				{
					"title": "Video — accounting overview (search ERPNext YouTube)",
					"resource_kind": "Video",
					"url": "https://www.youtube.com/c/ERPNextOfficial/videos",
					"coach_notes": "Pick one COA or accounts video relevant to your batch.",
				},
			],
		}
	).insert(ignore_permissions=True)


def _ensure_mfg_intro_track():
	if frappe.db.exists("Lab Track", "MFG-INTRO"):
		return
	if not frappe.db.exists("Lab Task", "LAB-001-HELLO"):
		return

	track = frappe.get_doc(
		{
			"doctype": "Lab Track",
			"track_code": "MFG-INTRO",
			"title": "Manufacturing & BOM",
			"description": "<p>BOM-centric view for developers extending production workflows.</p>",
			"sort_order": 40,
			"is_active": 1,
			"curator_playbook": "Confirm Manufacturing domain / BOM DocType exists on site before assigning.",
			"canonical_links": "https://docs.erpnext.com/docs/user/manual/en/manufacturing/bom\nhttps://docs.erpnext.com/docs/user/manual/en/manufacturing/work-order",
		}
	)
	track.insert(ignore_permissions=True)

	sc = frappe.get_doc(
		{
			"doctype": "Lab Scenario",
			"scenario_code": "MFG-LINE-A",
			"title": "Assembly line first BOM",
			"lab_track": "MFG-INTRO",
			"industry": "Discrete manufacturing",
			"difficulty": "Intermediate",
			"sort_order": 1,
			"narrative": "Engineering publishes a **BOM**; shop floor and finance consume it for material and cost.",
			"objectives": "<ul><li>Confirm BOM module is available.</li><li>Relate BOM to Item and stock movements.</li></ul>",
			"constraints_and_assumptions": "- Subcontracting out of scope for this lab.",
			"process_stakeholders": "- Manufacturing engineer: BOM accuracy.\n- ERP dev: custom fields, validations, reports.",
			"fixture_notes": "ERPNext with **BOM** DocType (Manufacturing).",
		}
	)
	sc.insert(ignore_permissions=True)

	frappe.get_doc(
		{
			"doctype": "Lab Task",
			"task_code": "LAB-006-BOM-INTRO",
			"title": "BOM module readiness",
			"lab_track": "MFG-INTRO",
			"lab_scenario": sc.name,
			"task_type": "ERPNext Module",
			"difficulty": "Intermediate",
			"sequence": 1,
			"estimated_hours": 1.0,
			"erpnext_module": "Manufacturing",
			"skills_covered": "BOM DocType, Work Order link (conceptual)",
			"instructions": """1. Search Desk for **BOM** (DocType list or Awesomebar).
2. In **Solution notes** (≥80 characters), explain in your own words what a BOM is in ERPNext and one field you would customize as a developer. Use the word **bom** (any case).
3. **Submitted** → **Run verifier**.""",
			"acceptance_criteria": "- **LAB-001-HELLO** passed.\n- BOM DocType present.\n- Notes reference BOM.",
			"verifier_dotted_path": "erp_lab.verifiers.artefacts.verify_bom_module_lab",
			"prerequisites": [{"prerequisite": "LAB-001-HELLO"}],
			"lab_resources": [
				{
					"title": "BOM user manual",
					"resource_kind": "ERPNext module",
					"url": "https://docs.erpnext.com/docs/user/manual/en/manufacturing/bom",
					"coach_notes": "Operations + developer lens.",
				},
				{
					"title": "Manufacturing module index",
					"resource_kind": "ERPNext module",
					"url": "https://docs.erpnext.com/docs/user/manual/en/manufacturing",
					"coach_notes": "Breadth after depth on BOM.",
				},
			],
		}
	).insert(ignore_permissions=True)


def _ensure_frappe_build_track():
	if frappe.db.exists("Lab Track", "FRAPPE-BUILD"):
		return
	if not frappe.db.exists("Lab Task", "LAB-002-PREREQ"):
		return

	track = frappe.get_doc(
		{
			"doctype": "Lab Track",
			"track_code": "FRAPPE-BUILD",
			"title": "Frappe build skills (DocType + Desk Page)",
			"description": "<p>Hands-on custom DocType and Desk Page with automated checks on real metadata.</p>",
			"sort_order": 50,
			"is_active": 1,
			"curator_playbook": "Developers work in dev mode / custom app as per your site policy. Exact names on the task must match what they create.",
			"canonical_links": "https://docs.frappe.io/framework/user/en/tutorial/create-doctype\nhttps://docs.frappe.io/framework/user/en/desk/desk-page",
		}
	)
	track.insert(ignore_permissions=True)

	sc = frappe.get_doc(
		{
			"doctype": "Lab Scenario",
			"scenario_code": "FRAPPE-EXTEND",
			"title": "Extend the desk for operations",
			"lab_track": "FRAPPE-BUILD",
			"industry": "Internal tools / ISV",
			"difficulty": "Advanced",
			"sort_order": 1,
			"narrative": "Product asks for a lightweight **custom DocType** and a **Desk Page** so teams see lab status without leaving Frappe.",
			"objectives": "<ul><li>Create a custom DocType with the exact name specified.</li><li>Add a custom Desk Page with the exact route name.</li></ul>",
			"constraints_and_assumptions": "- Use Custom DocType (not new standard DocType in core apps if avoidable).",
			"process_stakeholders": "- Lab Author sets expected names on the task rows.",
			"fixture_notes": f"Names are fixed: DocType **{LAB_EXPECT_CUSTOM_DOCTYPE}**, Page **{LAB_EXPECT_DESK_PAGE}**.",
		}
	)
	sc.insert(ignore_permissions=True)

	frappe.get_doc(
		{
			"doctype": "Lab Task",
			"task_code": "LAB-007-CUSTOM-DT",
			"title": f"Create custom DocType `{LAB_EXPECT_CUSTOM_DOCTYPE}`",
			"lab_track": "FRAPPE-BUILD",
			"lab_scenario": sc.name,
			"task_type": "DocType Design",
			"difficulty": "Advanced",
			"sequence": 1,
			"estimated_hours": 2.0,
			"erpnext_module": "Core Frappe",
			"skills_covered": "Custom DocType, fields, permissions (conceptual)",
			"instructions": f"""1. Create a **Custom DocType** with **name exactly**: `{LAB_EXPECT_CUSTOM_DOCTYPE}` (same spelling and spaces).
2. Add at least two meaningful fields (e.g. Data + Text) and save.
3. In **Solution notes** (≥60 chars), list the fields and what they store.
4. Optional: paste controller sketch under **Python / JS / Jinja snippets**.
5. **Submitted** → **Run verifier**.""",
			"acceptance_criteria": f"- **LAB-002-PREREQ** passed.\n- Custom DocType `{LAB_EXPECT_CUSTOM_DOCTYPE}` exists.\n- Notes describe the DocType.",
			"verifier_expect_doctype": LAB_EXPECT_CUSTOM_DOCTYPE,
			"verifier_dotted_path": "erp_lab.verifiers.artefacts.verify_expected_custom_doctype_exists",
			"prerequisites": [{"prerequisite": "LAB-002-PREREQ"}],
			"lab_resources": [
				{
					"title": "Create a DocType (tutorial)",
					"resource_kind": "Frappe Framework",
					"url": "https://docs.frappe.io/framework/user/en/tutorial/create-doctype",
					"coach_notes": "Follow through Customize Form vs new DocType as your policy allows.",
				},
				{
					"title": "DocType reference",
					"resource_kind": "Frappe Framework",
					"url": "https://docs.frappe.io/framework/user/en/basics/doctypes",
					"coach_notes": "Controllers and hooks.",
				},
			],
		}
	).insert(ignore_permissions=True)

	frappe.get_doc(
		{
			"doctype": "Lab Task",
			"task_code": "LAB-008-DESK-PAGE",
			"title": f"Create Desk Page `{LAB_EXPECT_DESK_PAGE}`",
			"lab_track": "FRAPPE-BUILD",
			"lab_scenario": sc.name,
			"task_type": "Desk Page",
			"difficulty": "Advanced",
			"sequence": 2,
			"estimated_hours": 1.5,
			"erpnext_module": "Core Frappe",
			"skills_covered": "Desk Page, cards, shortcuts",
			"instructions": f"""1. Create a **Desk Page** with **name** exactly `{LAB_EXPECT_DESK_PAGE}` (lowercase slug, hyphen allowed).
2. Page must be **custom** (not standard). Add at least one useful card or shortcut (e.g. link to your new DocType).
3. In **Solution notes** (≥50 chars), describe what the page is for.
4. **Submitted** → **Run verifier**.""",
			"acceptance_criteria": f"- **LAB-007-CUSTOM-DT** passed.\n- Custom Page `{LAB_EXPECT_DESK_PAGE}` exists.",
			"verifier_expect_page": LAB_EXPECT_DESK_PAGE,
			"verifier_dotted_path": "erp_lab.verifiers.artefacts.verify_expected_desk_page_exists",
			"prerequisites": [{"prerequisite": "LAB-007-CUSTOM-DT"}],
			"lab_resources": [
				{
					"title": "Desk Page",
					"resource_kind": "Frappe Framework",
					"url": "https://docs.frappe.io/framework/user/en/desk/desk-page",
					"coach_notes": "Workspace vs Page naming in your Frappe version.",
				},
				{
					"title": "Client Script intro",
					"resource_kind": "Frappe Framework",
					"url": "https://docs.frappe.io/framework/user/en/desk/scripting/client-script",
					"coach_notes": "Optional stretch after page exists.",
				},
			],
		}
	).insert(ignore_permissions=True)


def _backfill_curriculum_extras():
	if frappe.db.exists("Lab Track", "FOUNDATIONS"):
		track = frappe.db.get_value(
			"Lab Track",
			"FOUNDATIONS",
			["canonical_links", "curator_playbook"],
			as_dict=True,
		)
		if track and not (track.get("canonical_links") or "").strip():
			frappe.db.set_value(
				"Lab Track",
				"FOUNDATIONS",
				{
					"canonical_links": "https://docs.frappe.io/framework/user/en/basics\nhttps://docs.erpnext.com/docs/user/manual/en/introduction",
					"curator_playbook": "Week 1: desk navigation + DocType map. Pair with a real Sales / Stock walkthrough on a training company.",
				},
				update_modified=False,
			)

	sname = frappe.db.get_value("Lab Scenario", {"scenario_code": "HELLO-ERP"}, "name")
	if sname:
		row = frappe.db.get_value(
			"Lab Scenario",
			sname,
			["constraints_and_assumptions"],
			as_dict=True,
		)
		if row and not (row.get("constraints_and_assumptions") or "").strip():
			frappe.db.set_value(
				"Lab Scenario",
				sname,
				{
					"constraints_and_assumptions": "- FIFO valuation for stock.\n- Single company; multi-warehouse allowed.\n- No landed cost in this sprint.",
					"process_stakeholders": "- Store manager: receipts and stock counts.\n- AR clerk: invoicing and payment follow-up.",
				},
				update_modified=False,
			)
		row2 = frappe.db.get_value(
			"Lab Scenario",
			sname,
			["fixture_notes", "narrative"],
			as_dict=True,
		)
		if row2 and not (row2.get("fixture_notes") or "").strip():
			frappe.db.set_value(
				"Lab Scenario",
				sname,
				{
					"fixture_notes": (
						"Use a **training** company with Stock and Selling enabled. Explore standard DocTypes only unless the task asks for custom work."
					),
				},
				update_modified=False,
			)
		if row2 and row2.get("narrative") and len((row2.get("narrative") or "").strip()) < 120:
			frappe.db.set_value(
				"Lab Scenario",
				sname,
				{
					"narrative": (
						"You join a company that just enabled **Stock** and **Selling**. Before the lab checklist, map how Item, Warehouse, Customer, and Sales Invoice connect, and how stock movement relates to the Stock Ledger.\n\n"
						"Your first submission is a written map, not a data migration."
					),
				},
				update_modified=False,
			)

	if frappe.db.exists("Lab Track", "FOUNDATIONS"):
		tdesc = frappe.db.get_value("Lab Track", "FOUNDATIONS", "description") or ""
		if tdesc and "Open lesson" not in tdesc and "Training Hub lesson" not in tdesc:
			frappe.db.set_value(
				"Lab Track",
				"FOUNDATIONS",
				{
					"description": tdesc
					+ "<p>Open each task via <strong>Open lesson</strong>: track context, scenario, assignment, and submission stay on the Training Hub; use Desk when directed.</p>",
				},
				update_modified=False,
			)

	if frappe.db.exists("Lab Task", "LAB-001-HELLO"):
		doc = frappe.get_doc("Lab Task", "LAB-001-HELLO")
		if not doc.get("lab_resources"):
			doc.append(
				"lab_resources",
				{
					"title": "Frappe — DocTypes & metadata",
					"resource_kind": "Frappe Framework",
					"url": "https://docs.frappe.io/framework/user/en/basics/doctypes",
					"coach_notes": "Skim fields, controllers, and hooks; map to ERPNext docs.",
				},
			)
			doc.append(
				"lab_resources",
				{
					"title": "ERPNext — Stock module",
					"resource_kind": "ERPNext module",
					"url": "https://docs.erpnext.com/docs/user/manual/en/stock",
					"coach_notes": "Item → Warehouse → Stock Entry / Receipt flow.",
				},
			)
			doc.append(
				"lab_resources",
				{
					"title": "ERPNext — Selling",
					"resource_kind": "ERPNext module",
					"url": "https://docs.erpnext.com/docs/user/manual/en/selling",
					"coach_notes": "Customer to Sales Invoice with stock.",
				},
			)
			doc.save(ignore_permissions=True)


def _extend_erp_lab_workspace():
	name = frappe.db.get_value("Workspace", {"module": "Erp Lab", "label": "ERP Lab"}, "name")
	if not name:
		return
	ws = frappe.get_doc("Workspace", name)
	labels = {r.label for r in ws.links}
	link_labels = {r.label for r in ws.links if getattr(r, "type", None) == "Link"}
	changed = False

	if "Official documentation" not in labels:
		ws.append(
			"links",
			{
				"type": "Card Break",
				"label": "Official documentation",
				"description": (
					"<p><a href=\"https://docs.frappe.io/framework\" target=\"_blank\" rel=\"noopener noreferrer\">Frappe Framework</a>"
					' · <a href="https://docs.erpnext.com" target="_blank" rel="noopener noreferrer">ERPNext</a></p>'
					"<p>Each <b>Lab Task</b> lists <b>Structured resources</b> for assignment-specific depth.</p>"
				),
				"hidden": 0,
			},
		)
		changed = True

	if "Lab Progress By Trainee" not in link_labels:
		if "Coach & analytics" not in labels:
			ws.append(
				"links",
				{
					"type": "Card Break",
					"label": "Coach & analytics",
					"description": "<p>Cohort progress for <b>Lab Author</b> and <b>System Manager</b>.</p>",
					"hidden": 0,
				},
			)
		ws.append(
			"links",
			{
				"type": "Link",
				"label": "Lab Progress By Trainee",
				"link_type": "Report",
				"link_to": "Lab Progress By Trainee",
				"is_query_report": 0,
			},
		)
		changed = True

	if "Lab Learners At Risk" not in link_labels:
		ws.append(
			"links",
			{
				"type": "Link",
				"label": "Lab Learners At Risk",
				"link_type": "Report",
				"link_to": "Lab Learners At Risk",
				"is_query_report": 0,
			},
		)
		changed = True

	if changed:
		ws.save(ignore_permissions=True)


def _ensure_hrms_crm_orientation_tracks():
	"""Optional multi-app readiness: lightweight tracks that no-op when HRMS/CRM are not installed."""
	if not frappe.db.exists("Lab Task", "LAB-001-HELLO"):
		return

	if not frappe.db.exists("Lab Track", "HRMS-ORIENT"):
		_create_hrms_orientation_track()

	if not frappe.db.exists("Lab Track", "CRM-ORIENT"):
		_create_crm_orientation_track()


def _ensure_hrms_crm_deep_tasks():
	"""Second-step HRMS/CRM tasks: substantive notes + optional DocType checks when apps are installed."""
	if not frappe.db.exists("Lab Task", "LAB-HRMS-ORIENT-01"):
		return
	if not frappe.db.exists("Lab Task", "LAB-HRMS-EMPLOYEE-LEAVE-01"):
		_create_hrms_deep_task()
	if not frappe.db.exists("Lab Task", "LAB-CRM-LEAD-DEEP-01"):
		_create_crm_deep_task()


def _create_hrms_deep_task():
	scenario = frappe.db.get_value(
		"Lab Scenario", {"lab_track": "HRMS-ORIENT", "scenario_code": "HRMS-READ"}, "name"
	)
	if not scenario:
		return
	frappe.get_doc(
		{
			"doctype": "Lab Task",
			"task_code": "LAB-HRMS-EMPLOYEE-LEAVE-01",
			"title": "HRMS — Employee master and leave workflow",
			"lab_track": "HRMS-ORIENT",
			"lab_scenario": scenario,
			"task_type": "ERPNext Module",
			"difficulty": "Intermediate",
			"sequence": 2,
			"estimated_hours": 1.0,
			"erpnext_module": "HR",
			"frappe_app": "hrms",
			"skills_covered": "Employee master data, leave lifecycle, HRMS DocTypes",
			"instructions": """1. With **HRMS** installed, open **Employee** (list or a record) and one **leave**-related entry point (e.g. Leave Application or Leave Policy — use what your site exposes).
2. In **Solution notes** (≥80 characters), explain how employee records relate to leave in your words, and name one HR question you would ask operations.
3. Set **Submitted** and **Run verifier**.

If HRMS is **not** installed, the verifier passes automatically (same as the orientation lab).""",
			"acceptance_criteria": "- When HRMS is installed: Submitted + notes mention Employee and leave/time off.\n- When HRMS is missing: automatic pass.",
			"verifier_dotted_path": "erp_lab.verifiers.builtin.verify_hrms_employee_leave_lab",
			"prerequisites": [{"prerequisite": "LAB-HRMS-ORIENT-01"}],
			"lab_resources": [
				{
					"title": "Frappe HRMS — Employee",
					"resource_kind": "Frappe Framework",
					"url": "https://docs.frappe.io/hrms",
					"coach_notes": "Deep link into Employee / Leave sections as needed.",
				},
			],
		}
	).insert(ignore_permissions=True)


def _create_crm_deep_task():
	scenario = frappe.db.get_value(
		"Lab Scenario", {"lab_track": "CRM-ORIENT", "scenario_code": "CRM-READ"}, "name"
	)
	if not scenario:
		return
	frappe.get_doc(
		{
			"doctype": "Lab Task",
			"task_code": "LAB-CRM-LEAD-DEEP-01",
			"title": "CRM — lead or deal in the pipeline",
			"lab_track": "CRM-ORIENT",
			"lab_scenario": scenario,
			"task_type": "ERPNext Module",
			"difficulty": "Intermediate",
			"sequence": 2,
			"estimated_hours": 1.0,
			"erpnext_module": "CRM",
			"frappe_app": "crm",
			"skills_covered": "CRM objects, pipeline language, contrast with ERPNext Selling",
			"instructions": """1. With the **crm** app installed, open a **Lead**, **Deal**, or equivalent list your site shows.
2. In **Solution notes** (≥80 characters), describe one stage or field you care about and how handoff to fulfillment might work.
3. Use the **exact DocType name** you opened (e.g. *Lead* or *CRM Deal*) somewhere in the notes.
4. **Submitted** → **Run verifier**.

If CRM is **not** installed, the verifier passes automatically.""",
			"acceptance_criteria": "- When CRM is installed: Submitted + notes cover pipeline concepts and name the DocType used.\n- When CRM is missing: automatic pass.",
			"verifier_dotted_path": "erp_lab.verifiers.builtin.verify_crm_lead_pipeline_lab",
			"prerequisites": [{"prerequisite": "LAB-CRM-ORIENT-01"}],
			"lab_resources": [
				{
					"title": "Frappe CRM documentation",
					"resource_kind": "Frappe Framework",
					"url": "https://docs.frappe.io/crm",
					"coach_notes": "Align vocabulary with your org (pipeline, stage, owner).",
				},
			],
		}
	).insert(ignore_permissions=True)


def _create_hrms_orientation_track():
	hrms_track = frappe.get_doc(
		{
			"doctype": "Lab Track",
			"track_code": "HRMS-ORIENT",
			"title": "Frappe HRMS orientation",
			"description": "<p>Explore HRMS when the app is installed; otherwise the verifier marks the task passed automatically.</p>",
			"sort_order": 60,
			"is_active": 1,
			"curator_playbook": "Pair with your org's payroll / leave policies; skip the track on sites without hrms installed.",
			"canonical_links": "https://docs.frappe.io/hrms",
		}
	)
	hrms_track.insert(ignore_permissions=True)

	hrms_sc = frappe.get_doc(
		{
			"doctype": "Lab Scenario",
			"scenario_code": "HRMS-READ",
			"title": "HRMS desk map",
			"lab_track": "HRMS-ORIENT",
			"industry": "Internal HR / People ops",
			"difficulty": "Beginner",
			"sort_order": 1,
			"narrative": "Same-site labs can include Frappe HRMS when it is installed on the bench site.",
			"objectives": "<ul><li>Know where HRMS lives in Desk.</li><li>Document one workflow you care about (leave, expense, payroll).</li></ul>",
			"constraints_and_assumptions": "- If HRMS is not installed, the verifier passes with a no-op message.",
			"process_stakeholders": "- HR ops: master data.\n- IT: app install on training bench.",
			"fixture_notes": "Requires optional `bench get-app` / `bench install-app hrms` on your site.",
		}
	)
	hrms_sc.insert(ignore_permissions=True)

	frappe.get_doc(
		{
			"doctype": "Lab Task",
			"task_code": "LAB-HRMS-ORIENT-01",
			"title": "HRMS documentation sweep",
			"lab_track": "HRMS-ORIENT",
			"lab_scenario": hrms_sc.name,
			"task_type": "Mixed",
			"difficulty": "Beginner",
			"sequence": 1,
			"estimated_hours": 0.5,
			"erpnext_module": "Core Frappe",
			"frappe_app": "hrms",
			"skills_covered": "Frappe HRMS navigation, optional app gating",
			"instructions": """1. Open the **Frappe HRMS** documentation (see Structured resources).
2. If **HRMS** is installed on your site, open Desk and locate at least one HRMS DocType list (e.g. Employee or Leave Application).
3. In **Solution notes** (≥40 characters), name two HRMS areas you explored and one question you still have.
4. Set status to **Submitted** and **Run verifier**.

If HRMS is **not** installed, the verifier will still **pass** and explain that the lab is skipped for your site.""",
			"acceptance_criteria": "- Notes meet length when HRMS is installed; otherwise automatic pass with skip message.",
			"verifier_dotted_path": "erp_lab.verifiers.builtin.verify_hrms_orientation_lab",
			"prerequisites": [{"prerequisite": "LAB-001-HELLO"}],
			"lab_resources": [
				{
					"title": "Frappe HRMS documentation",
					"resource_kind": "Frappe Framework",
					"url": "https://docs.frappe.io/hrms",
					"coach_notes": "Payroll, shifts, expenses — pick what matches your rollout.",
				},
			],
		}
	).insert(ignore_permissions=True)


def _create_crm_orientation_track():
	crm_track = frappe.get_doc(
		{
			"doctype": "Lab Track",
			"track_code": "CRM-ORIENT",
			"title": "Frappe CRM orientation",
			"description": "<p>Explore the CRM app when installed; otherwise the verifier passes with a no-op.</p>",
			"sort_order": 61,
			"is_active": 1,
			"curator_playbook": "Align with revenue teams; deactivate this track on sites that only run ERPNext selling without the CRM app.",
			"canonical_links": "https://docs.frappe.io/crm",
		}
	)
	crm_track.insert(ignore_permissions=True)

	crm_sc = frappe.get_doc(
		{
			"doctype": "Lab Scenario",
			"scenario_code": "CRM-READ",
			"title": "CRM desk map",
			"lab_track": "CRM-ORIENT",
			"industry": "Revenue / GTM",
			"difficulty": "Beginner",
			"sort_order": 1,
			"narrative": "Frappe CRM is a separate app; this lab stays on the same training site when the app is present.",
			"objectives": "<ul><li>Map CRM objects vs ERPNext Selling.</li><li>Capture one integration or handoff question.</li></ul>",
			"constraints_and_assumptions": "- If the CRM app is not installed, the verifier passes with a no-op message.",
			"process_stakeholders": "- Sales ops: pipeline definitions.\n- RevOps: data model alignment.",
			"fixture_notes": "Optional `bench install-app crm` depending on your curriculum.",
		}
	)
	crm_sc.insert(ignore_permissions=True)

	frappe.get_doc(
		{
			"doctype": "Lab Task",
			"task_code": "LAB-CRM-ORIENT-01",
			"title": "CRM documentation sweep",
			"lab_track": "CRM-ORIENT",
			"lab_scenario": crm_sc.name,
			"task_type": "Mixed",
			"difficulty": "Beginner",
			"sequence": 1,
			"estimated_hours": 0.5,
			"erpnext_module": "Core Frappe",
			"frappe_app": "crm",
			"skills_covered": "Frappe CRM navigation, optional app gating",
			"instructions": """1. Read the **Frappe CRM** documentation (Structured resources).
2. If the **crm** app is installed, open Desk and find one CRM list view (e.g. Lead or Deal).
3. In **Solution notes** (≥40 characters), contrast one CRM concept with standard ERPNext Selling.
4. **Submitted** → **Run verifier**.

If CRM is **not** installed, the verifier **passes** with a skip message.""",
			"acceptance_criteria": "- Notes when CRM is installed; otherwise automatic pass with skip message.",
			"verifier_dotted_path": "erp_lab.verifiers.builtin.verify_crm_orientation_lab",
			"prerequisites": [{"prerequisite": "LAB-001-HELLO"}],
			"lab_resources": [
				{
					"title": "Frappe CRM documentation",
					"resource_kind": "Frappe Framework",
					"url": "https://docs.frappe.io/crm",
					"coach_notes": "Use your org's pipeline language in notes.",
				},
			],
		}
	).insert(ignore_permissions=True)


def _upgrade_demo_lab001_verifier_if_default():
	"""One-time alignment for sites created before stricter LAB-001 checks."""
	if not frappe.db.exists("Lab Task", "LAB-001-HELLO"):
		return
	current = frappe.db.get_value("Lab Task", "LAB-001-HELLO", "verifier_dotted_path")
	if current == "erp_lab.verifiers.builtin.verify_erpnext_installed":
		frappe.db.set_value(
			"Lab Task",
			"LAB-001-HELLO",
			{
				"verifier_dotted_path": "erp_lab.verifiers.builtin.verify_foundations_lab001",
				"acceptance_criteria": "- Submission exists with status Submitted.\n- Verifier returns passed (ERPNext installed + substantive solution notes).",
			},
			update_modified=False,
		)


def _ensure_demo_lab002_prereq_chain():
	"""Second demo task: proves prerequisite gating before verifier runs."""
	if not frappe.db.exists("Lab Track", "FOUNDATIONS") or not frappe.db.exists("Lab Task", "LAB-001-HELLO"):
		return
	if frappe.db.exists("Lab Task", "LAB-002-PREREQ"):
		return

	scenario_name = frappe.db.get_value("Lab Scenario", {"scenario_code": "HELLO-ERP"}, "name")
	track_name = "FOUNDATIONS"

	task = frappe.get_doc(
		{
			"doctype": "Lab Task",
			"task_code": "LAB-002-PREREQ",
			"title": "Prerequisite chain — prove ordering",
			"lab_track": track_name,
			"lab_scenario": scenario_name,
			"task_type": "Mixed",
			"difficulty": "Beginner",
			"sequence": 2,
			"estimated_hours": 0.5,
			"erpnext_module": "Core Frappe",
			"skills_covered": "Curriculum flow, Lab Submission lifecycle",
			"instructions": """This lab exists to show **prerequisite enforcement**.

1. Complete **LAB-001-HELLO** first: run its verifier until your submission status is **Passed**.
2. Then create a new **Lab Submission** for **LAB-002-PREREQ**, set status to **Submitted**, add a short note in **Solution notes** (what you learned about prerequisites).
3. Click **Run verifier**.

If you skipped LAB-001, the desk will block the verifier until LAB-001 is **Passed**.""",
			"acceptance_criteria": "- LAB-001 submission **Passed** for your user.\n- This submission Submitted with notes; verifier passes.",
			"verifier_dotted_path": "erp_lab.verifiers.builtin.verify_prereq_chain_demo",
			"prerequisites": [{"prerequisite": "LAB-001-HELLO"}],
		}
	)
	task.insert(ignore_permissions=True)


def run_curriculum_seed_phase() -> None:
	_ensure_demo_lab_content()
	_upgrade_demo_lab001_verifier_if_default()
	_ensure_demo_lab002_prereq_chain()
	_ensure_stock_track_and_lab003()
	_ensure_extended_curriculum()
	_ensure_hrms_crm_orientation_tracks()
	_ensure_hrms_crm_deep_tasks()
	_backfill_curriculum_extras()
	_extend_erp_lab_workspace()
