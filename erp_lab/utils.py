# Copyright (c) 2026, Unicom and contributors
# License: MIT. See license.txt

"""App helpers (apps screen, shared checks)."""

import frappe


def check_training_app_permission():
	"""Show ERP Lab on the Desk apps screen for any logged-in user (Training Hub is login-gated)."""
	return frappe.session.user != "Guest"
