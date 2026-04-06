# Copyright (c) 2026, Unicom and contributors
# License: MIT. See license.txt

"""Built-in lab verifiers. Each returns dict with passed (bool), message (str), optional score (float)."""

from __future__ import annotations

from typing import Any

import frappe

from erp_lab.constants import LAB_SANDBOX_ITEM_CODE


def verify_app_installed(app_name: str) -> bool:
	"""Return True if the named Frappe app is installed (case-insensitive)."""
	key = (app_name or "").strip().lower()
	if not key:
		return False
	installed = {a.lower() for a in frappe.get_installed_apps()}
	return key in installed


def _verify_optional_app_orientation(
	app_key: str, display_name: str, *, submission, task, **kwargs
) -> dict[str, Any]:
	"""When the app is missing, pass with a no-op; otherwise require submitted work + notes."""
	if not verify_app_installed(app_key):
		return {
			"passed": True,
			"message": (
				f"{display_name} is not installed on this site — orientation skipped (marked passed)."
			),
			"score": 100.0,
		}

	status = submission.get("status")
	if status == "Draft":
		return {
			"passed": False,
			"message": "Set status to Submitted before running the verifier.",
			"score": 0.0,
		}

	notes = (submission.get("solution_notes") or "").strip()
	if len(notes) < 40:
		return {
			"passed": False,
			"message": "Solution notes are too short — document what you explored (≥40 characters).",
			"score": 0.0,
		}

	return {
		"passed": True,
		"message": f"{display_name} orientation notes recorded.",
		"score": 100.0,
	}


def verify_hrms_orientation_lab(*, submission, task, **kwargs) -> dict[str, Any]:
	return _verify_optional_app_orientation("hrms", "Frappe HRMS", submission=submission, task=task, **kwargs)


def verify_crm_orientation_lab(*, submission, task, **kwargs) -> dict[str, Any]:
	return _verify_optional_app_orientation("crm", "Frappe CRM", submission=submission, task=task, **kwargs)


def verify_hrms_employee_leave_lab(*, submission, task, **kwargs) -> dict[str, Any]:
	"""Deeper HRMS lab: skip when app missing; else substantive notes on Employee + Leave (+ optional Employee row check)."""
	if not verify_app_installed("hrms"):
		return {
			"passed": True,
			"message": "HRMS is not installed on this site — deeper HRMS lab skipped (marked passed).",
			"score": 100.0,
		}

	status = submission.get("status")
	if status == "Draft":
		return {
			"passed": False,
			"message": "Set status to Submitted before running the verifier.",
			"score": 0.0,
		}

	notes_raw = (submission.get("solution_notes") or "").strip()
	notes = notes_raw.lower()
	if len(notes_raw) < 80:
		return {
			"passed": False,
			"message": "Solution notes are too short — document Employee and Leave as instructed (≥80 characters).",
			"score": 0.0,
		}
	if "employee" not in notes:
		return {
			"passed": False,
			"message": "Mention **Employee** (master data or list) in Solution notes.",
			"score": 0.0,
		}
	if "leave" not in notes and "time off" not in notes:
		return {
			"passed": False,
			"message": "Mention **leave** (or time off / leave policy) in Solution notes.",
			"score": 0.0,
		}

	if frappe.db.exists("DocType", "Employee") and frappe.db.count("Employee") > 0:
		return {
			"passed": True,
			"message": "HRMS installed, notes cover Employee + leave, and at least one Employee exists on site.",
			"score": 100.0,
		}
	return {
		"passed": True,
		"message": "HRMS installed and notes cover Employee + leave (no Employee rows on site — checklist still satisfied).",
		"score": 100.0,
	}


