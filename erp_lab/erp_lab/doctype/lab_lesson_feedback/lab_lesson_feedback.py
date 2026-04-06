# Copyright (c) 2026, Unicom and contributors
# License: MIT. See license.txt

import frappe
from frappe import _
from frappe.model.document import Document


class LabLessonFeedback(Document):
	def validate(self):
		if not self.user:
			self.user = frappe.session.user
		dup = frappe.db.exists(
			"Lab Lesson Feedback",
			{"lab_task": self.lab_task, "user": self.user, "name": ("!=", self.name)},
		)
		if dup:
			frappe.throw(_("You already have feedback for this lab task. Edit the existing row or use the portal to update."))
