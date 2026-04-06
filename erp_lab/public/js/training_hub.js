// Copyright (c) 2026, Unicom and contributors
// License: MIT. See license.txt

(function () {
	const root = document.getElementById("erp-lab-training-root");
	const bootEl = document.getElementById("erp-lab-training-boot");
	if (!root || !bootEl) {
		return;
	}

	let boot;
	try {
		boot = JSON.parse(bootEl.textContent);
	} catch {
		root.textContent = "Could not load training data.";
		return;
	}
	if (typeof frappe !== "undefined" && boot && boot.csrf_token) {
		frappe.csrf_token = boot.csrf_token;
	}

	let curriculumTracks = (boot.curriculum && boot.curriculum.tracks) || [];
	const progress = boot.progress || { summary: {}, rows: [] };
	const deskBase = (boot.desk_base || "").replace(/\/$/, "");
	const showCoach = !!boot.show_coach_link;
	const coachPath = boot.coach_report_route || "/app/query-report/Lab%20Progress%20By%20Trainee";
	const atRiskPath = boot.coach_at_risk_route || "/app/query-report/Lab%20Learners%20At%20Risk";
	const onboarding = boot.onboarding || {};
	const guestMode = !!boot.guest_mode;

	function recordTrainingEvent(eventType, opts) {
		if (typeof frappe === "undefined" || !frappe.call) {
			return;
		}
		const o = opts || {};
		frappe.call({
			method: "erp_lab.api.portal_analytics.record_training_event",
			args: {
				event_type: eventType,
				path: o.path || window.location.pathname,
				task_code: o.task_code || null,
				lab_task: o.lab_task || null,
				duration_sec: o.duration_sec != null ? o.duration_sec : null,
			},
		});
	}

	const byTask = {};
	for (const row of progress.rows || []) {
		byTask[row.task] = row;
	}

	function esc(s) {
		const d = document.createElement("div");
		d.textContent = s == null ? "" : String(s);
		return d.innerHTML;
	}

	function lessonUrl(taskCode) {
		return `${deskBase}/training/task/${encodeURIComponent(taskCode)}`;
	}

	function trackOverviewUrl(trackName) {
		return `${deskBase}/training/track/${encodeURIComponent(trackName)}`;
	}

	function statusBadge(state) {
		const span = document.createElement("span");
		span.className = "erp-lab-training__badge";
		if (state === "passed") {
			span.classList.add("erp-lab-training__badge--passed");
			span.textContent = "Passed";
		} else if (state === "in_progress") {
			span.classList.add("erp-lab-training__badge--progress");
			span.textContent = "In progress";
		} else {
			span.classList.add("erp-lab-training__badge--open");
			span.textContent = "Not started";
		}
		return span;
	}

	function nextOpenTask() {
		for (const row of progress.rows || []) {
			if (row.submission_state !== "passed") {
				return row;
			}
		}
		return null;
	}

	function touchHub() {
		if (typeof frappe === "undefined" || !frappe.call) {
			return;
		}
		frappe.call({ method: "erp_lab.api.onboarding.touch_training_hub" });
	}

	root.innerHTML = "";

	const intro = document.createElement("div");
	intro.className = "erp-lab-training__intro";
	intro.innerHTML = guestMode
		? `<h1 class="h2">ERP Lab — Training Hub</h1>
		<p class="lead">You are viewing published curriculum as a guest. Open each <strong>lesson</strong> to read instructions and resources. <a href="/login?redirect-to=${encodeURIComponent("/training")}">Sign in</a> to track progress, submit work, and run verifiers.</p>`
		: `<h1 class="h2">ERP Lab — Training Hub</h1>
		<p class="lead">Browse your path here. Open each <strong>lesson</strong> for full instructions, resources, and your submission (save, submit, run verifier). Use Desk when a task asks you to work in ERPNext or Frappe builders (DocTypes, scripts, data).</p>`;
	root.appendChild(intro);

	if (!guestMode) {
		const ob = document.createElement("div");
		ob.className = "erp-lab-training__onboarding card p-3 mb-3";
		const mCode = onboarding.milestone_task_code;
		const mTitle = onboarding.milestone_task_title || "";
		const passedM = !!onboarding.passed_milestone;
		const milestoneLine =
			mCode &&
			`<li>${passedM ? "✓" : "○"} Pass your first lab: <strong>${esc(mCode)}</strong>${mTitle ? ` — ${esc(mTitle)}` : ""} (open its lesson, submit, then run the verifier)</li>`;
		ob.innerHTML = `<h2 class="h6 mb-2">Getting started</h2>
		<ul class="mb-0 ps-3">
			<li>${onboarding.visited_training_hub ? "✓" : "○"} Open this Training Hub</li>
			${milestoneLine || "<li>○ No published labs on active tracks yet — ask an administrator to publish curriculum.</li>"}
		</ul>
		<p class="text-muted small mb-0 mt-2">The first lab follows your site&rsquo;s curriculum order. Visiting the hub is recorded automatically; passing the first lab updates when the verifier marks your submission as Passed.</p>`;
		root.appendChild(ob);
	}

	const s = progress.summary || {};
	const total = s.total_tasks || 0;
	const passed = s.passed || 0;

	const cta = document.createElement("div");
	cta.className = "erp-lab-training__cta";
	if (guestMode) {
		const hint = document.createElement("p");
		hint.className = "text-muted erp-lab-training__summary";
		hint.innerHTML =
			"Guest view: progress and submissions are hidden. <a href=\"/login?redirect-to=" +
			encodeURIComponent("/training") +
			'">Sign in</a> to continue your labs.';
		cta.appendChild(hint);
	} else {
	const summary = document.createElement("p");
	summary.className = "erp-lab-training__summary";
	summary.innerHTML = `<strong>Your progress:</strong> ${esc(passed)} / ${esc(total)} tasks passed`;
	cta.appendChild(summary);

	const next = nextOpenTask();
	if (next) {
		const a = document.createElement("a");
		a.className = "btn btn-primary";
		a.href = lessonUrl(next.task_code);
		a.textContent = "Open next lesson";
		cta.appendChild(a);
		const hint = document.createElement("span");
		hint.className = "text-muted ms-2";
		hint.textContent = `Next: ${next.task_code} — ${next.title}`;
		cta.appendChild(hint);
	} else if (total > 0) {
		const span = document.createElement("span");
		span.className = "text-success";
		span.textContent = "All active-track tasks are passed.";
		cta.appendChild(span);
	}
	}
	root.appendChild(cta);

	const how = document.createElement("p");
	how.className = "erp-lab-training__how";
	how.innerHTML =
		"<strong>How scoring works:</strong> Each task has an automated Python verifier (and trainers may set status manually). " +
		"Open the <strong>lesson</strong> for each task: everything you need to read and do is there, including your submission and <strong>Run verifier</strong>. Use Desk only when the instructions tell you to work in ERPNext (lists, forms, builders).";
	root.appendChild(how);

	const searchWrap = document.createElement("div");
	searchWrap.className = "erp-lab-training__search mb-3";
	searchWrap.innerHTML =
		'<label class="form-label" for="erp-lab-training-search"><strong>Search curriculum</strong></label>' +
		'<input type="search" id="erp-lab-training-search" class="form-control" placeholder="Instructions, task code, resources…" />' +
		'<p class="text-muted small mb-0 mt-1">Leave empty to browse by track. Type keywords to search lesson text (your site may need search indexing — ask an administrator if search never returns results).</p>';
	root.appendChild(searchWrap);

	if (showCoach && !guestMode) {
		const coach = document.createElement("div");
		coach.className = "erp-lab-training__coach";
		const a1 = document.createElement("a");
		a1.className = "me-3";
		a1.href = deskBase + coachPath;
		a1.textContent = "Cohort progress report";
		coach.appendChild(a1);
		const a2 = document.createElement("a");
		a2.href = deskBase + atRiskPath;
		a2.textContent = "Learners at risk (stale submissions)";
		coach.appendChild(a2);
		root.appendChild(coach);
	}

	const tracksHost = document.createElement("div");
	tracksHost.id = "erp-lab-training-tracks";
	root.appendChild(tracksHost);

	let searchTimer = null;
	let lastQuery = "";

	function setTracksHostLoading(host, on) {
		host.innerHTML = "";
		if (!on) {
			return;
		}
		const p = document.createElement("p");
		p.className = "erp-lab-training__loading";
		p.setAttribute("role", "status");
		p.setAttribute("aria-live", "polite");
		p.textContent = "Loading…";
		host.appendChild(p);
	}

	function renderFetchError(host, message, retryFn) {
		host.innerHTML = "";
		const box = document.createElement("div");
		box.className = "erp-lab-training__error";
		const p = document.createElement("p");
		p.className = "mb-0";
		p.textContent =
			message ||
			"Could not load the catalog. Check your connection and try again, or ask an administrator if the problem continues.";
		box.appendChild(p);
		const btn = document.createElement("button");
		btn.type = "button";
		btn.className = "btn btn-sm btn-outline-primary";
		btn.textContent = "Try again";
		btn.addEventListener("click", () => retryFn());
		box.appendChild(btn);
		host.appendChild(box);
	}

	function fetchCurriculum(q) {
		lastQuery = (q || "").trim();
		function runFetch() {
			if (typeof frappe === "undefined" || !frappe.call) {
				renderTracks(curriculumTracks, tracksHost);
				return;
			}
			setTracksHostLoading(tracksHost, true);
			if (lastQuery) {
				frappe.call({
					method: "erp_lab.api.portal_search.search_training",
					args: { q: lastQuery, limit: 40 },
					callback(r) {
						const msg = r.message || {};
						if (msg.index_missing) {
							renderSearchMessage(
								tracksHost,
								msg.message ||
									"Search is not available yet. Ask your site administrator to enable curriculum search.",
							);
							return;
						}
						renderSearchResults(msg.results || [], tracksHost);
					},
					error() {
						renderFetchError(tracksHost, null, () => fetchCurriculum(searchInput.value));
					},
				});
				return;
			}
			frappe.call({
				method: "erp_lab.api.portal.get_portal_curriculum",
				args: { q: "" },
				callback(r) {
					curriculumTracks = r.message?.tracks || [];
					renderTracks(curriculumTracks, tracksHost);
				},
				error() {
					renderFetchError(tracksHost, null, () => fetchCurriculum(searchInput.value));
				},
			});
		}
		if (typeof frappe !== "undefined" && typeof frappe.ready === "function") {
			frappe.ready(runFetch);
		} else {
			renderTracks(curriculumTracks, tracksHost);
		}
	}

	function renderSearchMessage(host, text) {
		host.innerHTML = "";
		const p = document.createElement("p");
		p.className = "erp-lab-training__empty";
		p.textContent = text;
		host.appendChild(p);
	}

	function renderSearchResults(results, host) {
		host.innerHTML = "";
		if (!results.length) {
			const empty = document.createElement("p");
			empty.className = "erp-lab-training__empty";
			empty.textContent =
				"No lessons matched. Try other keywords or clear the search to browse by track.";
			host.appendChild(empty);
			return;
		}
		const sec = document.createElement("section");
		sec.className = "erp-lab-training__section";
		const h = document.createElement("h3");
		h.className = "erp-lab-training__section-title";
		h.textContent = "Search results";
		sec.appendChild(h);
		for (const row of results) {
			const div = document.createElement("div");
			div.className = "erp-lab-training__task";
			const main = document.createElement("div");
			main.className = "erp-lab-training__task-main";
			const code = document.createElement("div");
			code.className = "erp-lab-training__task-code";
			code.textContent = row.task_code || "";
			main.appendChild(code);
			const title = document.createElement("p");
			title.className = "erp-lab-training__task-title";
			title.textContent = row.title || "";
			main.appendChild(title);
			const meta = document.createElement("div");
			meta.className = "erp-lab-training__prereq";
			meta.textContent = row.track_title || row.lab_track || "";
			main.appendChild(meta);
			if (row.snippet) {
				const sn = document.createElement("p");
				sn.className = "text-muted small";
				sn.textContent = row.snippet.replace(/<[^>]+>/g, "");
				main.appendChild(sn);
			}
			div.appendChild(main);
			const actions = document.createElement("div");
			actions.className = "erp-lab-training__task-actions";
			const a = document.createElement("a");
			a.className = "btn btn-sm btn-primary";
			a.href = lessonUrl(row.task_code);
			a.textContent = "View lesson";
			actions.appendChild(a);
			div.appendChild(actions);
			sec.appendChild(div);
		}
		host.appendChild(sec);
	}

	function renderTracks(tracks, host) {
		host.innerHTML = "";
		if (!tracks.length) {
			const empty = document.createElement("p");
			empty.className = "erp-lab-training__empty";
			empty.textContent = lastQuery
				? "No tracks or tasks match your search. Clear the search box to see the full curriculum."
				: "No active lab tracks yet. Ask an administrator to run migrate or add curriculum.";
			host.appendChild(empty);
			return;
		}

		for (const track of tracks) {
			const wrap = document.createElement("section");
			wrap.className = "erp-lab-training__track";

			const head = document.createElement("button");
			head.type = "button";
			head.className = "erp-lab-training__track-head";
			head.setAttribute("aria-expanded", "false");

			const left = document.createElement("div");
			const h2 = document.createElement("h2");
			h2.className = "erp-lab-training__track-title";
			h2.textContent = track.title || track.name;
			left.appendChild(h2);
			const trackTasks = (track.sections || []).reduce((n, sec) => n + (sec.tasks || []).length, 0);
			let trackPassed = 0;
			for (const sec of track.sections || []) {
				for (const t of sec.tasks || []) {
					const st = (byTask[t.name] || {}).submission_state;
					if (st === "passed") {
						trackPassed += 1;
					}
				}
			}
			const pct = trackTasks ? Math.round((100 * trackPassed) / trackTasks) : 0;
			const meta = document.createElement("div");
			meta.className = "erp-lab-training__track-meta";
			meta.textContent = `${trackPassed}/${trackTasks} passed (${pct}%) · ~${track.estimated_hours_total || 0} h est.`;
			left.appendChild(meta);
			const overviewWrap = document.createElement("div");
			overviewWrap.className = "erp-lab-training__track-overview-wrap";
			const overviewA = document.createElement("a");
			overviewA.className = "erp-lab-training__track-overview";
			overviewA.href = trackOverviewUrl(track.name);
			overviewA.textContent = "Track overview";
			overviewA.title = "Module introduction, references, and all lessons in this track";
			overviewA.addEventListener("click", (e) => e.stopPropagation());
			overviewWrap.appendChild(overviewA);
			left.appendChild(overviewWrap);
			head.appendChild(left);

			const body = document.createElement("div");
			body.className = "erp-lab-training__track-body";
			body.style.display = "none";

			head.addEventListener("click", () => {
				const open = body.style.display !== "none";
				body.style.display = open ? "none" : "block";
				head.setAttribute("aria-expanded", open ? "false" : "true");
			});

			if (track.description_text) {
				const p = document.createElement("p");
				p.className = "erp-lab-training__track-desc";
				p.textContent = track.description_text;
				body.appendChild(p);
			}

			for (const section of track.sections || []) {
				const secEl = document.createElement("div");
				secEl.className = "erp-lab-training__section";
				const sh = document.createElement("h3");
				sh.className = "erp-lab-training__section-title";
				sh.textContent = section.scenario_title || "Scenario";
				secEl.appendChild(sh);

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

					const prereqs = task.prerequisite_codes || [];
					if (prereqs.length) {
						const pr = document.createElement("div");
						pr.className = "erp-lab-training__prereq";
						pr.textContent = `Prerequisites (pass first): ${prereqs.join(", ")}`;
						main.appendChild(pr);
					}

					const resources = task.resources || [];
					if (resources.length) {
						const det = document.createElement("details");
						det.className = "erp-lab-training__resources";
						const summ = document.createElement("summary");
						summ.textContent = "Structured resources";
						det.appendChild(summ);
						const ul = document.createElement("ul");
						for (const r of resources) {
							const li = document.createElement("li");
							const a = document.createElement("a");
							a.href = r.url;
							a.target = "_blank";
							a.rel = "noopener noreferrer";
							a.textContent = r.title || r.url;
							li.appendChild(a);
							if (r.resource_kind) {
								li.appendChild(document.createTextNode(` (${r.resource_kind})`));
							}
							ul.appendChild(li);
						}
						det.appendChild(ul);
						main.appendChild(det);
					}

					row.appendChild(main);

					const actions = document.createElement("div");
					actions.className = "erp-lab-training__task-actions";
					const st = (byTask[task.name] || {}).submission_state || "no_submission";
					actions.appendChild(statusBadge(st));
				const openLesson = document.createElement("a");
				openLesson.className = "btn btn-sm btn-primary";
				openLesson.href = lessonUrl(task.task_code);
				openLesson.textContent = "View lesson";
				actions.appendChild(openLesson);
				if (showCoach && !guestMode) {
					const openDesk = document.createElement("a");
					openDesk.className = "btn btn-sm btn-outline-secondary";
					openDesk.href = `${deskBase}/app/lab-task/${encodeURIComponent(task.name)}`;
					openDesk.textContent = "Curriculum (Desk)";
					openDesk.title = "Authors/coaches: open the Lab Task document";
					actions.appendChild(openDesk);
				}

					row.appendChild(actions);
					secEl.appendChild(row);
				}
				body.appendChild(secEl);
			}

			wrap.appendChild(head);
			wrap.appendChild(body);
			host.appendChild(wrap);
		}
	}

	const searchInput = searchWrap.querySelector("#erp-lab-training-search");
	searchInput.addEventListener("input", () => {
		clearTimeout(searchTimer);
		const v = searchInput.value.trim();
		searchTimer = setTimeout(() => fetchCurriculum(v), 350);
	});

	renderTracks(curriculumTracks, tracksHost);

	if (typeof frappe !== "undefined" && typeof frappe.ready === "function") {
		frappe.ready(() => {
			if (!guestMode) {
				touchHub();
			}
			recordTrainingEvent("hub_view", { path: "/training" });
		});
	}
})();