def verify_crm_lead_pipeline_lab(*, submission, task, **kwargs) -> dict[str, Any]:
	"""Deeper CRM lab: skip when app missing; else notes tied to pipeline objects (Lead/Deal when doctypes exist)."""
	if not verify_app_installed("crm"):
		return {
			"passed": True,
			"message": "CRM app is not installed on this site — deeper CRM lab skipped (marked passed).",
			"score": 100.0,
		}

	status = submission.get("status")
	if status == "Draft":
		return {
			"passed": False,
			"message": "Set status to Submitted before running the verifier.",
			"score": 0.0,
		}

	notes_raw = (submission.get("solution_notes") or "").strip()
	notes = notes_raw.lower()
	if len(notes_raw) < 80:
		return {
			"passed": False,
			"message": "Solution notes are too short — document CRM pipeline concepts as instructed (≥80 characters).",
			"score": 0.0,
		}

	crm_doctypes = [
		n
		for n in ("Lead", "CRM Lead", "Deal", "CRM Deal")
		if frappe.db.exists("DocType", n)
	]
	keywords = ("lead", "deal", "opportunity", "pipeline")
	if not any(k in notes for k in keywords):
		return {
			"passed": False,
			"message": "Mention at least one of: lead, deal, opportunity, or pipeline in Solution notes.",
			"score": 0.0,
		}

	if crm_doctypes:
		norm = notes.replace(" ", "").lower()
		if not any(dt.replace(" ", "").lower() in norm for dt in crm_doctypes):
			choices = ", ".join(crm_doctypes)
			return {
				"passed": False,
				"message": f"Name the CRM DocType you opened (one of: {choices}) in Solution notes.",
				"score": 0.0,
			}

	return {
		"passed": True,
		"message": "CRM installed and notes reference pipeline concepts as required.",
		"score": 100.0,
	}


def verify_erpnext_installed(*, submission, task, **kwargs) -> dict[str, Any]:
	"""Sample verifier: ERPNext must be installed on the site."""
	installed = frappe.get_installed_apps()
	if "erpnext" in installed:
		return {
			"passed": True,
			"message": "ERPNext is installed — baseline OK.",
			"score": 100.0,
		}
	return {
		"passed": False,
		"message": "ERPNext is not installed on this site.",
		"score": 0.0,
	}


def verify_submission_submitted(*, submission, task, **kwargs) -> dict[str, Any]:
	"""Require Lab Submission status Submitted or beyond."""
	status = submission.get("status")
	if status in ("Submitted", "Passed", "Failed", "Needs Review"):
		return {"passed": True, "message": f"Status is {status}.", "score": 100.0}
	return {
		"passed": False,
		"message": "Set status to Submitted before running the verifier.",
		"score": 0.0,
	}


def verify_foundations_lab001(*, submission, task, **kwargs) -> dict[str, Any]:
	"""LAB-001: ERPNext installed, submission not Draft, and a substantive solution note."""
	installed = frappe.get_installed_apps()
	if "erpnext" not in installed:
		return {
			"passed": False,
			"message": "ERPNext is not installed on this site.",
			"score": 0.0,
		}

	status = submission.get("status")
	if status == "Draft":
		return {
			"passed": False,
			"message": "Set status to Submitted before running the verifier.",
			"score": 0.0,
		}

	notes = (submission.get("solution_notes") or "").strip()
	if len(notes) < 40:
		return {
			"passed": False,
			"message": "Solution notes are too short — document at least five DocTypes as instructed.",
			"score": 0.0,
		}

	return {
		"passed": True,
		"message": "Baseline checks passed: ERPNext present, submitted work, and notes look substantive.",
		"score": 100.0,
	}


def verify_prereq_chain_demo(*, submission, task, **kwargs) -> dict[str, Any]:
	"""Sample second-step lab: same baseline as LAB-001; prerequisites enforce ordering."""
	return verify_foundations_lab001(submission=submission, task=task, **kwargs)


def verify_stock_scout_lab(*, submission, task, **kwargs) -> dict[str, Any]:
	"""Stock track: seeded demo Item must exist; trainee documents it in solution notes."""
	status = submission.get("status")
	if status == "Draft":
		return {
			"passed": False,
			"message": "Set status to Submitted before running the verifier.",
			"score": 0.0,
		}

	if not frappe.db.exists("Item", LAB_SANDBOX_ITEM_CODE):
		return {
			"passed": False,
			"message": (
				f"Demo item {LAB_SANDBOX_ITEM_CODE!r} is missing — run migrate after erp_lab install "
				"or create the sandbox Item manually (see task fixture notes)."
			),
			"score": 0.0,
		}

	notes = (submission.get("solution_notes") or "").strip()
	if LAB_SANDBOX_ITEM_CODE not in notes:
		return {
			"passed": False,
			"message": f"Mention the exact item code {LAB_SANDBOX_ITEM_CODE!r} in Solution notes.",
			"score": 0.0,
		}
	if len(notes) < 100:
		return {
			"passed": False,
			"message": "Solution notes are too short — describe item name, UOM, and stock behaviour as instructed.",
			"score": 0.0,
		}

	return {
		"passed": True,
		"message": f"Sandbox item {LAB_SANDBOX_ITEM_CODE!r} found and notes look complete.",
		"score": 100.0,
	}
