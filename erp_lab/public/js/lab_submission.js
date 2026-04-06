// Copyright (c) 2026, Unicom and contributors
// License: MIT. See license.txt

function erpLabIsCoachUser() {
	return (
		frappe.user.has_role("Lab Author") ||
		frappe.user.has_role("System Manager") ||
		frappe.user.has_role("Lab Admin") ||
		frappe.user.has_role("Administrator")
	);
}

frappe.ui.form.on("Lab Submission", {
	refresh(frm) {
		if (frm.is_new() || !frm.doc.lab_task) {
			return;
		}
		// Trainees complete work on the Training Hub lesson page, not this DocType form.
		if (!erpLabIsCoachUser() && frappe.user.has_role("Lab Trainee")) {
			window.location.replace(
				`${window.location.origin}/training/task/${encodeURIComponent(frm.doc.lab_task)}`,
			);
			return;
		}
		if (erpLabIsCoachUser()) {
			frm.add_custom_button(
				__("Open lab task"),
				() => {
					frappe.set_route("Form", "Lab Task", frm.doc.lab_task);
				},
				__("View"),
			);
		}
		frm.add_custom_button(__("Run verifier"), () => {
			frappe.call({
				method: "erp_lab.api.lab_checker.run_lab_verifier",
				args: { submission: frm.doc.name },
				freeze: true,
				freeze_message: __("Running verifier…"),
				callback(r) {
					const payload = r.message;
					const showNextHint = (baseMessage, passed) => {
						frappe.call({
							method: "erp_lab.api.lab_progress.get_my_lab_progress",
							callback(p) {
								const rows = p.message?.rows || [];
								const idx = rows.findIndex((row) => row.task === frm.doc.lab_task);
								let next = null;
								if (idx >= 0) {
									next = rows.slice(idx + 1).find((row) => row.submission_state !== "passed");
								}
								if (!next) {
									next = rows.find((row) => row.submission_state !== "passed");
								}
								let message = baseMessage || "";
								if (passed && next) {
									message +=
										"<p><strong>" +
										__("Next suggested task") +
										":</strong> " +
										frappe.utils.escape_html(next.title) +
										" (" +
										frappe.utils.escape_html(next.task_code) +
										")</p>";
								}
								frappe.msgprint({
									title: __("Verifier"),
									indicator: passed ? "green" : "red",
									message,
								});
								frm.reload_doc();
							},
						});
					};

					if (payload && payload.passed) {
						showNextHint(payload.message || "", true);
					} else if (payload) {
						frappe.msgprint({
							title: __("Verifier"),
							indicator: "red",
							message: payload.message || "",
						});
						frm.reload_doc();
					} else {
						frm.reload_doc();
					}
				},
			});
		});

		if (erpLabIsCoachUser()) {
			const trainer = __("Trainer");
			const callTrainer = (status) => {
				frappe.prompt(
					[
						{
							fieldname: "trainer_feedback",
							fieldtype: "Data",
							label: __("Trainer feedback (optional)"),
						},
					],
					(values) => {
						frappe.call({
							method: "erp_lab.api.lab_trainer.trainer_set_submission_status",
							args: {
								name: frm.doc.name,
								status,
								trainer_feedback: values.trainer_feedback,
							},
							freeze: true,
							callback() {
								frappe.show_alert({ message: __("Submission updated"), indicator: "green" });
								frm.reload_doc();
							},
						});
					},
					__("Trainer review"),
					__("Apply"),
				);
			};

			frm.add_custom_button(__("Mark passed"), () => callTrainer("Passed"), trainer);
			frm.add_custom_button(__("Needs review"), () => callTrainer("Needs Review"), trainer);
			frm.add_custom_button(__("Mark failed"), () => callTrainer("Failed"), trainer);
		}
	},
});
