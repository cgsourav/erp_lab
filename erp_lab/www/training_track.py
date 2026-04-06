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

	track_name = (frappe.form_dict.get("track_code") or "").strip()
	if not track_name:
		frappe.redirect("/training")

	context.no_cache = 1
	context.show_sidebar = True
	context.title = _("ERP Lab — Track overview")
	boot = {
		"csrf_token": csrf_token,
		"track_name": track_name,
		"desk_base": get_url().rstrip("/"),
		"hub_path": "/training",
		"guest_mode": bool(guest_portal_session()),
	}
	context.boot = get_boot_data()
	context.boot_json = json.dumps(boot, default=str)
