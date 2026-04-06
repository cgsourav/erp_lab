# Copyright (c) 2026, Unicom and contributors
# License: MIT. See license.txt

"""Extra permission checks for curriculum DocTypes (trainees read-only; authors edit)."""

import frappe

_CURRICULUM_DOCTYPES = frozenset(
	{
		"Lab Track",
		"Lab Scenario",
		"Lab Task",
		"Lab Prerequisite Line",
		"Lab Resource Line",
	}
)

_CURRICULUM_EDIT_ROLES = frozenset({"System Manager", "Lab Author", "Administrator"})


def user_can_view_draft_portal_tasks(user: str | None = None) -> bool:
	"""Authors and system roles may see Draft tasks on the website portal; trainees may not."""
	user = user or frappe.session.user
	if user == "Administrator":
		return True
	return bool(_CURRICULUM_EDIT_ROLES.intersection(set(frappe.get_roles(user))))


def curriculum_has_permission(doc, ptype=None, user=None):
	"""Deny write/create/delete/import on curriculum unless Lab Author / System Manager / Administrator."""
	doctype = getattr(doc, "doctype", None)
	if doctype not in _CURRICULUM_DOCTYPES:
		return None

	user = user or frappe.session.user
	if ptype in ("write", "create", "delete", "import"):
		if _CURRICULUM_EDIT_ROLES.intersection(set(frappe.get_roles(user))):
			return True
		return False
	return None
