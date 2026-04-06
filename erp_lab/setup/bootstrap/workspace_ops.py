# Copyright (c) 2026, Unicom and contributors
# License: MIT. See license.txt

"""ERP Lab workspace creation and layout patch. Idempotent."""

import json

import frappe


def _erp_lab_workspace_content_json() -> str:
	"""Workspace main canvas: shortcuts + link cards (card_name must match Card Break labels)."""
	blocks = [
		{
			"id": "erp_lab_hero",
			"type": "header",
			"data": {
				"text": (
					'<span class="h4"><b>ERP Lab</b></span>'
					'<p class="text-muted mb-0">Hands-on Frappe / ERPNext curriculum — open '
					'<b>Training Hub</b> for a guided view, or use the masters below.</p>'
				),
				"col": 12,
			},
		},
		{
			"id": "erp_lab_sh_hdr",
			"type": "header",
			"data": {"text": '<span class="h4"><b>Shortcuts</b></span>', "col": 12},
		},
		{
			"id": "erp_lab_sh_hub",
			"type": "shortcut",
			"data": {"shortcut_name": "Training Hub", "col": 3},
		},
		{
			"id": "erp_lab_sh_task",
			"type": "shortcut",
			"data": {"shortcut_name": "Lab tasks", "col": 3},
		},
		{
			"id": "erp_lab_sh_sub",
			"type": "shortcut",
			"data": {"shortcut_name": "My submissions", "col": 3},
		},
		{"id": "erp_lab_sp1", "type": "spacer", "data": {"col": 12}},
		{
			"id": "erp_lab_cards_hdr",
			"type": "header",
			"data": {"text": '<span class="h4"><b>Curriculum &amp; tools</b></span>', "col": 12},
		},
		{
			"id": "erp_lab_card_lm",
			"type": "card",
			"data": {"card_name": "Lab masters", "col": 4},
		},
		{
			"id": "erp_lab_card_doc",
			"type": "card",
			"data": {"card_name": "Official documentation", "col": 4},
		},
		{
			"id": "erp_lab_card_coach",
			"type": "card",
			"data": {"card_name": "Coach & analytics", "col": 4},
		},
	]
	return json.dumps(blocks)


def _ensure_workspace_shortcuts(ws):
	"""Append default shortcuts if missing (by label)."""
	labels = {s.label for s in ws.shortcuts}
	shortcuts = [
		{"type": "URL", "label": "Training Hub", "url": "/training"},
		{"type": "DocType", "label": "Lab tasks", "link_to": "Lab Task", "doc_view": "List"},
		{"type": "DocType", "label": "My submissions", "link_to": "Lab Submission", "doc_view": "List"},
	]
	for row in shortcuts:
		if row["label"] not in labels:
			ws.append("shortcuts", row)
			labels.add(row["label"])


def _patch_erp_lab_workspace_layout():
	"""Fix empty workspace canvas: Frappe renders link cards only when content includes matching card blocks."""
	name = frappe.db.get_value("Workspace", {"label": "ERP Lab", "module": "Erp Lab"}, "name")
	if not name:
		return
	ws = frappe.get_doc("Workspace", name)
	_ensure_workspace_shortcuts(ws)
	ws.content = _erp_lab_workspace_content_json()
	ws.save(ignore_permissions=True)


def _ensure_workspace():
	if frappe.db.exists("Workspace", {"label": "ERP Lab", "module": "Erp Lab"}):
		return

	ws = frappe.new_doc("Workspace")
	ws.label = "ERP Lab"
	ws.title = "ERP Lab"
	ws.module = "Erp Lab"
	ws.icon = "education"
	ws.public = 1
	ws.is_hidden = 0
	ws.content = _erp_lab_workspace_content_json()

	ws.append("links", {"type": "Card Break", "label": "Lab masters", "hidden": 0})
	for dt, label in (
		("Lab Track", "Lab Track"),
		("Lab Scenario", "Lab Scenario"),
		("Lab Task", "Lab Task"),
		("Lab Submission", "Lab Submission"),
	):
		ws.append(
			"links",
			{
				"type": "Link",
				"label": label,
				"link_type": "DocType",
				"link_to": dt,
				"hidden": 0,
			},
		)

	_ensure_workspace_shortcuts(ws)
	ws.insert(ignore_permissions=True)


def ensure_workspace_created() -> None:
	_ensure_workspace()


def patch_workspace_layout() -> None:
	_patch_erp_lab_workspace_layout()

