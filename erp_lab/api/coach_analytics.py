# Copyright (c) 2026, Unicom and contributors
# License: MIT. See license.txt

from __future__ import annotations

from typing import Any

import frappe
from frappe import _
from frappe.utils import cint

_COACH_ROLES = frozenset({"Lab Author", "System Manager", "Lab Admin"})


def _require_coach() -> None:
	if not _COACH_ROLES.intersection(set(frappe.get_roles())):
		frappe.throw(_("Not permitted."), frappe.PermissionError)


@frappe.whitelist()
def get_coach_dashboard_stats(stale_days: int | None = None) -> dict[str, Any]:
	"""Compact coach metrics: track completion ratio (submissions passed vs active tasks) and stale open rows."""
	_require_coach()
	days = int(stale_days or 7)
	if days < 1:
		days = 7

	active_tracks = frappe.get_all("Lab Track", filters={"is_active": 1}, pluck="name")
	task_count = frappe.db.count("Lab Task", {"lab_track": ("in", active_tracks)}) if active_tracks else 0
	user_count = frappe.db.sql(
		"""select count(distinct trainee) from `tabLab Submission` where trainee is not null and trainee != ''"""
	)
	n_users = int(user_count[0][0]) if user_count else 0

	stuck = frappe.db.sql(
		"""
		SELECT s.name, s.trainee, s.lab_task, s.status, s.modified, t.task_code, t.title, t.lab_track
		FROM `tabLab Submission` s
		INNER JOIN `tabLab Task` t ON t.name = s.lab_task
		WHERE s.status IN ('Submitted', 'Failed', 'Needs Review')
			AND s.modified < DATE_SUB(NOW(), INTERVAL %(days)s DAY)
		ORDER BY s.modified ASC
		LIMIT 50
		""",
		{"days": days},
		as_dict=True,
	)

	if active_tracks:
		by_track = frappe.db.sql(
			"""
			SELECT t.lab_track,
				SUM(CASE WHEN s.status = 'Passed' THEN 1 ELSE 0 END) AS passed_rows,
				COUNT(*) AS submission_rows
			FROM `tabLab Submission` s
			INNER JOIN `tabLab Task` t ON t.name = s.lab_task
			WHERE t.lab_track IN %(tracks)s
			GROUP BY t.lab_track
			""",
			{"tracks": active_tracks},
			as_dict=True,
		)
	else:
		by_track = []

	return {
		"active_track_count": len(active_tracks),
		"active_task_count": task_count,
		"distinct_trainees_with_submissions": n_users,
		"stale_open_submissions": stuck,
		"submission_stats_by_track": by_track,
		"stale_days_used": days,
	}


@frappe.whitelist()
def get_training_activity_summary(days: int | None = None) -> dict[str, Any]:
	"""Aggregated Lab Training Event counts (portal views) for coaches."""
	_require_coach()
	if not frappe.db.exists("DocType", "Lab Training Event"):
		return {"days": 0, "rows": []}
	d = cint(days) or 7
	if d < 1:
		d = 7
	rows = frappe.db.sql(
		"""
		SELECT lab_task, event_type, COUNT(*) AS event_count
		FROM `tabLab Training Event`
		WHERE creation >= DATE_SUB(NOW(), INTERVAL %(d)s DAY)
		GROUP BY lab_task, event_type
		ORDER BY event_count DESC
		LIMIT 200
		""",
		{"d": d},
		as_dict=True,
	)
	return {"days": d, "rows": rows}
