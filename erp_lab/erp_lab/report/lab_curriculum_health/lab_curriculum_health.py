# Copyright (c) 2026, Unicom and contributors
# License: MIT. See license.txt

from __future__ import annotations

from typing import Any

import frappe
from frappe import _


def execute(filters: dict | None = None):
	return get_columns(), get_data(filters or {})


def get_columns() -> list[dict[str, Any]]:
	return [
		{"label": _("Issue type"), "fieldname": "issue_type", "fieldtype": "Data", "width": 200},
		{"label": _("Lab Task"), "fieldname": "lab_task", "fieldtype": "Link", "options": "Lab Task", "width": 160},
		{"label": _("Task code"), "fieldname": "task_code", "fieldtype": "Data", "width": 140},
		{"label": _("Detail"), "fieldname": "detail", "fieldtype": "Data", "width": 360},
	]


def get_data(filters: dict) -> list[list[Any]]:
	rows: list[list[Any]] = []

	inactive_tracks = frappe.get_all("Lab Track", filters={"is_active": 0}, pluck="name")
	if inactive_tracks:
		for t in frappe.get_all(
			"Lab Task",
			filters={"lab_track": ("in", inactive_tracks)},
			fields=["name", "task_code", "lab_track"],
		):
			rows.append(
				[
					"Task on inactive track",
					t.name,
					t.task_code,
					f"Track {t.lab_track} is inactive",
				]
			)

	all_tasks = set(frappe.get_all("Lab Task", pluck="name"))
	for t in frappe.get_all("Lab Task", fields=["name", "task_code", "lab_track", "lab_scenario"]):
		if t.lab_track and not frappe.db.exists("Lab Track", t.lab_track):
			rows.append(["Missing Lab Track link", t.name, t.task_code, t.lab_track])
		if t.lab_scenario and not frappe.db.exists("Lab Scenario", t.lab_scenario):
			rows.append(["Missing Lab Scenario link", t.name, t.task_code, t.lab_scenario])

	for row in frappe.get_all(
		"Lab Prerequisite Line",
		filters={"parenttype": "Lab Task"},
		fields=["parent", "prerequisite"],
	):
		pr = row.prerequisite
		if not pr:
			continue
		if pr not in all_tasks:
			tc = frappe.db.get_value("Lab Task", row.parent, "task_code")
			rows.append(["Broken prerequisite", row.parent, tc or "", f"Missing prerequisite task {pr}"])
			continue
		st = frappe.db.get_value("Lab Task", pr, "portal_status") or "Published"
		if st == "Draft":
			tc = frappe.db.get_value("Lab Task", row.parent, "task_code")
			rows.append(["Prerequisite is Draft", row.parent, tc or "", f"Prerequisite {pr} is not Published"])

	# Cycles in prerequisite graph (directed: parent depends on prerequisite)
	adj: dict[str, list[str]] = {}
	for row in frappe.get_all(
		"Lab Prerequisite Line",
		filters={"parenttype": "Lab Task"},
		fields=["parent", "prerequisite"],
	):
		if not row.prerequisite:
			continue
		adj.setdefault(row.parent, []).append(row.prerequisite)

	WHITE, GREY, BLACK = 0, 1, 2
	colour: dict[str, int] = {}
	cycle_node: str | None = None

	def dfs_cycle(u: str) -> bool:
		nonlocal cycle_node
		colour[u] = GREY
		for v in adj.get(u, []):
			if v not in colour:
				if dfs_cycle(v):
					return True
			elif colour.get(v) == GREY:
				cycle_node = u
				return True
		colour[u] = BLACK
		return False

	for n in adj:
		if n not in colour:
			if dfs_cycle(n):
				break

	if cycle_node:
		tc = frappe.db.get_value("Lab Task", cycle_node, "task_code")
		rows.append(
			["Prerequisite cycle", cycle_node, tc or "", "Cycle detected in prerequisite graph"],
		)

	for row in frappe.get_all(
		"Lab Resource Line",
		filters={"parenttype": "Lab Task"},
		fields=["parent", "url", "title"],
	):
		u = (row.url or "").strip()
		if not u:
			continue
		if not u.startswith(("http://", "https://")):
			tc = frappe.db.get_value("Lab Task", row.parent, "task_code")
			rows.append(
				[
					"Resource URL not http(s)",
					row.parent,
					tc or "",
					(row.title or "")[:80],
				]
			)

	return rows
