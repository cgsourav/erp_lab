# Copyright (c) 2026, Unicom and contributors
# License: MIT. See license.txt

"""Trainee-safe vs coach-visible lab checker output for portal APIs."""

from __future__ import annotations

import frappe
from frappe import _

_COACH_ROLES = frozenset({"Lab Author", "Lab Admin", "System Manager"})


def user_sees_full_checker_output(user: str | None = None) -> bool:
	"""Authors, admins, and system roles see raw checker output (tracebacks, import errors)."""
	user = user or frappe.session.user
	if user == "Administrator":
		return True
	return bool(_COACH_ROLES.intersection(set(frappe.get_roles(user))))


def checker_output_for_viewer(raw: str | None, user: str | None = None) -> str:
	"""Return checker_output suitable for the current user (scrub crashes for trainees)."""
	if user_sees_full_checker_output(user):
		return raw or ""
	text = (raw or "").strip()
	if not text:
		return ""
	if "Traceback (most recent call last)" in text:
		return _(
			"The automated checker hit an error. If this keeps happening, ask your coach or site administrator."
		)
	if text.startswith("Import error:") or text.startswith("\nImport error:"):
		return _("This lab's checker could not be loaded. Ask your curriculum administrator.")
	head = text[:120]
	if "Import error:" in head:
		return _("This lab's checker could not be loaded. Ask your curriculum administrator.")
	return raw or ""
