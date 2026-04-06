# Copyright (c) 2026, Unicom and contributors
# License: MIT. See license.txt

import json
from urllib.parse import quote

import frappe
from frappe import _
from frappe.sessions import get_csrf_token
from frappe.utils import get_url
from frappe.website.utils import get_boot_data

from erp_lab.api.lab_progress import compute_my_lab_progress
from erp_lab.api.onboarding import get_onboarding_payload_for_user
from erp_lab.api.portal import build_portal_curriculum
from erp_lab.guest_portal import guest_curriculum_read_enabled

no_cache = 1


def get_context(context):
	is_guest = frappe.session.user == "Guest"
	if is_guest and not guest_curriculum_read_enabled():
		frappe.redirect("/login?redirect-to=" + quote("/training"))

	csrf_token = get_csrf_token()
	context.csrf_token = csrf_token

	roles = set(frappe.get_roles()) if not is_guest else set()
	context.no_cache = 1
	context.show_sidebar = True
	context.title = _("ERP Lab — Training Hub")

	if is_guest:
		boot = {
			"csrf_token": csrf_token,
			"curriculum": build_portal_curriculum(),
			"progress": {
				"summary": {"total_tasks": 0, "passed": 0, "in_progress": 0, "no_submission": 0},
				"rows": [],
			},
			"onboarding": {},
			"desk_base": get_url().rstrip("/"),
			"show_coach_link": False,
			"guest_mode": True,
		}
	else:
		boot = {
			"csrf_token": csrf_token,
			"curriculum": build_portal_curriculum(),
			"progress": compute_my_lab_progress(),
			"onboarding": get_onboarding_payload_for_user(),
			"desk_base": get_url().rstrip("/"),
			"show_coach_link": bool(roles & {"Lab Author", "System Manager", "Lab Admin"}),
			"coach_report_route": "/app/query-report/Lab%20Progress%20By%20Trainee",
			"coach_at_risk_route": "/app/query-report/Lab%20Learners%20At%20Risk",
			"guest_mode": False,
		}
	context.boot = get_boot_data()
	context.boot_json = json.dumps(boot, default=str)
