// Copyright (c) 2026, Unicom and contributors — MIT

frappe.ui.form.on("Lab Lesson Feedback", {
	refresh(frm) {
		if (frm.is_new() && frappe.session.user !== "Administrator") {
			frm.set_value("user", frappe.session.user);
		}
	},
});
