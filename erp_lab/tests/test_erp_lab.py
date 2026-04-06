# Copyright (c) 2026, Unicom and contributors
# License: MIT. See license.txt

import unittest
from unittest.mock import patch

import frappe

from erp_lab.api.coach_analytics import get_coach_dashboard_stats, get_training_activity_summary
from erp_lab.api.portal_analytics import record_training_event
from erp_lab.api.portal_feedback import submit_lab_lesson_feedback
from erp_lab.api.lab_checker import _prerequisite_tasks_not_passed
from erp_lab.api.lab_progress import get_cohort_lab_progress
from erp_lab.api.portal import build_portal_curriculum, build_portal_track_overview
from erp_lab.api.portal_lesson import build_portal_task_lesson
from erp_lab.api.portal_submission import ensure_my_lab_submission
from erp_lab.checker_display import checker_output_for_viewer
from erp_lab.permissions import curriculum_has_permission
from erp_lab.constants import LAB_SANDBOX_ITEM_CODE
from erp_lab.verifiers import artefacts, builtin


def _task_codes_in_curriculum(cur: dict) -> set[str]:
	out: set[str] = set()
	for tr in cur.get("tracks") or []:
		for sec in tr.get("sections") or []:
			for t in sec.get("tasks") or []:
				tc = (t.get("task_code") or "").strip()
				if tc:
					out.add(tc)
	return out


