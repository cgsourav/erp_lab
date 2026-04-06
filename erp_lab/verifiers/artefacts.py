# Copyright (c) 2026, Unicom and contributors
# License: MIT. See license.txt

"""Verifiers that assert real desk/database artefacts (safe, task-driven names only)."""

from __future__ import annotations

import re
from typing import Any

import frappe

from erp_lab.constants import LAB_FIXTURE_WAREHOUSE_NAME

# DocTypes trainees must never be asked to spoof as “custom”.
_DOCTYPE_BLOCKLIST = frozenset(
	{
		"User",
		"Company",
		"Item",
		"Customer",
		"Supplier",
		"Sales Invoice",
		"Purchase Invoice",
		"Journal Entry",
		"DocType",
		"Page",
		"Lab Task",
		"Lab Submission",
		"Lab Track",
		"Lab Scenario",
	}
)

_SAFE_NAME_RE = re.compile(r"^[\w][\w ]{0,79}$")


def _submission_ok(submission) -> tuple[bool, str]:
	status = submission.get("status")
	if status == "Draft":
		return False, "Set status to Submitted before running the verifier."
	return True, ""


def verify_expected_custom_doctype_exists(*, submission, task, **kwargs) -> dict[str, Any]:
	"""Custom DocType with exact name on Lab Task must exist and be marked custom."""
	ok, msg = _submission_ok(submission)
	if not ok:
		return {"passed": False, "message": msg, "score": 0.0}

	expect = ((task.get("verifier_expect_doctype") if task else None) or "").strip()
	if not expect:
		return {
			"passed": False,
			"message": "Lab Task is missing Expected custom DocType name (set by author).",
			"score": 0.0,
		}
	if expect in _DOCTYPE_BLOCKLIST or not _SAFE_NAME_RE.match(expect):
		return {
			"passed": False,
			"message": "Invalid expected DocType name for this lab (blocked or bad pattern).",
			"score": 0.0,
		}
	if not frappe.db.exists("DocType", expect):
		return {
			"passed": False,
			"message": f"DocType {expect!r} not found — create it as instructed (custom DocType).",
			"score": 0.0,
		}
	if not frappe.db.get_value("DocType", expect, "custom"):
		return {
			"passed": False,
			"message": f"{expect!r} exists but is not a custom DocType.",
			"score": 0.0,
		}

	notes = (submission.get("solution_notes") or "").strip()
	if len(notes) < 60:
		return {
			"passed": False,
			"message": "Solution notes too short — summarize fields and purpose of your DocType.",
			"score": 0.0,
		}

	return {
		"passed": True,
		"message": f"Custom DocType {expect!r} is present.",
		"score": 100.0,
	}


def verify_expected_desk_page_exists(*, submission, task, **kwargs) -> dict[str, Any]:
	"""Desk Page with exact name on Lab Task must exist and be non-standard (custom)."""
	ok, msg = _submission_ok(submission)
	if not ok:
		return {"passed": False, "message": msg, "score": 0.0}

	expect = ((task.get("verifier_expect_page") if task else None) or "").strip()
	if not expect:
		return {
			"passed": False,
			"message": "Lab Task is missing Expected Desk Page name (set by author).",
			"score": 0.0,
		}
	if not re.match(r"^[a-z0-9][a-z0-9\-]{0,63}$", expect):
		return {
			"passed": False,
			"message": "Expected page name must be a lowercase slug (letters, digits, hyphen).",
			"score": 0.0,
		}
	if not frappe.db.exists("Page", expect):
		return {
			"passed": False,
			"message": f"Page {expect!r} not found — create a Desk Page with this exact name.",
			"score": 0.0,
		}
	if frappe.db.get_value("Page", expect, "standard") != "No":
		return {
			"passed": False,
			"message": f"{expect!r} must be a custom (non-standard) page.",
			"score": 0.0,
		}

	notes = (submission.get("solution_notes") or "").strip()
	if len(notes) < 50:
		return {
			"passed": False,
			"message": "Solution notes too short — describe what the page shows and how you built it.",
			"score": 0.0,
		}

	return {"passed": True, "message": f"Custom Desk Page {expect!r} found.", "score": 100.0}


