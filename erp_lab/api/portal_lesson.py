# Copyright (c) 2026, Unicom and contributors
# License: MIT. See license.txt

"""Training Hub task lesson: full instructional payload for /training/task/<code>."""

from __future__ import annotations

from typing import Any

import frappe
from frappe import _
from frappe.utils import sanitize_html
from frappe.utils.data import escape_html

from erp_lab.checker_display import checker_output_for_viewer
from erp_lab.guest_portal import guest_curriculum_read_enabled, guest_portal_session
from erp_lab.permissions import user_can_view_draft_portal_tasks

# ERPNext / Desk paths (suffix after site base, for logged-in Desk users).
_DESK_BY_MODULE: dict[str, list[dict[str, str]]] = {
	"": [{"label": "Desk home", "path": "/app"}],
	"Core Frappe": [
		{"label": "Desk home", "path": "/app"},
		{"label": "DocType List", "path": "/app/List/DocType/List"},
		{"label": "Workspace", "path": "/app"},
	],
	"Stock": [
		{"label": "Desk home", "path": "/app"},
		{"label": "Items", "path": "/app/item"},
		{"label": "Stock Entry", "path": "/app/stock-entry"},
	],
	"Accounts": [
		{"label": "Desk home", "path": "/app"},
		{"label": "Chart of Accounts", "path": "/app/Tree/Account"},
		{"label": "Company", "path": "/app/company"},
	],
	"Buying": [
		{"label": "Desk home", "path": "/app"},
		{"label": "Supplier", "path": "/app/supplier"},
	],
	"Selling": [
		{"label": "Desk home", "path": "/app"},
		{"label": "Customer", "path": "/app/customer"},
	],
	"Manufacturing": [
		{"label": "Desk home", "path": "/app"},
		{"label": "BOM", "path": "/app/bom"},
	],
	"Projects": [{"label": "Desk home", "path": "/app"}, {"label": "Project", "path": "/app/project"}],
	"HR": [{"label": "Desk home", "path": "/app"}, {"label": "Employee", "path": "/app/employee"}],
	"CRM": [{"label": "Desk home", "path": "/app"}],
	"Assets": [{"label": "Desk home", "path": "/app"}, {"label": "Asset", "path": "/app/asset"}],
	"Mixed": [{"label": "Desk home", "path": "/app"}],
}

_APP_EXTRA_DESK: dict[str, list[dict[str, str]]] = {
	"hrms": [{"label": "HR workspace", "path": "/app"}],
	"crm": [{"label": "CRM (if installed)", "path": "/app"}],
}


def _desk_links(module: str | None, frappe_app: str | None) -> list[dict[str, str]]:
	key = (module or "").strip() or ""
	links = [dict(x) for x in _DESK_BY_MODULE.get(key, _DESK_BY_MODULE[""])]
	app = (frappe_app or "").strip().lower()
	if app and app in _APP_EXTRA_DESK:
		links.extend(dict(x) for x in _APP_EXTRA_DESK[app])
	# de-dupe by path
	seen: set[str] = set()
	out: list[dict[str, str]] = []
	for row in links:
		p = row.get("path") or ""
		if p in seen:
			continue
		seen.add(p)
		out.append(row)
	return out


def _md_html(text: str | None) -> str:
	if not text:
		return ""
	return frappe.utils.markdown(str(text), sanitize=True, linkify=True)


def _text_editor_html(html: str | None) -> str:
	if not html:
		return ""
	return sanitize_html(str(html), linkify=True)


def _canonical_links_html(text: str | None) -> str:
	"""Build list HTML with real anchors.

	Do not use markdown autolinks like ``<https://...>``: ``frappe.utils.markdown`` treats
	that string as HTML (``is_html`` matches ``<h``) and skips conversion, so angle brackets
	show up as plain text.
	"""
	lines = [ln.strip() for ln in str(text or "").splitlines() if ln.strip()]
	if not lines:
		return ""
	parts: list[str] = []
	for line in lines:
		low = line.lower()
		if low.startswith("http://") or low.startswith("https://"):
			e = escape_html(line)
			parts.append(f'<li><a href="{e}" rel="noopener noreferrer" target="_blank">{e}</a></li>')
		else:
			parts.append(f"<li>{escape_html(line)}</li>")
	raw = "<ul>" + "".join(parts) + "</ul>"
	return sanitize_html(raw, always_sanitize=True)


