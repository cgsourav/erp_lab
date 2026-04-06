# Copyright (c) 2026, Unicom and contributors
# License: MIT. See license.txt

from __future__ import annotations

import frappe
from frappe import _
from frappe.search.sqlite_search import SQLiteSearchIndexMissingError
from frappe.utils import cint

from erp_lab.guest_portal import guest_curriculum_read_enabled, guest_portal_session
from erp_lab.search.lab_sqlite_search import LabSQLiteSearch


@frappe.whitelist(allow_guest=True)
def search_training(q: str | None = None, limit: int | None = None) -> dict:
	"""Full-text search over lab task instructions and related curriculum text (SQLite FTS)."""
	if frappe.session.user == "Guest" and not guest_curriculum_read_enabled():
		frappe.throw(_("Login required"))

	qn = (q or "").strip()
	lim = cint(limit) or 25
	if lim > 100:
		lim = 100

	if not qn:
		return {"results": [], "message": None, "index_missing": False}

	search = LabSQLiteSearch()
	try:
		raw = search.search(qn, title_only=False)
	except SQLiteSearchIndexMissingError:
		return {
			"results": [],
			"message": _("Search index is not built yet. Ask an administrator to run a search index rebuild."),
			"index_missing": True,
		}

	guest_read = guest_portal_session()
	active_tracks = (
		frappe.get_all("Lab Track", filters={"is_active": 1}, pluck="name", ignore_permissions=guest_read)
		if guest_read
		else None
	)

	out = []
	for row in (raw.get("results") or [])[:lim]:
		name = row.get("name")
		if not name:
			continue
		try:
			task_doc = frappe.get_doc("Lab Task", name, ignore_permissions=guest_read)
		except frappe.DoesNotExistError:
			continue
		if guest_read:
			if (task_doc.portal_status or "Published") != "Published":
				continue
			if active_tracks is not None and task_doc.lab_track not in active_tracks:
				continue
		elif not frappe.has_permission("Lab Task", "read", task_doc):
			continue
		track_title = frappe.db.get_value("Lab Track", task_doc.lab_track, "title") or task_doc.lab_track
		snippet = (row.get("content") or row.get("title") or "")[:240]
		out.append(
			{
				"task_code": task_doc.task_code,
				"title": task_doc.title,
				"lab_track": task_doc.lab_track,
				"track_title": track_title,
				"snippet": snippet,
			}
		)

	return {"results": out, "message": None, "index_missing": False, "summary": raw.get("summary")}
