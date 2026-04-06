# Copyright (c) 2026, Unicom and contributors
# License: MIT. See license.txt

import frappe
from frappe import _
from frappe.model.document import Document


class LabTask(Document):
	def validate(self):
		if self.verifier_dotted_path and not self.verifier_dotted_path.startswith("erp_lab."):
			frappe.throw(_("Verifier dotted path must start with erp_lab. for security."))