def _load_track_context(track_name: str) -> dict[str, Any]:
	if guest_portal_session():
		doc = frappe.get_doc("Lab Track", track_name, ignore_permissions=True)
		if not doc.is_active:
			frappe.throw(_("This track is not active."), frappe.ValidationError)
	else:
		doc = frappe.get_doc("Lab Track", track_name)
		if not frappe.has_permission("Lab Track", "read", doc):
			frappe.throw(_("Not permitted to read this track."), frappe.PermissionError)
	return {
		"track_code": doc.track_code or doc.name,
		"track_description_html": _text_editor_html(doc.description),
		"track_canonical_links_html": _canonical_links_html(doc.canonical_links),
	}


def _load_scenario_context(scenario_name: str, *, simple_mode: bool) -> dict[str, Any]:
	if guest_portal_session():
		doc = frappe.get_doc("Lab Scenario", scenario_name, ignore_permissions=True)
	else:
		doc = frappe.get_doc("Lab Scenario", scenario_name)
		if not frappe.has_permission("Lab Scenario", "read", doc):
			frappe.throw(_("Not permitted to read this scenario."), frappe.PermissionError)
	out: dict[str, Any] = {
		"scenario_code": doc.scenario_code or doc.name,
		"scenario_narrative_html": _md_html(doc.narrative),
		"scenario_objectives_html": _text_editor_html(doc.objectives),
		"scenario_constraints_html": "",
		"scenario_stakeholders_html": "",
		"scenario_fixture_html": "",
	}
	if not simple_mode:
		out["scenario_constraints_html"] = _md_html(doc.constraints_and_assumptions)
		out["scenario_stakeholders_html"] = _md_html(doc.process_stakeholders)
		out["scenario_fixture_html"] = _md_html(doc.fixture_notes)
	return out


def _resolve_task(task_code: str):
	code = (task_code or "").strip()
	if not code:
		frappe.throw(_("Task code is required."))
	if not frappe.db.exists("Lab Task", code):
		frappe.throw(_("Lab Task not found."))
	if guest_portal_session():
		doc = frappe.get_doc("Lab Task", code, ignore_permissions=True)
		active_tracks = frappe.get_all("Lab Track", filters={"is_active": 1}, pluck="name")
		if doc.lab_track not in active_tracks:
			frappe.throw(_("This task is not on an active track."), frappe.PermissionError)
		if (getattr(doc, "portal_status", None) or "Published") != "Published":
			frappe.throw(_("This lesson is not published yet."), frappe.PermissionError)
		return doc

	doc = frappe.get_doc("Lab Task", code)
	if not frappe.has_permission("Lab Task", "read", doc):
		frappe.throw(_("Not permitted to read this lab."), frappe.PermissionError)

	active_tracks = frappe.get_all("Lab Track", filters={"is_active": 1}, pluck="name")
	if doc.lab_track not in active_tracks:
		frappe.throw(_("This task is not on an active track."), frappe.PermissionError)
	if (getattr(doc, "portal_status", None) or "Published") == "Draft" and not user_can_view_draft_portal_tasks():
		frappe.throw(_("This lesson is not published yet."), frappe.PermissionError)
	return doc


def _prerequisite_rows(task_doc) -> list[dict[str, str]]:
	out: list[dict[str, str]] = []
	for row in task_doc.get("prerequisites") or []:
		code = row.prerequisite
		if not code:
			continue
		title = frappe.db.get_value("Lab Task", code, "title") or code
		out.append({"task_code": code, "title": title})
	return out


def _resource_rows(task_doc) -> list[dict[str, Any]]:
	rows: list[dict[str, Any]] = []
	for row in task_doc.get("lab_resources") or []:
		if not row.url:
			continue
		rows.append(
			{
				"title": row.title,
				"url": row.url,
				"resource_kind": row.resource_kind,
			}
		)
	return rows