class TestErpLab(unittest.TestCase):
	def test_verify_erpnext_installed(self):
		r = builtin.verify_erpnext_installed(submission=frappe._dict(), task=frappe._dict())
		self.assertIn("passed", r)
		self.assertTrue(r["passed"])
		self.assertIn("erpnext", frappe.get_installed_apps())

	def test_verify_foundations_lab001_pass_and_fail(self):
		ok = frappe._dict(status="Submitted", solution_notes="x" * 40)
		self.assertTrue(builtin.verify_foundations_lab001(submission=ok, task=None)["passed"])

		draft = frappe._dict(status="Draft", solution_notes="x" * 40)
		self.assertFalse(builtin.verify_foundations_lab001(submission=draft, task=None)["passed"])

		short = frappe._dict(status="Submitted", solution_notes="short")
		self.assertFalse(builtin.verify_foundations_lab001(submission=short, task=None)["passed"])

	def test_prerequisite_tasks_not_passed_empty_when_no_rows(self):
		task = frappe._dict(prerequisites=[])
		self.assertEqual(_prerequisite_tasks_not_passed("Administrator", task), [])

	def test_checker_output_trainee_scrubs_traceback(self):
		tb = 'Traceback (most recent call last):\n  File "x.py", line 1, in <module>\nRuntimeError: boom'
		with patch.object(frappe, "get_roles", return_value=["Lab Trainee"]):
			out = checker_output_for_viewer(tb, user="trainee_scrub@example.com")
		self.assertNotIn("Traceback", out)
		self.assertNotIn("RuntimeError", out)

	def test_checker_output_author_sees_raw_traceback(self):
		tb = 'Traceback (most recent call last):\n  File "x.py"\nError'
		with patch.object(frappe, "get_roles", return_value=["Lab Author"]):
			out = checker_output_for_viewer(tb, user="author_scrub@example.com")
		self.assertEqual(out, tb)

	def test_verify_expected_custom_doctype_exists(self):
		task = frappe._dict(verifier_expect_doctype="Lab Custom Ticket")
		sub = frappe._dict(status="Submitted", solution_notes="x" * 60)
		with (
			patch.object(frappe.db, "exists", return_value=True),
			patch.object(frappe.db, "get_value", return_value=1),
		):
			self.assertTrue(
				artefacts.verify_expected_custom_doctype_exists(submission=sub, task=task)["passed"]
			)
		task_bad = frappe._dict(verifier_expect_doctype="")
		self.assertFalse(
			artefacts.verify_expected_custom_doctype_exists(submission=sub, task=task_bad)["passed"]
		)

	def test_verify_expected_desk_page_exists(self):
		task = frappe._dict(verifier_expect_page="erp-lab-build-page")
		sub = frappe._dict(status="Submitted", solution_notes="x" * 55)
		with (
			patch.object(frappe.db, "exists", return_value=True),
			patch.object(frappe.db, "get_value", return_value="No"),
		):
			self.assertTrue(
				artefacts.verify_expected_desk_page_exists(submission=sub, task=task)["passed"]
			)

	def test_verify_stock_scout_lab(self):
		good_notes = f"{LAB_SANDBOX_ITEM_CODE} " + "x" * 100
		sub_ok = frappe._dict(status="Submitted", solution_notes=good_notes)
		with patch.object(frappe.db, "exists", return_value=True):
			self.assertTrue(builtin.verify_stock_scout_lab(submission=sub_ok, task=None)["passed"])

		sub_short = frappe._dict(status="Submitted", solution_notes=LAB_SANDBOX_ITEM_CODE + " short")
		with patch.object(frappe.db, "exists", return_value=True):
			self.assertFalse(builtin.verify_stock_scout_lab(submission=sub_short, task=None)["passed"])

	def test_lab_doctypes_exist(self):
		if not frappe.db.exists("DocType", "Lab Track"):
			self.skipTest("erp_lab DocTypes not on this site yet — run: bench --site <site> migrate")

		for dt in (
			"Lab Track",
			"Lab Scenario",
			"Lab Task",
			"Lab Submission",
			"Lab Prerequisite Line",
			"Lab Resource Line",
		):
			self.assertTrue(frappe.db.exists("DocType", dt), f"Missing DocType {dt}")

	def test_verify_app_installed(self):
		self.assertTrue(builtin.verify_app_installed("erpnext"))
		self.assertFalse(builtin.verify_app_installed("definitely_not_an_installed_app_xyz"))

	def test_optional_hrms_crm_orientation_verifiers(self):
		sub = frappe._dict(status="Submitted", solution_notes="x" * 40)
		with patch.object(builtin, "verify_app_installed", return_value=False):
			self.assertTrue(builtin.verify_hrms_orientation_lab(submission=sub, task=None)["passed"])
			self.assertTrue(builtin.verify_crm_orientation_lab(submission=sub, task=None)["passed"])
		with patch.object(builtin, "verify_app_installed", return_value=True):
			self.assertTrue(builtin.verify_hrms_orientation_lab(submission=sub, task=None)["passed"])

	def test_hrms_crm_deep_verifiers_skip_without_app(self):
		sub = frappe._dict(status="Submitted", solution_notes="x" * 80)
		with patch.object(builtin, "verify_app_installed", return_value=False):
			self.assertTrue(builtin.verify_hrms_employee_leave_lab(submission=sub, task=None)["passed"])
			self.assertTrue(builtin.verify_crm_lead_pipeline_lab(submission=sub, task=None)["passed"])

	def test_hrms_deep_substantive_when_app_installed(self):
		short = frappe._dict(status="Submitted", solution_notes="employee leave short")
		ok_notes = (
			"I reviewed the Employee list and our leave policy for time off requests. "
			"Next I will confirm approval routing with HR."
		)
		good = frappe._dict(status="Submitted", solution_notes=ok_notes)
		with patch.object(builtin, "verify_app_installed", return_value=True):
			self.assertFalse(builtin.verify_hrms_employee_leave_lab(submission=short, task=None)["passed"])
		with patch.object(builtin, "verify_app_installed", return_value=True), patch.object(
			frappe.db, "count", return_value=0
		):
			self.assertTrue(builtin.verify_hrms_employee_leave_lab(submission=good, task=None)["passed"])

	def test_crm_deep_requires_doctype_token_when_present(self):
		base = (
			"I mapped our pipeline stages and one opportunity record for revenue tracking. "
			"Still aligning fields with ERPNext Selling."
		)
		sub_no_dt = frappe._dict(status="Submitted", solution_notes=base)
		sub_with = frappe._dict(
			status="Submitted",
			solution_notes=base + " I opened the Lead list view in Desk.",
		)

		def _crm_doctype_exists(dt, name=None):
			return dt == "DocType" and name in ("Lead", "CRM Lead", "Deal", "CRM Deal")

		with patch.object(builtin, "verify_app_installed", return_value=True), patch.object(
			frappe.db, "exists", side_effect=_crm_doctype_exists
		):
			self.assertFalse(builtin.verify_crm_lead_pipeline_lab(submission=sub_no_dt, task=None)["passed"])
			self.assertTrue(builtin.verify_crm_lead_pipeline_lab(submission=sub_with, task=None)["passed"])

	def test_build_portal_curriculum_structure(self):
		if not frappe.db.exists("DocType", "Lab Track"):
			self.skipTest("erp_lab DocTypes not on this site yet — run: bench --site <site> migrate")
		out = build_portal_curriculum()
		self.assertIn("tracks", out)
		self.assertIsInstance(out["tracks"], list)
		for tr in out["tracks"]:
			self.assertIn("sections", tr)
			self.assertIn("estimated_hours_total", tr)

	def test_build_portal_curriculum_q_filter_no_match(self):
		if not frappe.db.exists("DocType", "Lab Track"):
			self.skipTest("erp_lab DocTypes not on this site yet — run: bench --site <site> migrate")
		out = build_portal_curriculum(q="zzzznomatchzzzz-lab-query-erp-lab")
		self.assertEqual(out["tracks"], [])

	def test_curriculum_has_permission_denies_trainee_write(self):
		if not frappe.db.exists("DocType", "Lab Task"):
			self.skipTest("erp_lab DocTypes not on this site yet — run: bench --site <site> migrate")
		name = frappe.db.get_value("Lab Task", {}, "name")
		if not name:
			self.skipTest("No Lab Task rows to test with")
		doc = frappe.get_doc("Lab Task", name)
		user = "erp_lab_perm_test_trainee@example.com"
		if frappe.db.exists("User", user):
			frappe.delete_doc("User", user, force=True, ignore_permissions=True)
		frappe.get_doc(
			{
				"doctype": "User",
				"email": user,
				"first_name": "Trainee",
				"send_welcome_email": 0,
				"roles": [{"role": "Lab Trainee"}],
			}
		).insert(ignore_permissions=True)
		try:
			self.assertFalse(
				curriculum_has_permission(doc, ptype="write", user=user),
				"Lab Trainee must not receive write on curriculum",
			)
		finally:
			frappe.delete_doc("User", user, force=True, ignore_permissions=True)

	def test_get_coach_dashboard_stats_requires_coach_role(self):
		if not frappe.db.exists("DocType", "Lab Track"):
			self.skipTest("erp_lab DocTypes not on this site yet — run: bench --site <site> migrate")
		frappe.set_user("Guest")
		with self.assertRaises(frappe.PermissionError):
			get_coach_dashboard_stats()
		frappe.set_user("Administrator")
		out = get_coach_dashboard_stats()
		self.assertIn("stale_open_submissions", out)
		self.assertIn("submission_stats_by_track", out)

	def test_get_cohort_lab_progress_requires_coaching_role(self):
		if not frappe.db.exists("DocType", "Lab Track"):
			self.skipTest("erp_lab DocTypes not on this site yet — run: bench --site <site> migrate")

		frappe.set_user("Guest")
		with self.assertRaises(frappe.PermissionError):
			get_cohort_lab_progress()
		frappe.set_user("Administrator")
		out = get_cohort_lab_progress()
		self.assertIn("rows", out)
		self.assertIn("summary_by_trainee", out)

	def test_portal_task_lesson_simple_hides_verifier_path(self):
		if not frappe.db.exists("Lab Task", "LAB-001-HELLO"):
			self.skipTest("Seeded LAB-001 not present")
		frappe.set_user("Administrator")
		simple = build_portal_task_lesson("LAB-001-HELLO", simple_mode=True)
		self.assertIn("instructions_html", simple)
		self.assertIn("prerequisites", simple)
		self.assertIn("track_code", simple)
		self.assertIn("track_description_html", simple)
		self.assertIn("track_canonical_links_html", simple)
		self.assertIn("scenario_narrative_html", simple)
		self.assertIn("scenario_objectives_html", simple)
		self.assertEqual((simple.get("scenario_constraints_html") or "").strip(), "")
		self.assertIsNone(simple.get("verifier_dotted_path"))
		full = build_portal_task_lesson("LAB-001-HELLO", simple_mode=False)
		self.assertTrue(full.get("verifier_dotted_path"))
		self.assertTrue(full.get("scenario_constraints_html") or full.get("scenario_stakeholders_html"))

	def test_build_portal_track_overview_structure(self):
		if not frappe.db.exists("Lab Track", "FOUNDATIONS"):
			self.skipTest("Seeded FOUNDATIONS track not present")
		frappe.set_user("Administrator")
		out = build_portal_track_overview("FOUNDATIONS")
		self.assertEqual(out["name"], "FOUNDATIONS")
		self.assertIn("title", out)
		self.assertIn("description_html", out)
		self.assertIn("canonical_links_html", out)
		self.assertIn("sections", out)
		self.assertIn("estimated_hours_total", out)

	def test_portal_task_lesson_not_found(self):
		if not frappe.db.exists("DocType", "Lab Task"):
			self.skipTest("erp_lab DocTypes not on this site yet — run: bench --site <site> migrate")
		frappe.set_user("Administrator")
		with self.assertRaises(frappe.ValidationError):
			build_portal_task_lesson("NO-SUCH-LAB-TASK-CODE-99999", simple_mode=True)

	def test_ensure_my_lab_submission_idempotent(self):
		if not frappe.db.exists("Lab Task", "LAB-001-HELLO"):
			self.skipTest("Seeded LAB-001 not present")
		frappe.set_user("Administrator")
		existing = frappe.db.get_value(
			"Lab Submission",
			{"lab_task": "LAB-001-HELLO", "trainee": "Administrator"},
			"name",
		)
		if existing:
			frappe.delete_doc("Lab Submission", existing, force=True, ignore_permissions=True)
		first = ensure_my_lab_submission(lab_task="LAB-001-HELLO")
		self.assertTrue(first.get("created"))
		second = ensure_my_lab_submission(lab_task="LAB-001-HELLO")
		self.assertFalse(second.get("created"))
		self.assertEqual(first["name"], second["name"])
		frappe.delete_doc("Lab Submission", first["name"], force=True, ignore_permissions=True)

	def test_ensure_my_lab_submission_rejects_guest(self):
		if not frappe.db.exists("DocType", "Lab Task"):
			self.skipTest("erp_lab DocTypes not on this site yet — run: bench --site <site> migrate")
		frappe.set_user("Guest")
		with self.assertRaises(frappe.ValidationError):
			ensure_my_lab_submission(lab_task="LAB-001-HELLO")
		frappe.set_user("Administrator")

	def test_record_training_event_guest_blocked_without_guest_read(self):
		frappe.set_user("Guest")
		with patch("erp_lab.api.portal_analytics.guest_curriculum_read_enabled", return_value=False):
			with self.assertRaises(frappe.ValidationError):
				record_training_event(event_type="hub_view", path="/training")
		frappe.set_user("Administrator")

	def test_record_training_event_guest_hub_view_when_guest_read_on(self):
		if not frappe.db.exists("DocType", "Lab Training Event"):
			self.skipTest("Lab Training Event DocType missing")
		frappe.set_user("Guest")
		with patch("erp_lab.api.portal_analytics.guest_curriculum_read_enabled", return_value=True):
			r = record_training_event(event_type="hub_view", path="/training")
			self.assertTrue(r.get("ok"))
			name = r.get("name")
			self.assertTrue(name)
			frappe.delete_doc("Lab Training Event", name, force=True, ignore_permissions=True)
		frappe.set_user("Administrator")

	def test_draft_task_hidden_from_trainee_curriculum(self):
		if not frappe.db.exists("Lab Task", "LAB-001-HELLO"):
			self.skipTest("Seeded LAB-001 not present")
		if not frappe.db.has_column("Lab Task", "portal_status"):
			self.skipTest("portal_status column missing")
		user = "erp_lab_draft_curriculum_test@example.com"
		if frappe.db.exists("User", user):
			frappe.delete_doc("User", user, force=True, ignore_permissions=True)
		frappe.get_doc(
			{
				"doctype": "User",
				"email": user,
				"first_name": "DraftTest",
				"send_welcome_email": 0,
				"roles": [{"role": "Lab Trainee"}],
			}
		).insert(ignore_permissions=True)
		frappe.db.set_value("Lab Task", "LAB-001-HELLO", "portal_status", "Draft")
		try:
			frappe.set_user(user)
			cur = build_portal_curriculum()
			self.assertNotIn("LAB-001-HELLO", _task_codes_in_curriculum(cur))
			frappe.set_user("Administrator")
			author = "erp_lab_draft_author_test@example.com"
			if frappe.db.exists("User", author):
				frappe.delete_doc("User", author, force=True, ignore_permissions=True)
			frappe.get_doc(
				{
					"doctype": "User",
					"email": author,
					"first_name": "AuthorDraft",
					"send_welcome_email": 0,
					"roles": [{"role": "Lab Author"}],
				}
			).insert(ignore_permissions=True)
			frappe.set_user(author)
			cur_auth = build_portal_curriculum()
			self.assertIn("LAB-001-HELLO", _task_codes_in_curriculum(cur_auth))
			frappe.delete_doc("User", author, force=True, ignore_permissions=True)
		finally:
			frappe.db.set_value("Lab Task", "LAB-001-HELLO", "portal_status", "Published")
			frappe.set_user("Administrator")
			frappe.delete_doc("User", user, force=True, ignore_permissions=True)

	def test_submit_lab_lesson_feedback_round_trip(self):
		if not frappe.db.exists("DocType", "Lab Lesson Feedback"):
			self.skipTest("Lab Lesson Feedback DocType missing")
		if not frappe.db.exists("Lab Task", "LAB-001-HELLO"):
			self.skipTest("Seeded LAB-001 not present")
		frappe.set_user("Administrator")
		out = submit_lab_lesson_feedback(task_code="LAB-001-HELLO", rating=4, feedback="ok")
		self.assertTrue(out.get("name"))
		try:
			doc = frappe.get_doc("Lab Lesson Feedback", out["name"])
			self.assertEqual(doc.user, "Administrator")
		finally:
			frappe.delete_doc("Lab Lesson Feedback", out["name"], force=True, ignore_permissions=True)

	def test_get_training_activity_summary_requires_coach(self):
		if not frappe.db.exists("DocType", "Lab Training Event"):
			self.skipTest("Lab Training Event DocType missing")
		frappe.set_user("Guest")
		with self.assertRaises(frappe.PermissionError):
			get_training_activity_summary()
		frappe.set_user("Administrator")
		summary = get_training_activity_summary(days=7)
		self.assertIn("rows", summary)
		self.assertIn("days", summary)
