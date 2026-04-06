# Copyright (c) 2026, Unicom and contributors
# License: MIT. See license.txt

from typing import Any

import frappe
from frappe import _
from frappe.utils import getdate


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
		{"label": _("Status"), "fieldname": "status", "fieldtype": "Data", "width": 100},
		{"label": _("Score"), "fieldname": "score", "fieldtype": "Percent", "width": 80},
		{"label": _("Modified"), "fieldname": "modified", "fieldtype": "Datetime", "width": 160},
		{"label": _("Submission"), "fieldname": "submission", "fieldtype": "Link", "options": "Lab Submission", "width": 120},
	]


def get_data(filters: dict) -> list[list[Any]]:
	conditions = ["1=1"]
	values: dict[str, Any] = {}

	if filters.get("lab_track"):
		conditions.append("t.lab_track = %(lab_track)s")
		values["lab_track"] = filters["lab_track"]

	if filters.get("trainee"):
		conditions.append("s.trainee = %(trainee)s")
		values["trainee"] = filters["trainee"]

	if filters.get("status"):
		conditions.append("s.status = %(status)s")
		values["status"] = filters["status"]

	if filters.get("from_date"):
		conditions.append("DATE(s.modified) >= %(from_date)s")
		values["from_date"] = getdate(filters["from_date"])

	if filters.get("to_date"):
		conditions.append("DATE(s.modified) <= %(to_date)s")
		values["to_date"] = getdate(filters["to_date"])

	where_sql = " AND ".join(conditions)

	rows = frappe.db.sql(
		f"""
		SELECT
			s.trainee,
			t.lab_track,
			t.task_code,
			t.title,
			s.status,
			s.score,
			s.modified,
			s.name
		FROM `tabLab Submission` s
		INNER JOIN `tabLab Task` t ON t.name = s.lab_task
		WHERE {where_sql}
		ORDER BY s.trainee ASC, t.lab_track ASC, t.sequence ASC, t.name ASC
		""",
		values,
		as_list=True,
	)

	return rows
