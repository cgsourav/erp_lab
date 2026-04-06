# Copyright (c) 2026, Unicom and contributors
# License: MIT. See license.txt

"""Reindex Lab Task search rows when track/scenario metadata changes."""

from __future__ import annotations

import frappe

from erp_lab.search.lab_sqlite_search import LabSQLiteSearch


def _search_ready() -> bool:
	try:
		s = LabSQLiteSearch()
		return bool(s.index_exists())
	except Exception:
		return False


def reindex_lab_task(task_name: str) -> None:
	if not task_name or not _search_ready():
		return
	s = LabSQLiteSearch()
	try:
		s.remove_doc("Lab Task", task_name)
	except Exception:
		pass
	try:
		s.index_doc("Lab Task", task_name)
	except Exception:
		frappe.log_error(frappe.get_traceback(), "erp_lab reindex_lab_task")


def reindex_tasks_for_track(track_name: str) -> None:
	if not track_name:
		return
	for name in frappe.get_all("Lab Task", filters={"lab_track": track_name}, pluck="name"):
		reindex_lab_task(name)


def reindex_tasks_for_scenario(scenario_name: str) -> None:
	if not scenario_name:
		return
	for name in frappe.get_all("Lab Task", filters={"lab_scenario": scenario_name}, pluck="name"):
		reindex_lab_task(name)


def on_lab_track_update(doc, method=None):
	frappe.enqueue(reindex_tasks_for_track, queue="short", track_name=doc.name)


def on_lab_scenario_update(doc, method=None):
	frappe.enqueue(reindex_tasks_for_scenario, queue="short", scenario_name=doc.name)