def build_portal_task_lesson(task_code: str, simple_mode: bool = True) -> dict[str, Any]:
	"""Permission-checked lesson payload + optional current-user submission summary."""
	if frappe.session.user == "Guest" and not guest_curriculum_read_enabled():
		frappe.throw(_("Login required"))

	if guest_portal_session():
		simple_mode = True

	task_doc = _resolve_task(task_code)
	track_title = frappe.db.get_value("Lab Track", task_doc.lab_track, "title") or task_doc.lab_track
	scenario_title = None
	if task_doc.lab_scenario:
		scenario_title = frappe.db.get_value("Lab Scenario", task_doc.lab_scenario, "title")

	track_ctx = _load_track_context(task_doc.lab_track)

	user = frappe.session.user
	guest = guest_portal_session()

	sub_row = None
	my_fb = None
	if not guest:
		sub_row = frappe.db.get_value(
			"Lab Submission",
			{"trainee": user, "lab_task": task_doc.name},
			[
				"name",
				"status",
				"score",
				"solution_summary",
				"solution_notes",
				"implementation_stack",
				"artifact_reference",
				"checker_output",
			],
			as_dict=True,
		)
		my_fb = frappe.db.get_value(
			"Lab Lesson Feedback",
			{"lab_task": task_doc.name, "user": user},
			["rating", "feedback"],
			as_dict=True,
		)
		if sub_row:
			sub_row = dict(sub_row)
			sub_row["checker_output"] = checker_output_for_viewer(sub_row.get("checker_output"), user)

	payload: dict[str, Any] = {
		"guest_mode": guest,
		"task_name": task_doc.name,
		"task_code": task_doc.task_code,
		"title": task_doc.title,
		"lab_track": task_doc.lab_track,
		"track_title": track_title,
		"scenario_title": scenario_title,
		**track_ctx,
		"difficulty": task_doc.difficulty,
		"estimated_hours": task_doc.estimated_hours,
		"erpnext_module": task_doc.erpnext_module,
		"frappe_app": task_doc.frappe_app,
		"instructions": task_doc.instructions or "",
		"acceptance_criteria": task_doc.acceptance_criteria or "",
		"reference_links": task_doc.reference_links or "",
		"instructions_html": _md_html(task_doc.instructions),
		"acceptance_criteria_html": _md_html(task_doc.acceptance_criteria),
		"reference_links_html": _md_html(task_doc.reference_links),
		"prerequisites": _prerequisite_rows(task_doc),
		"resources": _resource_rows(task_doc),
		"desk_links": [] if guest else _desk_links(task_doc.erpnext_module, task_doc.frappe_app),
		"submission": sub_row,
		"my_lesson_feedback": my_fb,
	}

	if task_doc.lab_scenario:
		scen_ctx = _load_scenario_context(task_doc.lab_scenario, simple_mode=simple_mode)
		payload["scenario_code"] = scen_ctx["scenario_code"]
		payload["scenario_narrative_html"] = scen_ctx["scenario_narrative_html"]
		payload["scenario_objectives_html"] = scen_ctx["scenario_objectives_html"]
		payload["scenario_constraints_html"] = scen_ctx["scenario_constraints_html"]
		payload["scenario_stakeholders_html"] = scen_ctx["scenario_stakeholders_html"]
		payload["scenario_fixture_html"] = scen_ctx["scenario_fixture_html"]
	else:
		payload["scenario_code"] = None
		payload["scenario_narrative_html"] = ""
		payload["scenario_objectives_html"] = ""
		payload["scenario_constraints_html"] = ""
		payload["scenario_stakeholders_html"] = ""
		payload["scenario_fixture_html"] = ""

	if not simple_mode:
		payload["verifier_dotted_path"] = task_doc.verifier_dotted_path
		payload["lab_scenario"] = task_doc.lab_scenario
		payload["verifier_expect_doctype"] = task_doc.verifier_expect_doctype
		payload["verifier_expect_page"] = task_doc.verifier_expect_page
	else:
		payload["verifier_dotted_path"] = None
		payload["lab_scenario"] = None
		payload["verifier_expect_doctype"] = None
		payload["verifier_expect_page"] = None

	return payload


def _parse_simple_mode(simple_mode) -> bool:
	if isinstance(simple_mode, bool):
		return simple_mode
	if simple_mode is None:
		return True
	s = str(simple_mode).strip().lower()
	if s in ("0", "false", "no", ""):
		return False
	if s in ("1", "true", "yes"):
		return True
	if str(simple_mode).isdigit():
		return bool(int(simple_mode))
	return True


@frappe.whitelist(allow_guest=True)
def get_portal_task_lesson(task_code: str | None = None, simple_mode=None) -> dict[str, Any]:
	"""Whitelisted lesson fetch for Training Hub task page."""
	code = (task_code or frappe.form_dict.get("task_code") or "").strip()
	simple = _parse_simple_mode(
		simple_mode if simple_mode is not None else frappe.form_dict.get("simple_mode")
	)
	return build_portal_task_lesson(code, simple_mode=simple)
