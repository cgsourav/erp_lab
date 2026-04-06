# Copyright (c) 2026, Unicom and contributors
# License: MIT. See license.txt

"""Optional public (Guest) read-only access to Training Hub curriculum."""

from __future__ import annotations

import frappe


def guest_curriculum_read_enabled() -> bool:
	if not frappe.db.exists("DocType", "Lab Settings"):
		return False
	if not frappe.db.exists("Lab Settings", "Lab Settings"):
		return False
	return bool(
		frappe.db.get_value("Lab Settings", "Lab Settings", "allow_guest_curriculum_read")
	)


def guest_portal_session() -> bool:
	return frappe.session.user == "Guest" and guest_curriculum_read_enabled()
