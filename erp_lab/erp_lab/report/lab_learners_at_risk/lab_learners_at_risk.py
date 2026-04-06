# Copyright (c) 2026, Unicom and contributors
# License: MIT. See license.txt

from typing import Any

import frappe
from frappe import _
from frappe.utils import cint


def execute(filters: dict | None = None):
	filters = filters or {}
	columns = get_columns()
	data = get_data(filters)
	return columns, data


def get_columns() -> list[dict[str, Any]]:
	return [
		{"label": _("Trainee"), "fieldname": "trainee", "fieldtype": "Link", "options": "User", "width": 160},
		{"label": _("Lab Track"), "fieldname": "lab_track", "fieldtype": "Link", "options": "Lab Track", "width": 140},
		{"label": _("Task code"), "fieldname": "task_code", "fieldtype": "Data", "width": 140},
		{"label": _("Task title"), "fieldname": "task_title", "fieldtype": "Data", "width": 200},
		{"label": _("Status"), "fieldname": "status", "fieldtype": "Data", "width": 110},
		{"label": _("Days since update"), "fieldname": "days_stale", "fieldtype": "Int", "width": 120},
		{"label": _("Modified"), "fieldname": "modified", "fieldtype": "Datetime", "width": 160},
		{"label": _("Submission"), "fieldname": "submission", "fieldtype": "Link", "options": "Lab Submission", "width": 140},
	]


def get_data(filters: dict) -> list[list[Any]]:
	days = cint(filters.get("days_stale") or 7)
	if days < 1:
		days = 7

	conditions = [
		"s.status IN ('Submitted', 'Failed', 'Needs Review')",
		"s.modified < DATE_SUB(NOW(), INTERVAL %(days)s DAY)",
	]
	values: dict[str, Any] = {"days": days}

	if filters.get("lab_track"):
		conditions.append("t.lab_track = %(lab_track)s")
		values["lab_track"] = filters["lab_track"]

	if filters.get("trainee"):
		conditions.append("s.trainee = %(trainee)s")
		values["trainee"] = filters["trainee"]

	if filters.get("status"):
		conditions.append("s.status = %(status)s")
		values["status"] = filters["status"]

	where_sql = " AND ".join(conditions)

	rows = frappe.db.sql(
		f"""
		SELECT
			s.trainee,
			t.lab_track,
			t.task_code,
			t.title AS task_title,
			s.status,
			DATEDIFF(NOW(), s.modified) AS days_stale,
			s.modified,
			s.name
		FROM `tabLab Submission` s
		INNER JOIN `tabLab Task` t ON t.name = s.lab_task
		WHERE {where_sql}
		ORDER BY days_stale DESC, s.trainee ASC, t.lab_track ASC
		""",
		values,
		as_list=True,
	)

	return rows
