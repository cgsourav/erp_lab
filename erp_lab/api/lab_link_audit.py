# Copyright (c) 2026, Unicom and contributors
# License: MIT. See license.txt

"""HTTP checks for external URLs referenced in curriculum (coach-only)."""

from __future__ import annotations

import json
from typing import Any
from urllib.parse import urlparse

import frappe
import requests
from frappe import _
from frappe.utils import now_datetime

_COACH = frozenset({"Lab Author", "System Manager", "Lab Admin"})


def _require_coach() -> None:
	if not _COACH.intersection(set(frappe.get_roles())):
		frappe.throw(_("Not permitted."), frappe.PermissionError)


def _collect_urls() -> list[dict[str, Any]]:
	out: list[dict[str, Any]] = []
	for row in frappe.get_all(
		"Lab Resource Line",
		filters={"parenttype": "Lab Task"},
		fields=["parent", "title", "url"],
	):
		u = (row.url or "").strip()
		if u.startswith(("http://", "https://")):
			out.append({"source": "Lab Resource Line", "parent": row.parent, "title": row.title, "url": u})

	for tr in frappe.get_all("Lab Track", fields=["name", "canonical_links"]):
		name, canon = tr.name, tr.canonical_links
		for ln in (canon or "").splitlines():
			ln = ln.strip()
			if ln.startswith(("http://", "https://")):
				out.append({"source": "Lab Track canonical_links", "parent": name, "title": "", "url": ln})
	return out


@frappe.whitelist()
def run_curriculum_link_audit(timeout_sec: float | None = None) -> dict[str, Any]:
	"""HEAD/GET external URLs with a short timeout; store summary on Lab Settings."""
	_require_coach()
	timeout = float(timeout_sec or 5.0)
	if timeout > 30:
		timeout = 30.0

	rows = _collect_urls()
	results: list[dict[str, Any]] = []
	for row in rows:
		url = row["url"]
		parsed = urlparse(url)
		if parsed.scheme not in ("http", "https"):
			results.append({**row, "ok": False, "status": None, "error": "bad-scheme"})
			continue
		try:
			r = requests.head(url, timeout=timeout, allow_redirects=True)
			if r.status_code >= 400 or r.status_code == 0:
				r = requests.get(url, timeout=timeout, stream=True)
			results.append(
				{
					**row,
					"ok": 200 <= (r.status_code or 0) < 400,
					"status": r.status_code,
					"error": None,
				}
			)
		except Exception as ex:
			results.append({**row, "ok": False, "status": None, "error": str(ex)[:200]})

	payload = {
		"checked_at": str(now_datetime()),
		"count": len(results),
		"failed": sum(1 for x in results if not x.get("ok")),
		"results": results,
	}
	if frappe.db.exists("Lab Settings", "Lab Settings"):
		frappe.db.set_value("Lab Settings", "Lab Settings", "link_check_cache", json.dumps(payload, default=str))
		frappe.db.commit()

	return payload
