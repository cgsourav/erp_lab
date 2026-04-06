// Copyright (c) 2026, Unicom and contributors
// License: MIT. See license.txt

frappe.query_reports["Lab Progress By Trainee"] = {
	filters: [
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
			options: "\nDraft\nSubmitted\nPassed\nFailed\nNeeds Review",
		},
		{
			fieldname: "from_date",
			label: __("From date"),
			fieldtype: "Date",
		},
		{
			fieldname: "to_date",
			label: __("To date"),
			fieldtype: "Date",
		},
	],
};
