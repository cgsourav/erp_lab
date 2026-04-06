# Copyright (c) 2026, Unicom and contributors
# License: MIT. See license.txt

"""Lab Submission status emails (see Lab Settings toggles)."""

from __future__ import annotations

import frappe
from frappe import _
from frappe.utils import get_url


def _lab_settings_doc():
	if not frappe.db.exists("DocType", "Lab Settings"):
		return None
	try:
		return frappe.get_cached_doc("Lab Settings", "Lab Settings")
	except Exception:
		return None


def should_notify_failed() -> bool:
	if frappe.conf.get("erp_lab_disable_submission_failed_email"):
		return False
	doc = _lab_settings_doc()
	if doc is None:
		return True
	return bool(doc.get("notify_email_on_failed"))


def should_notify_passed() -> bool:
	doc = _lab_settings_doc()
	if doc is None:
		return False
	return bool(doc.get("notify_email_on_passed"))


def should_notify_needs_review() -> bool:
	doc = _lab_settings_doc()
	if doc is None:
		return False
	return bool(doc.get("notify_email_on_needs_review"))


def should_notify_prerequisite_unlocked() -> bool:
	doc = _lab_settings_doc()
	if doc is None:
		return False
	return bool(doc.get("notify_email_on_prerequisite_unlocked"))


def _user_email(user: str) -> str | None:
	if not user or user == "Guest":
		return None
	return frappe.db.get_value("User", user, "email")


def _send(to: str, subject: str, message: str) -> None:
	try:
		frappe.sendmail(recipients=[to], subject=subject, message=message)
	except Exception:
		frappe.log_error(title="erp_lab submission email")


def maybe_notify_submission_failed_email(doc) -> None:
	"""Best-effort email when a submission becomes Failed (verifier or trainer)."""
	if getattr(frappe.flags, "in_test", False):
		return
	if not should_notify_failed():
		return
	email = _user_email(doc.trainee)
	if not email:
		return
	task_title = frappe.db.get_value("Lab Task", doc.lab_task, "title") or doc.lab_task
	subject = _("Lab submission marked failed")
	message = _(
		"Your lab submission ({0}) for task {1} is now Failed. Open the Lab Submission in ERP Lab to see checker output."
	).format(doc.name, task_title)
	_send(email, subject, message)


def on_lab_submission_update(doc, method=None) -> None:
	if getattr(frappe.flags, "in_test", False):
		return
	prev = doc.get_doc_before_save()
	if not prev or prev.status == doc.status:
		return

	if doc.status == "Failed" and prev.status != "Failed":
		maybe_notify_submission_failed_email(doc)

	if doc.status == "Passed" and prev.status != "Passed":
		if should_notify_passed():
			_notify_passed(doc)
		if should_notify_prerequisite_unlocked():
			_notify_prerequisite_unlocked(doc)

	if doc.status == "Needs Review" and prev.status != "Needs Review" and should_notify_needs_review():
		_notify_needs_review(doc)


def _notify_passed(doc) -> None:
	email = _user_email(doc.trainee)
	if not email:
		return
	hub = get_url().rstrip("/") + "/training"
	task_title = frappe.db.get_value("Lab Task", doc.lab_task, "title") or doc.lab_task
	subject = _("Lab task passed")
	message = _("Your submission for {0} is now **Passed**. Continue in the Training Hub: {1}").format(
		task_title, hub
	)
	_send(email, subject, message)


def _notify_needs_review(doc) -> None:
	email = _user_email(doc.trainee)
	if not email:
		return
	task_title = frappe.db.get_value("Lab Task", doc.lab_task, "title") or doc.lab_task
	subject = _("Lab submission needs review")
	message = _("Your submission for {0} is marked **Needs Review**. Open your Lab Submission in Desk for details.").format(
		task_title
	)
	_send(email, subject, message)


def _notify_prerequisite_unlocked(doc) -> None:
	"""After passing `doc.lab_task`, email trainee about next tasks that list it as a prerequisite."""
	email = _user_email(doc.trainee)
	if not email:
		return

	dependents = frappe.get_all(
		"Lab Prerequisite Line",
		filters={"prerequisite": doc.lab_task},
		pluck="parent",
	)
	if not dependents:
		return

	unlocked: list[str] = []
	for task_name in dependents:
		has_passed = frappe.db.exists(
			"Lab Submission",
			{"lab_task": task_name, "trainee": doc.trainee, "status": "Passed"},
		)
		if has_passed:
			continue
		code = frappe.db.get_value("Lab Task", task_name, "task_code") or task_name
		title = frappe.db.get_value("Lab Task", task_name, "title") or ""
		unlocked.append(f"- {code}: {title}".strip())

	if not unlocked:
		return

	unlocked = unlocked[:15]
	base = get_url().rstrip("/")
	subject = _("New lab tasks unlocked")
	body = _("You passed a prerequisite. You can continue with:\n\n{0}\n\nTraining Hub: {1}").format(
		"\n".join(unlocked),
		base + "/training",
	)
	_send(email, subject, body)
