# Copyright (c) 2026, Unicom and contributors
# License: MIT. See license.txt

"""Lab roles, Custom DocPerms, and portal-status backfill. Safe to run on every migrate."""

import frappe


def _ensure_lab_trainee_role():
	if frappe.db.exists("Role", "Lab Trainee"):
		return
	doc = frappe.get_doc(
		{
			"doctype": "Role",
			"role_name": "Lab Trainee",
			"desk_access": 1,
		}
	)
	doc.insert(ignore_permissions=True)


def _ensure_lab_author_role():
	if frappe.db.exists("Role", "Lab Author"):
		return
	frappe.get_doc(
		{"doctype": "Role", "role_name": "Lab Author", "desk_access": 1},
	).insert(ignore_permissions=True)


def _ensure_lab_admin_role():
	if frappe.db.exists("Role", "Lab Admin"):
		return
	frappe.get_doc(
		{"doctype": "Role", "role_name": "Lab Admin", "desk_access": 1},
	).insert(ignore_permissions=True)


def _backfill_lab_task_portal_status():
	# has_column expects the DocType name (e.g. "Lab Task"), not the SQL table name.
	if not frappe.db.exists("DocType", "Lab Task"):
		return
	if not frappe.db.has_column("Lab Task", "portal_status"):
		return
	frappe.db.sql(
		"""
		UPDATE `tabLab Task`
		SET portal_status = 'Published'
		WHERE portal_status IS NULL OR portal_status = ''
		"""
	)


def _upsert_custom_docperm(doctype, role, if_owner=0, **flags):
	"""Create or update one Custom DocPerm row (standard + custom perms live on same doctype)."""
	filters = {"parent": doctype, "role": role, "permlevel": 0, "if_owner": if_owner}
	name = frappe.db.get_value("Custom DocPerm", filters, "name")
	if name:
		doc = frappe.get_doc("Custom DocPerm", name)
	else:
		doc = frappe.new_doc("Custom DocPerm")
		doc.parent = doctype
		doc.parenttype = "DocType"
		doc.parentfield = "permissions"
		doc.role = role
		doc.permlevel = 0
		doc.if_owner = if_owner

	for key, val in flags.items():
		setattr(doc, key, val)

	doc.save(ignore_permissions=True)


def _ensure_trainee_permissions():
	for dt in (
		"Lab Track",
		"Lab Scenario",
		"Lab Task",
		"Lab Submission",
		"Lab Resource Line",
		"Lab Prerequisite Line",
	):
		frappe.permissions.setup_custom_perms(dt)

	# Curriculum: read-only; no report/export so trainees cannot extract curriculum via Report Builder.
	_read_only = dict(
		read=1,
		write=0,
		create=0,
		delete=0,
		submit=0,
		cancel=0,
		amend=0,
		email=0,
		export=0,
		print=1,
		report=0,
		share=0,
		select=0,
	)
	_read_only["import"] = 0
	for dt in (
		"Lab Track",
		"Lab Scenario",
		"Lab Task",
		"Lab Prerequisite Line",
		"Lab Resource Line",
	):
		_upsert_custom_docperm(dt, "Lab Trainee", if_owner=0, **_read_only)

	_sub_own = dict(
		read=1,
		write=1,
		create=1,
		delete=1,
		submit=0,
		cancel=0,
		amend=0,
		email=0,
		export=1,
		print=1,
		report=1,
		share=0,
		select=0,
	)
	_sub_own["import"] = 0
	_upsert_custom_docperm("Lab Submission", "Lab Trainee", if_owner=1, **_sub_own)

	if frappe.db.exists("DocType", "Lab Lesson Feedback"):
		frappe.permissions.setup_custom_perms("Lab Lesson Feedback")
		_upsert_custom_docperm("Lab Lesson Feedback", "Lab Trainee", if_owner=1, **_sub_own)

	frappe.clear_cache()


