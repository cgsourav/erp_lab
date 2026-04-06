# Copyright (c) 2026, Unicom and contributors
# License: MIT. See license.txt

"""Lab Settings singleton, sandbox Item/Group, and warehouse fixture. Idempotent."""

import frappe

from erp_lab.constants import (
	LAB_FIXTURE_WAREHOUSE_NAME,
	LAB_SANDBOX_ITEM_CODE,
	LAB_SANDBOX_ITEM_GROUP,
)


def _ensure_lab_settings():
	if not frappe.db.exists("DocType", "Lab Settings"):
		return
	if frappe.db.exists("Lab Settings", "Lab Settings"):
		return
	doc = frappe.get_doc(
		{
			"doctype": "Lab Settings",
			"name": "Lab Settings",
			"notify_email_on_failed": 1,
			"notify_email_on_passed": 0,
			"notify_email_on_needs_review": 0,
			"notify_email_on_prerequisite_unlocked": 0,
		}
	)
	doc.insert(ignore_permissions=True)


def _ensure_sandbox_stock_masters():
	if frappe.db.exists("Item", LAB_SANDBOX_ITEM_CODE):
		return
	if not frappe.db.exists("Item Group", "All Item Groups"):
		return
	if not frappe.db.exists("UOM", "Nos"):
		return

	if not frappe.db.exists("Item Group", LAB_SANDBOX_ITEM_GROUP):
		try:
			frappe.get_doc(
				{
					"doctype": "Item Group",
					"item_group_name": LAB_SANDBOX_ITEM_GROUP,
					"parent_item_group": "All Item Groups",
					"is_group": 0,
				}
			).insert(ignore_permissions=True)
		except Exception:
			frappe.log_error(frappe.get_traceback(), "erp_lab: Item Group seed")
			return

	try:
		frappe.get_doc(
			{
				"doctype": "Item",
				"item_code": LAB_SANDBOX_ITEM_CODE,
				"item_name": "ERP Lab Stock Demo",
				"item_group": LAB_SANDBOX_ITEM_GROUP,
				"stock_uom": "Nos",
				"is_stock_item": 1,
			}
		).insert(ignore_permissions=True)
	except Exception:
		frappe.log_error(frappe.get_traceback(), "erp_lab: sandbox Item seed")


def _ensure_lab_fixtures():
	"""Seed a dedicated warehouse under the default company when ERPNext is ready."""
	if not frappe.db.exists("DocType", "Warehouse"):
		return
	company = frappe.defaults.get_global_default("default_company") or frappe.db.get_value(
		"Company",
		{},
		"name",
		order_by="creation asc",
	)
	if not company:
		return
	if frappe.db.exists(
		"Warehouse",
		{"warehouse_name": LAB_FIXTURE_WAREHOUSE_NAME, "company": company},
	):
		return
	try:
		w = frappe.new_doc("Warehouse")
		w.warehouse_name = LAB_FIXTURE_WAREHOUSE_NAME
		w.company = company
		w.insert(ignore_permissions=True)
	except Exception:
		frappe.log_error(frappe.get_traceback(), "erp_lab: lab Warehouse fixture")


def run_settings_fixtures_phase() -> None:
	_ensure_lab_settings()
	_ensure_sandbox_stock_masters()
	_ensure_lab_fixtures()
