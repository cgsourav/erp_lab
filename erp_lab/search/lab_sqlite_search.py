# Copyright (c) 2026, Unicom and contributors
# License: MIT. See license.txt

from __future__ import annotations

import re
from typing import Any, ClassVar

import frappe
from frappe.search.sqlite_search import SQLiteSearch
from frappe.utils import strip_html


class LabSQLiteSearch(SQLiteSearch):
	INDEX_NAME = "erp_lab_training.db"

	INDEX_SCHEMA: ClassVar[dict] = {
		"text_fields": ["title", "content"],
		"metadata_fields": [
			"doctype",
			"name",
			"modified",
			"task_code",
			"lab_track",
			"published",
		],
		"tokenizer": "unicode61 remove_diacritics 2 tokenchars '-_'",
	}

	INDEXABLE_DOCTYPES: ClassVar[dict] = {
		"Lab Task": {
			"fields": [
				"name",
				"task_code",
				"title",
				"instructions",
				"acceptance_criteria",
				"reference_links",
				"skills_covered",
				"lab_track",
				"lab_scenario",
				"portal_status",
				"modified",
				{"content": "instructions"},
			],
			"filters": {},
		}
	}

	def get_search_filters(self):
		from erp_lab.permissions import user_can_view_draft_portal_tasks

		if user_can_view_draft_portal_tasks():
			return {}
		return {"published": 1}

	def prepare_document(self, doc) -> dict[str, Any] | None:
		if getattr(doc, "doctype", None) != "Lab Task":
			return super().prepare_document(doc)

		full = frappe.get_doc("Lab Task", doc.name)

		active_tracks = frappe.get_all("Lab Track", filters={"is_active": 1}, pluck="name")
		if full.lab_track not in active_tracks:
			return None

		title = f"{full.task_code} {full.title}"
		body_parts: list[str] = [
			full.instructions or "",
			full.acceptance_criteria or "",
			full.reference_links or "",
			full.skills_covered or "",
		]

		track = frappe.db.get_value(
			"Lab Track",
			full.lab_track,
			["title", "description"],
			as_dict=True,
		)
		if track:
			body_parts.append(track.get("title") or "")
			body_parts.append(strip_html(track.get("description") or ""))

		if full.lab_scenario:
			scen = frappe.db.get_value(
				"Lab Scenario",
				full.lab_scenario,
				["title", "narrative", "objectives"],
				as_dict=True,
			)
			if scen:
				body_parts.append(scen.get("title") or "")
				body_parts.append(scen.get("narrative") or "")
				body_parts.append(strip_html(scen.get("objectives") or ""))

		for row in full.get("lab_resources") or []:
			body_parts.append(row.get("title") or "")
			body_parts.append(row.get("url") or "")

		content_raw = "\n".join(p for p in body_parts if p)
		published = 1 if (full.portal_status or "Published") == "Published" else 0

		modified = frappe.utils.get_datetime(full.modified).timestamp()

		return {
			"id": f"Lab Task:{full.name}",
			"doctype": "Lab Task",
			"name": full.name,
			"title": self._process_content(title),
			"content": self._process_content(self._strip_markdown(content_raw)),
			"modified": modified,
			"task_code": full.task_code,
			"lab_track": full.lab_track,
			"published": published,
		}

	def _strip_markdown(self, text: str) -> str:
		if not text:
			return ""
		text = re.sub(r"```[\s\S]*?```", " ", text)
		text = re.sub(r"`[^`]+`", " ", text)
		text = re.sub(r"!\[[^\]]*\]\([^)]+\)", " ", text)
		text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
		text = re.sub(r"^#{1,6}\s+", "", text, flags=re.MULTILINE)
		text = re.sub(r"\*{1,3}([^*]+)\*{1,3}", r"\1", text)
		text = re.sub(r"_{1,3}([^_]+)_{1,3}", r"\1", text)
		text = re.sub(r"<[^>]+>", " ", text)
		text = re.sub(r"\s+", " ", text)
		return text.strip()