def _ensure_lab_author_permissions():
	frappe.permissions.setup_custom_perms("Lab Resource Line")

	_full = dict(
		read=1,
		write=1,
		create=1,
		delete=1,
		submit=0,
		cancel=0,
		amend=0,
		email=0,
		export=1,
		print=1,
		report=1,
		share=0,
		select=1,
	)
	_full["import"] = 1
	for dt in ("Lab Track", "Lab Scenario", "Lab Task", "Lab Resource Line"):
		if not frappe.db.exists(
			"Custom DocPerm", {"parent": dt, "role": "Lab Author", "permlevel": 0, "if_owner": 0}
		):
			_upsert_custom_docperm(dt, "Lab Author", if_owner=0, **_full)

	_read_subs = dict(
		read=1,
		write=0,
		create=0,
		delete=0,
		submit=0,
		cancel=0,
		amend=0,
		email=0,
		export=1,
		print=1,
		report=1,
		share=0,
		select=1,
	)
	_read_subs["import"] = 0
	if not frappe.db.exists(
		"Custom DocPerm", {"parent": "Lab Submission", "role": "Lab Author", "permlevel": 0, "if_owner": 0}
	):
		_upsert_custom_docperm("Lab Submission", "Lab Author", if_owner=0, **_read_subs)

	if frappe.db.exists("DocType", "Lab Lesson Feedback") and not frappe.db.exists(
		"Custom DocPerm", {"parent": "Lab Lesson Feedback", "role": "Lab Author", "permlevel": 0, "if_owner": 0}
	):
		_upsert_custom_docperm("Lab Lesson Feedback", "Lab Author", if_owner=0, **_read_subs)

	frappe.clear_cache()


def _ensure_lab_admin_permissions():
	"""L&D: read curriculum + export/report; read all submissions; no curriculum edit (has_permission hook)."""
	if not frappe.db.exists("Role", "Lab Admin"):
		return

	_read_curriculum = dict(
		read=1,
		write=0,
		create=0,
		delete=0,
		submit=0,
		cancel=0,
		amend=0,
		email=0,
		export=1,
		print=1,
		report=1,
		share=0,
		select=1,
	)
	_read_curriculum["import"] = 0
	for dt in (
		"Lab Track",
		"Lab Scenario",
		"Lab Task",
		"Lab Prerequisite Line",
		"Lab Resource Line",
	):
		if frappe.db.exists("DocType", dt):
			frappe.permissions.setup_custom_perms(dt)
			_upsert_custom_docperm(dt, "Lab Admin", if_owner=0, **_read_curriculum)

	_read_subs = dict(
		read=1,
		write=0,
		create=0,
		delete=0,
		submit=0,
		cancel=0,
		amend=0,
		email=0,
		export=1,
		print=1,
		report=1,
		share=0,
		select=1,
	)
	_read_subs["import"] = 0
	_upsert_custom_docperm("Lab Submission", "Lab Admin", if_owner=0, **_read_subs)

	if frappe.db.exists("DocType", "Lab Lesson Feedback"):
		frappe.permissions.setup_custom_perms("Lab Lesson Feedback")
		_upsert_custom_docperm("Lab Lesson Feedback", "Lab Admin", if_owner=0, **_read_subs)

	if frappe.db.exists("DocType", "Lab Onboarding Progress"):
		frappe.permissions.setup_custom_perms("Lab Onboarding Progress")

	_settings_read = dict(
		read=1,
		write=0,
		create=0,
		delete=0,
		submit=0,
		cancel=0,
		amend=0,
		email=0,
		export=0,
		print=0,
		report=0,
		share=0,
		select=0,
	)
	_settings_read["import"] = 0
	if frappe.db.exists("DocType", "Lab Settings"):
		frappe.permissions.setup_custom_perms("Lab Settings")
		_upsert_custom_docperm("Lab Settings", "Lab Admin", if_owner=0, **_settings_read)

	frappe.clear_cache()


def _ensure_lab_training_event_docperms():
	if not frappe.db.exists("DocType", "Lab Training Event"):
		return
	frappe.permissions.setup_custom_perms("Lab Training Event")


def run_roles_permissions_phase() -> None:
	_ensure_lab_trainee_role()
	_ensure_lab_author_role()
	_ensure_lab_admin_role()
	_backfill_lab_task_portal_status()
	_ensure_trainee_permissions()
	_ensure_lab_author_permissions()
	_ensure_lab_admin_permissions()
	_ensure_lab_training_event_docperms()
