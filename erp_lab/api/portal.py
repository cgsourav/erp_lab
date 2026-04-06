# Copyright (c) 2026, Unicom and contributors
# License: MIT. See license.txt

"""Training Hub (website): read-only curriculum for logged-in desk users."""

from __future__ import annotations

from collections import defaultdict
from typing import Any

import frappe
from frappe import _
from frappe.utils import strip_html

from erp_lab.guest_portal import guest_curriculum_read_enabled, guest_portal_session
from erp_lab.permissions import user_can_view_draft_portal_tasks


def _filter_tracks_by_query(tracks: list[dict[str, Any]], q_raw: str) -> list[dict[str, Any]]:
	qn = q_raw.lower().strip()
	if not qn:
		return tracks
	out: list[dict[str, Any]] = []
	for tr in tracks:
		track_hit = (
			qn in (tr.get("title") or "").lower()
			or qn in (tr.get("name") or "").lower()
			or qn in (tr.get("description_text") or "").lower()
		)
		if track_hit:
			out.append(tr)
			continue
		new_sections: list[dict[str, Any]] = []
		for sec in tr.get("sections", []):
			filt_tasks = [
				t
				for t in sec.get("tasks", [])
				if qn in (t.get("task_code") or "").lower() or qn in (t.get("title") or "").lower()
			]
			if filt_tasks:
				new_sections.append({**sec, "tasks": filt_tasks})
		if new_sections:
			out.append({**tr, "sections": new_sections})
	return out


def build_portal_curriculum(q: str | None = None) -> dict[str, Any]:
	"""Nested tracks → scenario sections → tasks with prerequisites and resources (permission-respecting)."""
	if frappe.session.user == "Guest" and not guest_curriculum_read_enabled():
		frappe.throw(_("Login required"))

	guest_read = guest_portal_session()

	active_tracks = frappe.get_all(
		"Lab Track",
		filters={"is_active": 1},
		fields=["name", "title", "description", "sort_order"],
		order_by="sort_order asc, name asc",
		ignore_permissions=guest_read,
	)
	if not active_tracks:
		return {"tracks": []}

	track_names = [t["name"] for t in active_tracks]

	task_filters: dict = {"lab_track": ("in", track_names)}
	if not user_can_view_draft_portal_tasks():
		task_filters["portal_status"] = "Published"

	tasks = frappe.get_all(
		"Lab Task",
		filters=task_filters,
		fields=[
			"name",
			"task_code",
			"title",
			"lab_track",
			"lab_scenario",
			"sequence",
			"difficulty",
			"erpnext_module",
			"frappe_app",
			"estimated_hours",
			"portal_status",
		],
		order_by="lab_track asc, sequence asc, name asc",
		ignore_permissions=guest_read,
	)
	task_names = [t["name"] for t in tasks]
	if not task_names:
		return {
			"tracks": [
				{
					**{k: tr[k] for k in ("name", "title", "sort_order")},
					"description_text": _desc_plain(tr.get("description")),
					"estimated_hours_total": 0.0,
					"sections": [],
				}
				for tr in active_tracks
			]
		}

	prereq_rows = frappe.get_all(
		"Lab Prerequisite Line",
		filters={"parenttype": "Lab Task", "parent": ("in", task_names)},
		fields=["parent", "prerequisite"],
		order_by="idx asc",
		ignore_permissions=guest_read,
	)
	prereq_by_task: dict[str, list[str]] = defaultdict(list)
	for row in prereq_rows:
		if row.prerequisite:
			prereq_by_task[row.parent].append(row.prerequisite)

	res_rows = frappe.get_all(
		"Lab Resource Line",
		filters={"parenttype": "Lab Task", "parent": ("in", task_names)},
		fields=["parent", "title", "url", "resource_kind"],
		order_by="idx asc",
		ignore_permissions=guest_read,
	)
	res_by_task: dict[str, list[dict[str, Any]]] = defaultdict(list)
	for row in res_rows:
		if not row.url:
			continue
		res_by_task[row.parent].append(
			{
				"title": row.title,
				"url": row.url,
				"resource_kind": row.resource_kind,
			}
		)

	scenarios = frappe.get_all(
		"Lab Scenario",
		filters={"lab_track": ("in", track_names)},
		fields=["name", "title", "lab_track", "sort_order"],
		order_by="lab_track asc, sort_order asc, name asc",
		ignore_permissions=guest_read,
	)
	scenario_meta = {s["name"]: s for s in scenarios}

	tasks_by_track: dict[str, list[dict[str, Any]]] = defaultdict(list)
	hours_by_track: dict[str, float] = defaultdict(float)

	for t in tasks:
		eh = t.get("estimated_hours") or 0
		try:
			hours_by_track[t["lab_track"]] += float(eh)
		except (TypeError, ValueError):
			pass
		tasks_by_track[t["lab_track"]].append(
			{
				"name": t["name"],
				"task_code": t["task_code"],
				"title": t["title"],
				"lab_scenario": t.get("lab_scenario"),
				"sequence": t.get("sequence"),
				"difficulty": t.get("difficulty"),
				"erpnext_module": t.get("erpnext_module"),
				"frappe_app": t.get("frappe_app"),
				"prerequisite_codes": list(prereq_by_task.get(t["name"], [])),
				"resources": res_by_task.get(t["name"], []),
			}
		)

	out_tracks = []
	for tr in active_tracks:
		tn = tr["name"]
		track_tasks = tasks_by_track.get(tn, [])
		by_sc: dict[str | None, list[dict[str, Any]]] = defaultdict(list)
		for task in track_tasks:
			by_sc[task.get("lab_scenario")].append(task)

		track_scenarios = [s for s in scenarios if s["lab_track"] == tn]
		sections: list[dict[str, Any]] = []
		seen_keys: set[str | None] = set()

		for s in track_scenarios:
			sk = s["name"]
			if sk in by_sc and by_sc[sk]:
				sections.append({"scenario_key": sk, "scenario_title": s["title"], "tasks": by_sc[sk]})
				seen_keys.add(sk)

		if by_sc.get(None):
			sections.append({"scenario_key": None, "scenario_title": _("General"), "tasks": by_sc[None]})
			seen_keys.add(None)

		for sk, tlist in by_sc.items():
			if sk in seen_keys or not tlist:
				continue
			st = scenario_meta.get(sk, {}).get("title") if sk else _("General")
			if not st:
				st = sk
			sections.append({"scenario_key": sk, "scenario_title": st, "tasks": tlist})
			seen_keys.add(sk)

		out_tracks.append(
			{
				"name": tr["name"],
				"title": tr["title"],
				"sort_order": tr.get("sort_order") or 0,
				"description_text": _desc_plain(tr.get("description")),
				"estimated_hours_total": round(hours_by_track.get(tn, 0.0), 2),
				"sections": sections,
			}
		)

	if (q or "").strip():
		out_tracks = _filter_tracks_by_query(out_tracks, q.strip())

	return {"tracks": out_tracks}


