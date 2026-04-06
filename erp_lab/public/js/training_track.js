// Copyright (c) 2026, Unicom and contributors
// License: MIT. See license.txt

(function () {
	const root = document.getElementById("erp-lab-track-root");
	const bootEl = document.getElementById("erp-lab-track-boot");
	if (!root || !bootEl) {
		return;
	}

	let boot;
	try {
		boot = JSON.parse(bootEl.textContent);
	} catch {
		root.textContent = "Could not load track.";
		return;
	}
	if (typeof frappe !== "undefined" && boot && boot.csrf_token) {
		frappe.csrf_token = boot.csrf_token;
	}

	const trackName = (boot.track_name || "").trim();
	const deskBase = (boot.desk_base || "").replace(/\/$/, "");
	const hubPath = boot.hub_path || "/training";

	function esc(s) {
		const d = document.createElement("div");
		d.textContent = s == null ? "" : String(s);
		return d.innerHTML;
	}

	function lessonUrl(taskCode) {
		return `${deskBase}/training/task/${encodeURIComponent(taskCode)}`;
	}

	function loadTrack(cb) {
		if (typeof frappe === "undefined" || !frappe.call) {
			root.innerHTML =
				'<p class="text-danger">The training portal could not load (Frappe web scripts missing). Refresh the page or clear cache.</p>';
			return;
		}
		frappe.call({
			method: "erp_lab.api.portal.get_portal_track_overview",
			args: { track_name: trackName },
			callback(r) {
				if (cb) {
					cb(r.message);
				} else {
					render(r.message);
				}
			},
			error() {
				root.innerHTML =
					'<p class="text-danger">Could not load this track. It may be inactive or you may not have access.</p>';
			},
		});
	}

	function render(data) {
		if (!data) {
			return;
		}
		root.innerHTML = "";

		const nav = document.createElement("nav");
		nav.className = "erp-lab-lesson__nav";
		nav.setAttribute("aria-label", "Breadcrumb");
		nav.innerHTML = `<a href="${esc(hubPath)}">Training Hub</a> · <span>${esc(data.title || data.name)}</span>`;
		root.appendChild(nav);

		const h1 = document.createElement("h1");
		h1.className = "h2";
		h1.textContent = data.title || data.name;
		root.appendChild(h1);

		const meta = document.createElement("p");
		meta.className = "erp-lab-lesson__meta";
		meta.textContent = `~${data.estimated_hours_total || 0} h estimated across tasks in this track`;
		root.appendChild(meta);

		if (data.description_html && data.description_html.trim()) {
			const sec = document.createElement("section");
			sec.className = "erp-lab-lesson__context erp-lab-lesson__context--track";
			const h2 = document.createElement("h2");
			h2.textContent = "About this track";
			sec.appendChild(h2);
			const body = document.createElement("div");
			body.className = "erp-lab-lesson__md";
			body.innerHTML = data.description_html;
			sec.appendChild(body);
			root.appendChild(sec);
		}

		if (data.canonical_links_html && data.canonical_links_html.trim()) {
			const sec = document.createElement("section");
			sec.className = "erp-lab-lesson__section";
			const h2 = document.createElement("h2");
			h2.textContent = "Canonical references";
			sec.appendChild(h2);
			const body = document.createElement("div");
			body.className = "erp-lab-lesson__md";
			body.innerHTML = data.canonical_links_html;
			sec.appendChild(body);
			root.appendChild(sec);
		}

		const tasksHead = document.createElement("h2");
		tasksHead.className = "erp-lab-lesson__task-heading";
		tasksHead.textContent = "Tasks & lessons";
		root.appendChild(tasksHead);

		const intro = document.createElement("p");
		intro.className = "text-muted small";
		intro.textContent =
			"Open each lesson for full module context, scenario story, instructions, and your submission. Complete tasks in order when prerequisites apply.";
		root.appendChild(intro);

		for (const section of data.sections || []) {
			const block = document.createElement("section");
			block.className = "erp-lab-training__section";
			const sh = document.createElement("h3");
			sh.className = "erp-lab-training__section-title";
			sh.textContent = section.scenario_title || "Scenario";
			block.appendChild(sh);

			for (const task of section.tasks || []) {
				const row = document.createElement("div");
				row.className = "erp-lab-training__task";

				const main = document.createElement("div");
				main.className = "erp-lab-training__task-main";
				const code = document.createElement("div");
				code.className = "erp-lab-training__task-code";
				code.textContent = task.task_code || "";
				main.appendChild(code);
				const title = document.createElement("p");
				title.className = "erp-lab-training__task-title";
				title.textContent = task.title || "";
				main.appendChild(title);
				row.appendChild(main);

				const actions = document.createElement("div");
				actions.className = "erp-lab-training__task-actions";
				const a = document.createElement("a");
				a.className = "btn btn-sm btn-primary";
				a.href = lessonUrl(task.task_code);
				a.textContent = "View lesson";
				actions.appendChild(a);
				row.appendChild(actions);

				block.appendChild(row);
			}
			root.appendChild(block);
		}
	}

	function startTrack() {
		if (!trackName) {
			root.textContent = "Missing track.";
			return;
		}
		loadTrack();
	}

	if (typeof frappe !== "undefined" && typeof frappe.ready === "function") {
		frappe.ready(startTrack);
	} else {
		root.innerHTML =
			'<p class="text-danger">This page could not initialize. Use a standard Frappe web template or hard-refresh.</p>';
	}
})();
