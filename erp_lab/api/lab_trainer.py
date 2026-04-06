# Copyright (c) 2026, Unicom and contributors
# License: MIT. See license.txt

import frappe
from frappe import _

_ALLOWED_TRAINER_ROLES = ("System Manager", "Lab Author", "Lab Admin")
_ALLOWED_TRAINER_STATUS = frozenset({"Passed", "Needs Review", "Failed"})


@frappe.whitelist()
def trainer_set_submission_status(name: str, status: str, trainer_feedback: str | None = None) -> dict:
	"""Manual review: set Lab Submission status (trainers with read access to all submissions)."""
	if not any(r in frappe.get_roles() for r in _ALLOWED_TRAINER_ROLES):
		frappe.throw(_("Not permitted."), frappe.PermissionError)

	status = (status or "").strip()
	if status not in _ALLOWED_TRAINER_STATUS:
		frappe.throw(_("Invalid status for trainer action."))

	if not frappe.db.exists("Lab Submission", name):
		frappe.throw(_("Lab Submission not found."))

	previous_status = frappe.db.get_value("Lab Submission", name, "status")

	values = {
		"status": status,
		"trainer_feedback": trainer_feedback or "",
		"reviewed_by": frappe.session.user,
		"reviewed_on": frappe.utils.now(),
	}
	frappe.db.set_value("Lab Submission", name, values)

	if status == "Failed" and previous_status != "Failed":
		from erp_lab.submission_notifications import maybe_notify_submission_failed_email

		maybe_notify_submission_failed_email(frappe.get_doc("Lab Submission", name))

	return {"ok": True, "name": name, "status": status}
