# Copyright (c) 2026, Unicom and contributors
# License: MIT. See license.txt

import frappe
from frappe.model.document import Document


class LabSubmission(Document):
	def before_insert(self):
		if not self.trainee:
			self.trainee = frappe.session.user
