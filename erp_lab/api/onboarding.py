# Copyright (c) 2026, Unicom and contributors
# License: MIT. See license.txt

from __future__ import annotations

from typing import Any

import frappe
from frappe import _

from erp_lab.api.portal import build_portal_curriculum


def ensure_onboarding_doc(user: str):
	"""Return Lab Onboarding Progress for user (create with elevated rights)."""
	if not frappe.db.exists("DocType", "Lab Onboarding Progress"):
		return None
	name = frappe.db.get_value("Lab Onboarding Progress", {"user": user}, "name")
	if name:
		return frappe.get_doc("Lab Onboarding Progress", name)
	doc = frappe.get_doc({"doctype": "Lab Onboarding Progress", "user": user})
	doc.insert(ignore_permissions=True)
	return doc


@frappe.whitelist()
def touch_training_hub() -> dict[str, Any]:
	if frappe.session.user == "Guest":
		frappe.throw(_("Login required"))
	doc = ensure_onboarding_doc(frappe.session.user)
	if doc is None:
		return {"ok": True}
	if doc.get("visited_training_hub"):
		return {"ok": True}
	frappe.db.set_value(
		"Lab Onboarding Progress",
		doc.name,
		{"visited_training_hub": 1, "visited_training_hub_on": frappe.utils.now()},
		update_modified=True,
	)
	return {"ok": True}


def get_first_curriculum_milestone_task() -> dict[str, str] | None:
	"""First published task on the first active track (same ordering as the Training Hub catalog)."""
	try:
		cur = build_portal_curriculum(q=None)
	except Exception:
		return None
	for tr in cur.get("tracks") or []:
		for sec in tr.get("sections") or []:
			tasks = sec.get("tasks") or []
			if not tasks:
				continue
			t = tasks[0]
			name = t.get("name")
			if not name:
				continue
			return {
				"name": name,
				"task_code": (t.get("task_code") or name).strip(),
				"title": (t.get("title") or "").strip(),
			}
	return None


def get_onboarding_payload_for_user(user: str | None = None) -> dict[str, Any]:
	user = user or frappe.session.user
	milestone = get_first_curriculum_milestone_task()
	passed_milestone = False
	if milestone and user != "Guest":
		passed_milestone = bool(
			frappe.db.exists(
				"Lab Submission",
				{
					"trainee": user,
					"lab_task": milestone["name"],
					"status": "Passed",
				},
			)
		)
	base = {
		"milestone_task_code": milestone["task_code"] if milestone else None,
		"milestone_task_title": milestone["title"] if milestone else None,
		"passed_milestone": passed_milestone,
		"visited_training_hub": False,
		"passed_lab001": passed_milestone,
	}
	if user == "Guest" or not frappe.db.exists("DocType", "Lab Onboarding Progress"):
		return base
	name = frappe.db.get_value("Lab Onboarding Progress", {"user": user}, "name")
	if not name:
		return base
	row = frappe.db.get_value(
		"Lab Onboarding Progress",
		name,
		["visited_training_hub", "passed_lab001"],
		as_dict=True,
	)
	base["visited_training_hub"] = bool(row.get("visited_training_hub"))
	base["passed_milestone"] = passed_milestone
	base["passed_lab001"] = passed_milestone
	return base
