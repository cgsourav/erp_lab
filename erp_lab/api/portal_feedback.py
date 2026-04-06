# Copyright (c) 2026, Unicom and contributors
# License: MIT. See license.txt

import frappe
from frappe import _


@frappe.whitelist()
def submit_lab_lesson_feedback(
	task_code: str | None = None,
	rating: float | None = None,
	feedback: str | None = None,
):
	"""Create or update the current user's feedback for a lab task (by task_code)."""
	if frappe.session.user == "Guest":
		frappe.throw(_("Login required"))

	code = (task_code or "").strip()
	if not code:
		frappe.throw(_("Task code is required"))

	lab_task_name = frappe.db.get_value("Lab Task", {"task_code": code}, "name")
	if not lab_task_name:
		frappe.throw(_("Lab Task not found."), frappe.DoesNotExistError)

	task_doc = frappe.get_doc("Lab Task", lab_task_name)
	if not frappe.has_permission("Lab Task", "read", task_doc):
		frappe.throw(_("Not permitted to read this lab."), frappe.PermissionError)

	user = frappe.session.user
	existing = frappe.db.get_value(
		"Lab Lesson Feedback",
		{"lab_task": lab_task_name, "user": user},
		"name",
	)

	if rating is not None:
		try:
			rating = float(rating)
		except (TypeError, ValueError):
			frappe.throw(_("Invalid rating."))
		if rating < 0 or rating > 1:
			# Frappe Rating is 0..1 in many versions; accept 1-5 and normalize
			if 1 <= rating <= 5:
				rating = rating / 5.0
			else:
				frappe.throw(_("Rating must be between 0 and 1, or 1 and 5."))

	if existing:
		doc = frappe.get_doc("Lab Lesson Feedback", existing)
	else:
		doc = frappe.new_doc("Lab Lesson Feedback")
		doc.lab_task = lab_task_name
		doc.user = user

	if rating is not None:
		doc.rating = rating
	if feedback is not None:
		doc.feedback = (feedback or "").strip()[:500]

	doc.save(ignore_permissions=True)
	frappe.db.commit()

	return {"name": doc.name, "rating": doc.rating, "feedback": doc.feedback}
