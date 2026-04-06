# Copyright (c) 2026, Unicom and contributors
# License: MIT. See license.txt

from __future__ import annotations

import frappe
from frappe import _

from erp_lab.guest_portal import guest_curriculum_read_enabled

_ALLOWED = frozenset({"hub_view", "lesson_view", "lesson_leave"})


@frappe.whitelist(allow_guest=True)
def record_training_event(
	event_type: str | None = None,
	lab_task: str | None = None,
	task_code: str | None = None,
	path: str | None = None,
	duration_sec: int | None = None,
):
	"""Lightweight analytics for Training Hub (best-effort; not audited for accuracy)."""
	et = (event_type or "").strip()
	if et not in _ALLOWED:
		frappe.throw(_("Invalid event type."))

	if frappe.session.user == "Guest":
		if not guest_curriculum_read_enabled() or et not in ("hub_view", "lesson_view", "lesson_leave"):
			frappe.throw(_("Login required"))
		user = "Guest"
	else:
		user = frappe.session.user

	lt = (lab_task or "").strip() or None
	tc = (task_code or frappe.form_dict.get("task_code") or "").strip()
	if not lt and tc:
		lt = frappe.db.get_value("Lab Task", {"task_code": tc}, "name")
	if lt and not frappe.db.exists("Lab Task", lt):
		lt = frappe.db.get_value("Lab Task", {"task_code": lt}, "name")

	doc = frappe.new_doc("Lab Training Event")
	doc.user = user
	doc.event_type = et
	doc.lab_task = lt
	doc.path = (path or "")[:500] or None
	if duration_sec is not None:
		try:
			doc.duration_sec = int(duration_sec)
		except (TypeError, ValueError):
			doc.duration_sec = None
	doc.insert(ignore_permissions=True)
	frappe.db.commit()
	return {"ok": True, "name": doc.name}