def _desc_plain(html: str | None) -> str:
	if not html:
		return ""
	text = strip_html(html or "").strip()
	return text[:500] + ("…" if len(text) > 500 else "")


@frappe.whitelist(allow_guest=True)
def get_portal_curriculum(q: str | None = None) -> dict[str, Any]:
	"""Whitelist for client refresh; optional search string filters tracks/tasks."""
	return build_portal_curriculum(q=q)


def build_portal_track_overview(track_name: str) -> dict[str, Any]:
	"""Single active track for /training/track/<name>: rich HTML + curriculum sections."""
	if frappe.session.user == "Guest" and not guest_curriculum_read_enabled():
		frappe.throw(_("Login required"))

	name = (track_name or "").strip()
	if not name:
		frappe.throw(_("Track is required."))
	if not frappe.db.exists("Lab Track", name):
		frappe.throw(_("Track not found."), frappe.DoesNotExistError)

	if frappe.session.user == "Guest" and guest_curriculum_read_enabled():
		doc = frappe.get_doc("Lab Track", name, ignore_permissions=True)
	else:
		doc = frappe.get_doc("Lab Track", name)
		if not frappe.has_permission("Lab Track", "read", doc):
			frappe.throw(_("Not permitted to read this track."), frappe.PermissionError)
	if not doc.is_active:
		frappe.throw(_("This track is not active."), frappe.ValidationError)

	from erp_lab.api.portal_lesson import _canonical_links_html, _text_editor_html

	cur = build_portal_curriculum()
	track = next((t for t in cur["tracks"] if t["name"] == doc.name), None)
	if not track:
		frappe.throw(_("Track not found."), frappe.DoesNotExistError)

	return {
		"name": track["name"],
		"track_code": doc.track_code or doc.name,
		"title": track["title"],
		"description_html": _text_editor_html(doc.description),
		"canonical_links_html": _canonical_links_html(doc.canonical_links),
		"sections": track["sections"],
		"estimated_hours_total": track["estimated_hours_total"],
	}


@frappe.whitelist(allow_guest=True)
def get_portal_track_overview(track_name: str | None = None, track_code: str | None = None) -> dict[str, Any]:
	"""Whitelist for track overview page."""
	code = (
		(track_name or "").strip()
		or (track_code or "").strip()
		or (frappe.form_dict.get("track_name") or "").strip()
		or (frappe.form_dict.get("track_code") or "").strip()
	)
	return build_portal_track_overview(code)
