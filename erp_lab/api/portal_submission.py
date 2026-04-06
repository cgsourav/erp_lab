# Copyright (c) 2026, Unicom and contributors
# License: MIT. See license.txt

"""Portal-safe create/save for Lab Submission (trainee owns doc only)."""

from __future__ import annotations

from typing import Any

import frappe
from frappe import _

from erp_lab.checker_display import checker_output_for_viewer

_TRAINEE_EDITABLE = frozenset(
	{
		"solution_summary",
		"solution_notes",
		"implementation_stack",
		"artifact_reference",
	}
)


def _resolve_lab_task_name(lab_task: str) -> str:
	"""Accept Lab Task document name (usually same as task_code)."""
	ref = (lab_task or "").strip()
	if not ref:
		frappe.throw(_("Lab Task is required."))
	if frappe.db.exists("Lab Task", ref):
		return ref
	# fallback: lookup by task_code field
	name = frappe.db.get_value("Lab Task", {"task_code": ref}, "name")
	if name:
		return name
	frappe.throw(_("Lab Task not found."))


def _assert_task_active(lab_task_name: str) -> None:
	active = frappe.get_all("Lab Track", filters={"is_active": 1}, pluck="name")
	track = frappe.db.get_value("Lab Task", lab_task_name, "lab_track")
	if track not in active:
		frappe.throw(_("This task is not on an active track."), frappe.PermissionError)


def _submission_payload(doc: frappe.model.document.Document) -> dict[str, Any]:
	return {
		"name": doc.name,
		"lab_task": doc.lab_task,
		"status": doc.status,
		"score": doc.score,
		"solution_summary": doc.solution_summary,
		"solution_notes": doc.solution_notes,
		"implementation_stack": doc.implementation_stack,
		"artifact_reference": doc.artifact_reference,
		"checker_output": checker_output_for_viewer(getattr(doc, "checker_output", None)),
	}


@frappe.whitelist()
def ensure_my_lab_submission(lab_task: str | None = None) -> dict[str, Any]:
	"""Create Draft Lab Submission for current user + task if missing."""
	if frappe.session.user == "Guest":
		frappe.throw(_("Login required"))
	lt = lab_task or frappe.form_dict.get("lab_task") or ""
	lab_task_name = _resolve_lab_task_name(lt)
	_assert_task_active(lab_task_name)
	user = frappe.session.user

	existing = frappe.db.get_value(
		"Lab Submission",
		{"trainee": user, "lab_task": lab_task_name},
		"name",
	)
	if existing:
		doc = frappe.get_doc("Lab Submission", existing)
		return {"created": False, **_submission_payload(doc)}

	doc = frappe.get_doc(
		{
			"doctype": "Lab Submission",
			"lab_task": lab_task_name,
			"trainee": user,
			"status": "Draft",
		}
	)
	doc.insert(ignore_permissions=False)
	return {"created": True, **_submission_payload(doc)}


def _allowed_status_transition(current: str, new_status: str) -> bool:
	if current == new_status:
		return True
	if new_status not in ("Draft", "Submitted"):
		return False
	if current == "Passed":
		return False
	# Allow moving back to Draft from Submitted for edits, or to Submitted for verify
	if current in ("Draft", "Submitted", "Failed", "Needs Review"):
		return new_status in ("Draft", "Submitted")
	return False


@frappe.whitelist()
def save_my_lab_submission(
	name: str | None = None,
	solution_summary: str | None = None,
	solution_notes: str | None = None,
	implementation_stack: str | None = None,
	artifact_reference: str | None = None,
	status: str | None = None,
) -> dict[str, Any]:
	"""Update own submission work fields; trainee cannot set Passed/Failed or change links."""
	if frappe.session.user == "Guest":
		frappe.throw(_("Login required"))
	sub_name = (name or frappe.form_dict.get("name") or "").strip()
	if not sub_name:
		frappe.throw(_("Submission name is required."))

	doc = frappe.get_doc("Lab Submission", sub_name)
	if doc.trainee != frappe.session.user:
		frappe.throw(_("Not permitted."), frappe.PermissionError)

	if doc.status == "Passed":
		frappe.throw(_("This submission is already passed and cannot be edited here."))

	_assert_task_active(doc.lab_task)

	updates: dict[str, Any] = {}
	if solution_summary is not None:
		updates["solution_summary"] = solution_summary
	if solution_notes is not None:
		updates["solution_notes"] = solution_notes
	if implementation_stack is not None:
		updates["implementation_stack"] = implementation_stack
	if artifact_reference is not None:
		updates["artifact_reference"] = artifact_reference

	for field, val in updates.items():
		if field in _TRAINEE_EDITABLE:
			doc.set(field, val)

	if status is not None:
		st = status.strip()
		if not _allowed_status_transition(doc.status, st):
			frappe.throw(_("You cannot set this status from the training portal."))
		doc.status = st

	doc.save(ignore_permissions=False)
	return _submission_payload(doc)
