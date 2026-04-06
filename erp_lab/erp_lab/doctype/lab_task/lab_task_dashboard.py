# Copyright (c) 2026, Unicom and contributors
# License: MIT. See license.txt

from frappe import _


def get_data(data=None):
	return {
		"fieldname": "lab_task",
		"transactions": [
			{"label": _("Submissions"), "items": ["Lab Submission"]},
		],
	}
