frappe.ui.form.on("Lab Task", {
	refresh(frm) {
		if (frm.is_new()) {
			return;
		}
		const roles = frappe.user_roles || [];
		const coach = ["Lab Author", "System Manager", "Lab Admin", "Administrator"].some((r) =>
			roles.includes(r),
		);
		// Learners use the Training Hub lesson page (instructions, docs, submission)—not this DocType form.
		if (!coach && roles.includes("Lab Trainee")) {
			const code = frm.doc.task_code || frm.doc.name;
			window.location.replace(
				`${window.location.origin}/training/task/${encodeURIComponent(code)}`,
			);
			return;
		}
		frm.add_custom_button(__("New submission for me"), () => {
			frappe.new_doc("Lab Submission", { lab_task: frm.doc.name });
		});
		frm.add_custom_button(__("My progress"), () => {
			frappe.call({
				method: "erp_lab.api.lab_progress.get_my_lab_progress",
				callback(r) {
					if (!r.message) {
						return;
					}
					const s = r.message.summary || {};
					const msg = __(
						"Tasks: {0} · Passed: {1} · In progress: {2} · Not started: {3}",
						[s.total_tasks, s.passed, s.in_progress, s.no_submission],
					);
					frappe.msgprint({ title: __("Lab progress"), message: msg, indicator: "blue" });
				},
			});
		});
	},
});
