# Copyright (c) 2026, Unicom and contributors
# License: MIT. See license.txt

import json
from urllib.parse import quote

import frappe
from frappe import _
from frappe.sessions import get_csrf_token
from frappe.utils import get_url
from frappe.website.utils import get_boot_data

from erp_lab.guest_portal import guest_curriculum_read_enabled, guest_portal_session

no_cache = 1


def get_context(context):
	is_guest = frappe.session.user == "Guest"
	if is_guest and not guest_curriculum_read_enabled():
		frappe.redirect("/login?redirect-to=" + quote(frappe.request.path if frappe.request else "/training"))

	csrf_token = get_csrf_token()
	context.csrf_token = csrf_token

	task_code = (frappe.form_dict.get("task_code") or "").strip()
	if not task_code:
		frappe.redirect("/training")

	context.no_cache = 1
	context.show_sidebar = True
	context.title = _("ERP Lab — Lesson")

	roles = set(frappe.get_roles()) if not is_guest else set()
	boot = {
		"csrf_token": csrf_token,
		"task_code": task_code,
		"desk_base": get_url().rstrip("/"),
		"hub_path": "/training",
		"show_desk_power_links": False
		if guest_portal_session()
		else bool(roles & {"Lab Author", "System Manager", "Lab Admin"}),
		"guest_mode": bool(guest_portal_session()),
	}
	context.boot = get_boot_data()
	context.boot_json = json.dumps(boot, default=str)
