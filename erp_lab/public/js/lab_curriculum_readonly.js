// Copyright (c) 2026, Unicom and contributors
// License: MIT. See license.txt

function erpLabDisableCurriculumForTrainee(frm) {
	if (frm.is_new()) {
		return;
	}
	const roles = frappe.user_roles || [];
	const privileged = ["System Manager", "Lab Author", "Administrator"].some((r) => roles.includes(r));
	if (!privileged && roles.includes("Lab Trainee")) {
		frm.disable_form();
	}
}

frappe.ui.form.on("Lab Track", {
	refresh(frm) {
		erpLabDisableCurriculumForTrainee(frm);
	},
});

frappe.ui.form.on("Lab Scenario", {
	refresh(frm) {
		erpLabDisableCurriculumForTrainee(frm);
	},
});
