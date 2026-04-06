# Copyright (c) 2026, Unicom and contributors
# License: MIT. See license.txt

from typing import Any

import frappe
from frappe import _

from erp_lab.permissions import user_can_view_draft_portal_tasks

_COACHING_ROLES = frozenset({"Lab Author", "System Manager", "Lab Admin"})


def _require_coaching_role() -> None:
	if not _COACHING_ROLES.intersection(set(frappe.get_roles())):
		frappe.throw(_("Not permitted."), frappe.PermissionError)


def compute_my_lab_progress(user: str | None = None) -> dict:
	"""Core progress payload for desk, Training Hub, and APIs."""
	if user is None:
		user = frappe.session.user
	if user == "Guest":
		frappe.throw(_("Login required"))

	active_tracks = frappe.get_all("Lab Track", filters={"is_active": 1}, pluck="name")
	if not active_tracks:
		return {
			"trainee": user,
			"summary": {"total_tasks": 0, "passed": 0, "in_progress": 0, "no_submission": 0},
			"rows": [],
		}

	task_filters: dict = {"lab_track": ("in", active_tracks)}
	if not user_can_view_draft_portal_tasks():
		task_filters["portal_status"] = "Published"

	tasks = frappe.get_all(
		"Lab Task",
		filters=task_filters,
		fields=[
			"name",
			"task_code",
			"title",
			"lab_track",
			"sequence",
			"difficulty",
			"erpnext_module",
			"frappe_app",
			"portal_status",
		],
		order_by="lab_track asc, sequence asc, name asc",
	)

	subs = frappe.get_all(
		"Lab Submission",
		filters={"trainee": user},
		fields=["name", "lab_task", "status", "score", "modified"],
	)
	by_task = {s["lab_task"]: s for s in subs}

	passed = in_progress = none = 0
	rows = []
	for t in tasks:
		sub = by_task.get(t["name"])
		if not sub:
			st = "no_submission"
			none += 1
		elif sub["status"] == "Passed":
			st = "passed"
			passed += 1
		else:
			st = "in_progress"
			in_progress += 1

		rows.append(
			{
				"task": t["name"],
				"task_code": t["task_code"],
				"title": t["title"],
				"lab_track": t["lab_track"],
				"sequence": t["sequence"],
				"difficulty": t.get("difficulty"),
				"erpnext_module": t.get("erpnext_module"),
				"frappe_app": t.get("frappe_app"),
				"submission_state": st,
				"submission": sub,
			}
		)

	return {
		"trainee": user,
		"summary": {
			"total_tasks": len(tasks),
			"passed": passed,
			"in_progress": in_progress,
			"no_submission": none,
		},
		"rows": rows,
	}


@frappe.whitelist()
def get_my_lab_progress() -> dict:
	"""Summarize the current user's submissions against active lab tasks (desk trainees)."""
	return compute_my_lab_progress()


@frappe.whitelist()
def get_cohort_lab_progress(
	lab_track: str | None = None,
	trainee: str | None = None,
	status: str | None = None,
	from_date: str | None = None,
	to_date: str | None = None,
) -> dict[str, Any]:
	"""Same row set as Script Report *Lab Progress By Trainee* (coaches / system managers only)."""
	_require_coaching_role()

	from erp_lab.erp_lab.report.lab_progress_by_trainee.lab_progress_by_trainee import (
		get_columns,
		get_data,
	)

	filters = {
		"lab_track": lab_track,
		"trainee": trainee,
		"status": status,
		"from_date": from_date,
		"to_date": to_date,
	}
	filters = {k: v for k, v in filters.items() if v not in (None, "")}

	raw_rows = get_data(filters)
	fieldnames = [c["fieldname"] for c in get_columns()]
	rows = [dict(zip(fieldnames, row)) for row in raw_rows]

	summary_by_trainee: dict[str, dict[str, int]] = {}
	for row in rows:
		u = row.get("trainee")
		if not u:
			continue
		bucket = summary_by_trainee.setdefault(u, {"submissions": 0, "passed": 0, "failed": 0, "needs_review": 0})
		bucket["submissions"] += 1
		st = row.get("status")
		if st == "Passed":
			bucket["passed"] += 1
		elif st == "Failed":
			bucket["failed"] += 1
		elif st == "Needs Review":
			bucket["needs_review"] += 1

	return {"fieldnames": fieldnames, "rows": rows, "summary_by_trainee": summary_by_trainee}
