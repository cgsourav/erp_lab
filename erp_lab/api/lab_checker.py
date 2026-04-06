# Copyright (c) 2026, Unicom and contributors
# License: MIT. See license.txt

import json
import traceback

import frappe
from frappe import _

ALLOWED_VERIFIER_PREFIX = "erp_lab."


def _notify_failed_if_new(submission_name: str, previous_status: str | None) -> None:
	if (previous_status or "") == "Failed":
		return
	from erp_lab.submission_notifications import maybe_notify_submission_failed_email

	maybe_notify_submission_failed_email(frappe.get_doc("Lab Submission", submission_name))


def _prerequisite_tasks_not_passed(trainee: str, task) -> list[str]:
	"""Return names of prerequisite Lab Tasks the trainee has not yet passed."""
	missing = []
	for row in task.get("prerequisites") or []:
		prereq = row.prerequisite
		if not prereq:
			continue
		ok = frappe.db.exists(
			"Lab Submission",
			{
				"lab_task": prereq,
				"trainee": trainee,
				"status": "Passed",
			},
		)
		if not ok:
			missing.append(prereq)
	return missing


@frappe.whitelist()
def run_lab_verifier(submission: str) -> dict:
	"""Execute the Lab Task verifier for this submission (trainee owns doc, or System Manager)."""
	doc = frappe.get_doc("Lab Submission", submission)
	previous_status = doc.status

	allowed_roles = ("System Manager", "Lab Author", "Lab Admin")
	if doc.trainee != frappe.session.user and not any(
		r in frappe.get_roles() for r in allowed_roles
	):
		frappe.throw(_("Not permitted to run verifier for this submission."))

	task = frappe.get_doc("Lab Task", doc.lab_task)
	missing = _prerequisite_tasks_not_passed(doc.trainee, task)
	if missing:
		frappe.throw(
			_("Complete and pass prerequisite lab(s) before running the verifier: {0}").format(
				", ".join(missing)
			)
		)

	if not task.verifier_dotted_path:
		frappe.throw(_("This lab task has no verifier configured."))

	path = (task.verifier_dotted_path or "").strip()
	if not path.startswith(ALLOWED_VERIFIER_PREFIX):
		frappe.throw(_("Verifier must live under erp_lab.*"))

	try:
		fn = frappe.get_attr(path)
	except Exception as e:
		doc.db_set(
			{
				"checker_output": f"Import error: {path}\n{e!s}\n{traceback.format_exc()}",
				"status": "Failed",
				"score": 0,
			},
			update_modified=False,
		)
		frappe.db.commit()
		_notify_failed_if_new(doc.name, previous_status)
		return {"ok": False, "message": _("Invalid verifier path"), "passed": False}

	try:
		result = fn(submission=doc, task=task) or {}
	except Exception:
		doc.db_set(
			{
				"checker_output": traceback.format_exc(),
				"status": "Failed",
				"score": 0,
			},
			update_modified=False,
		)
		frappe.db.commit()
		_notify_failed_if_new(doc.name, previous_status)
		return {"ok": False, "message": _("Verifier crashed"), "passed": False}

	passed = bool(result.get("passed"))
	msg = result.get("message") or ("OK" if passed else "Check failed")
	score = float(result.get("score", 100.0 if passed else 0.0))

	doc.db_set(
		{
			"checker_output": json.dumps(result, indent=2, default=str),
			"status": "Passed" if passed else "Failed",
			"score": score,
			"reviewed_by": frappe.session.user,
			"reviewed_on": frappe.utils.now(),
		},
		update_modified=False,
	)
	frappe.db.commit()

	if not passed:
		_notify_failed_if_new(doc.name, previous_status)

	return {"ok": True, "message": msg, "passed": passed, "score": score}