def verify_chart_scout_lab(*, submission, task, **kwargs) -> dict[str, Any]:
	"""Default company must exist with a minimal chart; trainee documents it."""
	ok, msg = _submission_ok(submission)
	if not ok:
		return {"passed": False, "message": msg, "score": 0.0}

	company = frappe.defaults.get_global_default("default_company") or frappe.db.get_value(
		"Company",
		{},
		"name",
		order_by="creation asc",
	)
	if not company:
		return {
			"passed": False,
			"message": "No Company on site — complete ERPNext company setup first.",
			"score": 0.0,
		}

	count = frappe.db.count("Account", {"company": company, "disabled": 0})
	if count < 5:
		return {
			"passed": False,
			"message": f"Chart of accounts for {company!r} looks empty or too small ({count} accounts).",
			"score": 0.0,
		}

	notes = (submission.get("solution_notes") or "").strip().lower()
	if len(notes) < 100 or "account" not in notes:
		return {
			"passed": False,
			"message": "Solution notes must be ≥100 chars and discuss accounts / chart for your company.",
			"score": 0.0,
		}

	return {
		"passed": True,
		"message": f"Company {company!r} has {count} active accounts; notes OK.",
		"score": 100.0,
	}


def verify_bom_module_lab(*, submission, task, **kwargs) -> dict[str, Any]:
	"""ERPNext Manufacturing BOM DocType available; reflective notes."""
	ok, msg = _submission_ok(submission)
	if not ok:
		return {"passed": False, "message": msg, "score": 0.0}

	if "erpnext" not in frappe.get_installed_apps():
		return {"passed": False, "message": "ERPNext required.", "score": 0.0}

	if not frappe.db.exists("DocType", "BOM"):
		return {
			"passed": False,
			"message": "BOM DocType missing — enable Manufacturing domain / check ERPNext install.",
			"score": 0.0,
		}

	notes = (submission.get("solution_notes") or "").strip().lower()
	if len(notes) < 80 or "bom" not in notes:
		return {
			"passed": False,
			"message": "Solution notes must be ≥80 chars and mention BOM / bill of materials in context.",
			"score": 0.0,
		}

	return {"passed": True, "message": "BOM module reachable; notes reference manufacturing concepts.", "score": 100.0}


def verify_lab_fixture_warehouse(*, submission, task, **kwargs) -> dict[str, Any]:
	"""Seeded ERP Lab warehouse row exists for the default company."""
	ok, msg = _submission_ok(submission)
	if not ok:
		return {"passed": False, "message": msg, "score": 0.0}

	company = frappe.defaults.get_global_default("default_company") or frappe.db.get_value(
		"Company",
		{},
		"name",
		order_by="creation asc",
	)
	if not company:
		return {
			"passed": False,
			"message": "No Company — cannot verify lab warehouse fixture.",
			"score": 0.0,
		}

	if not frappe.db.exists(
		"Warehouse",
		{"warehouse_name": LAB_FIXTURE_WAREHOUSE_NAME, "company": company},
	):
		return {
			"passed": False,
			"message": (
				f"Fixture warehouse {LAB_FIXTURE_WAREHOUSE_NAME!r} not found for company {company!r} — "
				"run bench migrate (erp_lab after_migrate) after a default company exists."
			),
			"score": 0.0,
		}

	notes = (submission.get("solution_notes") or "").strip()
	if len(notes) < 60:
		return {
			"passed": False,
			"message": "Describe how you would receive stock into this warehouse (≥60 chars).",
			"score": 0.0,
		}

	return {
		"passed": True,
		"message": f"Lab warehouse {LAB_FIXTURE_WAREHOUSE_NAME!r} present for {company!r}.",
		"score": 100.0,
	}
