// Copyright (c) 2026, Unicom and contributors
// License: MIT. See license.txt

frappe.listview_settings["Lab Task"] = {
	_lab_by_task: {},

	onload(listview) {
		const settings = frappe.listview_settings["Lab Task"];

		const loadProgress = () => {
			frappe.call({
				method: "erp_lab.api.lab_progress.get_my_lab_progress",
				callback(r) {
					settings._lab_by_task = {};
					for (const row of r.message?.rows || []) {
						settings._lab_by_task[row.task] = row.submission_state;
					}
					listview.refresh();
				},
			});
		};

		loadProgress();

		const params = new URLSearchParams(window.location.search || "");
		const trackFilter = params.get("lab_track");
		if (trackFilter) {
			listview.filter_area.add([[listview.doctype, "lab_track", "=", trackFilter]]);
			listview.refresh();
		}

		listview.page.add_inner_button(__("Continue lab"), () => {
			frappe.call({
				method: "erp_lab.api.lab_progress.get_my_lab_progress",
				callback(r) {
					const rows = r.message?.rows || [];
					const next = rows.find((row) => row.submission_state !== "passed");
					if (!next) {
						frappe.show_alert({
							message: __("All active-track tasks are passed."),
							indicator: "green",
						});
						return;
					}
					window.location.href = `${window.location.origin}/training/task/${encodeURIComponent(next.task_code)}`;
				},
			});
		});
	},

	get_indicator(doc) {
		if (doc.portal_status === "Draft") {
			return [__("Draft (portal)"), "red"];
		}
		const st = frappe.listview_settings["Lab Task"]._lab_by_task[doc.name];
		if (st === "passed") {
			return [__("You: passed"), "green", null];
		}
		if (st === "in_progress") {
			return [__("You: in progress"), "orange", null];
		}
		if (st === "no_submission") {
			return [__("You: not started"), "grey", null];
		}
		return [__("You: …"), "grey", null];
	},
};
