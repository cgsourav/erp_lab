// Copyright (c) 2026, Unicom and contributors
// License: MIT. See license.txt

frappe.query_reports["Lab Learners At Risk"] = {
	filters: [
		{
			fieldname: "days_stale",
			label: __("Days without update (min)"),
			fieldtype: "Int",
			default: 7,
		},
		{
			fieldname: "lab_track",
			label: __("Lab Track"),
			fieldtype: "Link",
			options: "Lab Track",
		},
		{
			fieldname: "trainee",
			label: __("Trainee"),
			fieldtype: "Link",
			options: "User",
		},
		{
			fieldname: "status",
			label: __("Submission status"),
			fieldtype: "Select",
			options: "\nSubmitted\nFailed\nNeeds Review",
		},
	],
};
