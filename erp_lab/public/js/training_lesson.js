// Copyright (c) 2026, Unicom and contributors
// License: MIT. See license.txt

(function () {
	const root = document.getElementById("erp-lab-lesson-root");
	const bootEl = document.getElementById("erp-lab-lesson-boot");
	if (!root || !bootEl) {
		return;
	}

	let boot;
	try {
		boot = JSON.parse(bootEl.textContent);
	} catch {
		root.textContent = "Could not load lesson.";
		return;
	}
	if (typeof frappe !== "undefined" && boot && boot.csrf_token) {
		frappe.csrf_token = boot.csrf_token;
	}

	const taskCode = (boot.task_code || "").trim();
	const deskBase = (boot.desk_base || "").replace(/\/$/, "");
	const hubPath = boot.hub_path || "/training";
	const showDeskPowerLinks = !!boot.show_desk_power_links;
	const SIMPLE_KEY = "erp_lab_training_simple_mode";

	let lessonViewAt = null;
	let leaveSent = false;
	let lessonAnalyticsStarted = false;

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

	function flushLessonLeave() {
		if (leaveSent || !lessonViewAt || !lesson || !lesson.task_code) {
			return;
		}
		leaveSent = true;
		const dur = Math.max(0, Math.round((Date.now() - lessonViewAt) / 1000));
		recordTrainingEvent("lesson_leave", { task_code: lesson.task_code, duration_sec: dur });
	}

	document.addEventListener("visibilitychange", () => {
		if (document.visibilityState === "hidden") {
			flushLessonLeave();
		}
	});
	window.addEventListener("pagehide", flushLessonLeave);

	function getSimpleMode() {
		const v = localStorage.getItem(SIMPLE_KEY);
		if (v === null) {
			return true;
		}
		return v !== "0";
	}

	function setSimpleMode(on) {
		localStorage.setItem(SIMPLE_KEY, on ? "1" : "0");
	}

	function lessonPath(tc) {
		return `${deskBase}/training/task/${encodeURIComponent(tc)}`;
	}

	function trackPath(tc) {
		return `${deskBase}/training/track/${encodeURIComponent(tc)}`;
	}

	function deskTaskPath(taskName) {
		return `${deskBase}/app/lab-task/${encodeURIComponent(taskName)}`;
	}

	let lesson = null;
	let simpleMode = getSimpleMode();

	function esc(s) {
		const d = document.createElement("div");
		d.textContent = s == null ? "" : String(s);
		return d.innerHTML;
	}

	function loadLesson(cb) {
		if (typeof frappe === "undefined" || !frappe.call) {
			root.innerHTML =
				'<p class="text-danger">The training portal could not load (Frappe web scripts missing). Refresh the page or clear cache.</p>';
			return;
		}
		frappe.call({
			method: "erp_lab.api.portal_lesson.get_portal_task_lesson",
			args: { task_code: taskCode, simple_mode: simpleMode ? 1 : 0 },
			callback(r) {
				lesson = r.message;
				if (cb) {
					cb();
				} else {
					render();
				}
			},
			error(r) {
				const msg =
					r && r.message
						? String(r.message)
						: "Could not load this lesson. Check the task code, sign in, or ask an administrator to assign the Lab Trainee role (with Desk access) if lessons will not load.";
				root.innerHTML = `<p class="text-danger">${esc(msg)}</p>`;
			},
		});
	}

	function mergeSubmission(msg) {
		if (!lesson || !msg) {
			return;
		}
		const { created: _c, ...rest } = msg;
		lesson.submission = rest;
	}

	function renderSubmissionPanel(container) {
		if (lesson.guest_mode) {
			const msg = document.createElement("div");
			msg.className = "alert alert-light border";
			msg.innerHTML =
				"<strong>Submissions are disabled in guest view.</strong> Sign in to create a Lab Submission, save work, and run the verifier.";
			container.appendChild(msg);
			return;
		}
		const sub = lesson.submission;
		const passed = sub && sub.status === "Passed";

		const work = document.createElement("div");
		work.className = "erp-lab-lesson__work";
		work.innerHTML = `<h2>Your submission</h2>
			<p class="text-muted small mb-2">Record proof of your work here and run the checker on this page. When the instructions say to change something in ERPNext or Frappe, use the <strong>Work in Desk</strong> shortcuts above (lists, trees, builders)—not the old Lab Task screen.</p>`;

		if (!sub) {
			const start = document.createElement("button");
			start.type = "button";
			start.className = "btn btn-primary";
			start.textContent = "Start submission";
			start.addEventListener("click", () => {
				frappe.call({
					method: "erp_lab.api.portal_submission.ensure_my_lab_submission",
					args: { lab_task: lesson.task_name },
					callback(r) {
						mergeSubmission(r.message);
						render();
					},
				});
			});
			work.appendChild(start);
			container.appendChild(work);
			return;
		}

		const statusRow = document.createElement("p");
		statusRow.className = "mb-2";
		statusRow.innerHTML = `<strong>Status:</strong> ${esc(sub.status)}${sub.score != null ? ` · <strong>Score:</strong> ${esc(sub.score)}` : ""}`;
		work.appendChild(statusRow);

		function fieldRow(label, name, value, multiline) {
			const wrap = document.createElement("div");
			wrap.className = "mb-2";
			const lab = document.createElement("label");
			lab.className = "form-label";
			lab.setAttribute("for", `erp-lab-${name}`);
			lab.textContent = label;
			wrap.appendChild(lab);
			let input;
			if (multiline) {
				input = document.createElement("textarea");
				input.rows = multiline === "large" ? 8 : 4;
			} else {
				input = document.createElement("input");
				input.type = "text";
				input.className = "form-control";
			}
			if (multiline) {
				input.className = "form-control";
			}
			input.id = `erp-lab-${name}`;
			input.disabled = passed;
			input.value = value || "";
			input.dataset.field = name;
			wrap.appendChild(input);
			return wrap;
		}

		if (!passed) {
			work.appendChild(fieldRow("Solution summary", "solution_summary", sub.solution_summary, false));
			work.appendChild(
				fieldRow("Solution notes", "solution_notes", sub.solution_notes, "medium"),
			);
			work.appendChild(
				fieldRow("Python / JS / Jinja snippets (optional)", "implementation_stack", sub.implementation_stack, "large"),
			);
			work.appendChild(
				fieldRow("Artifact (branch, PR URL, …)", "artifact_reference", sub.artifact_reference, false),
			);

			const stWrap = document.createElement("div");
			stWrap.className = "mb-2";
			stWrap.innerHTML = '<label class="form-label" for="erp-lab-status">Submission status</label>';
			const sel = document.createElement("select");
			sel.id = "erp-lab-status";
			sel.className = "form-control";
			[["Draft", "Draft"], ["Submitted", "Submitted"]].forEach(([val, lab]) => {
				const o = document.createElement("option");
				o.value = val;
				o.textContent = lab;
				sel.appendChild(o);
			});
			sel.value = sub.status === "Submitted" ? "Submitted" : "Draft";
			if (["Failed", "Needs Review"].includes(sub.status)) {
				sel.value = "Submitted";
			}
			stWrap.appendChild(sel);
			work.appendChild(stWrap);
		} else {
			const ok = document.createElement("p");
			ok.className = "text-success fw-bold";
			ok.textContent = "You passed this lab.";
			work.appendChild(ok);
			if (sub.solution_summary) {
				const p = document.createElement("p");
				p.innerHTML = "<strong>Summary:</strong> " + esc(sub.solution_summary);
				work.appendChild(p);
			}
			if (sub.solution_notes) {
				const pre = document.createElement("pre");
				pre.className = "erp-lab-lesson__checker";
				pre.textContent = sub.solution_notes;
				work.appendChild(pre);
			}
		}

		const actions = document.createElement("div");
		actions.className = "erp-lab-lesson__actions";

		function readFields() {
			const summary = work.querySelector("#erp-lab-solution_summary");
			const notes = work.querySelector("#erp-lab-solution_notes");
			const stack = work.querySelector("#erp-lab-implementation_stack");
			const art = work.querySelector("#erp-lab-artifact_reference");
			const st = work.querySelector("#erp-lab-status");
			return {
				solution_summary: summary ? summary.value : undefined,
				solution_notes: notes ? notes.value : undefined,
				implementation_stack: stack ? stack.value : undefined,
				artifact_reference: art ? art.value : undefined,
				status: st ? st.value : undefined,
			};
		}

		if (!passed) {
			const save = document.createElement("button");
			save.type = "button";
			save.className = "btn btn-secondary";
			save.textContent = "Save";
			save.addEventListener("click", () => {
				const f = readFields();
				frappe.call({
					method: "erp_lab.api.portal_submission.save_my_lab_submission",
					args: {
						name: sub.name,
						solution_summary: f.solution_summary,
						solution_notes: f.solution_notes,
						implementation_stack: f.implementation_stack,
						artifact_reference: f.artifact_reference,
						status: f.status,
					},
					callback(r) {
						mergeSubmission(r.message);
						frappe.show_alert({ message: "Saved.", indicator: "green" });
						render();
					},
				});
			});
			actions.appendChild(save);

			const submit = document.createElement("button");
			submit.type = "button";
			submit.className = "btn btn-primary";
			submit.textContent = "Mark submitted";
			submit.addEventListener("click", () => {
				const f = readFields();
				frappe.call({
					method: "erp_lab.api.portal_submission.save_my_lab_submission",
					args: {
						name: sub.name,
						solution_summary: f.solution_summary,
						solution_notes: f.solution_notes,
						implementation_stack: f.implementation_stack,
						artifact_reference: f.artifact_reference,
						status: "Submitted",
					},
					callback(r) {
						mergeSubmission(r.message);
						frappe.show_alert({ message: "Marked as Submitted.", indicator: "blue" });
						render();
					},
				});
			});
			actions.appendChild(submit);

			const run = document.createElement("button");
			run.type = "button";
			run.className = "btn btn-dark";
			run.textContent = "Run verifier";
			run.addEventListener("click", () => {
				frappe.call({
					method: "erp_lab.api.lab_checker.run_lab_verifier",
					args: { submission: sub.name },
					callback(r) {
						const m = r.message || {};
						frappe.show_alert({
							message: m.passed ? "Verifier passed." : (m.message || "Verifier finished."),
							indicator: m.passed ? "green" : "orange",
						});
						loadLesson(render);
					},
				});
			});
			actions.appendChild(run);
		}

		work.appendChild(actions);

		if (sub.checker_output) {
			const ch = document.createElement("div");
			ch.className = "erp-lab-lesson__checker";
			ch.textContent = sub.checker_output;
			work.appendChild(ch);
		}

		if (showDeskPowerLinks) {
			const hint = document.createElement("p");
			hint.className = "erp-lab-lesson__hint";
			hint.innerHTML =
				'Coaches: open the <a href="' +
				esc(deskBase + "/app/lab-submission/" + encodeURIComponent(sub.name)) +
				'">Lab Submission in Desk</a> for the full form and trainer actions.';
			work.appendChild(hint);
		}

		container.appendChild(work);
	}

	function render() {
		if (!lesson) {
			return;
		}
		if (!lessonAnalyticsStarted) {
			lessonAnalyticsStarted = true;
			lessonViewAt = Date.now();
			leaveSent = false;
			recordTrainingEvent("lesson_view", {
				task_code: lesson.task_code,
				path: window.location.pathname,
			});
		}
		root.innerHTML = "";

		const nav = document.createElement("nav");
		nav.className = "erp-lab-lesson__nav";
		nav.setAttribute("aria-label", "Breadcrumb");
		const trackLabel = esc(lesson.track_title || lesson.lab_track);
		const trackCrumb =
			lesson.track_code != null && String(lesson.track_code).trim()
				? `<a href="${esc(trackPath(lesson.track_code))}">${trackLabel}</a>`
				: `<span>${trackLabel}</span>`;
		nav.innerHTML = `<a href="${esc(hubPath)}">Training Hub</a> · ${trackCrumb} · <span>${esc(lesson.task_code)}</span>`;
		root.appendChild(nav);

		if (!lesson.guest_mode) {
			const toolbar = document.createElement("div");
			toolbar.className = "erp-lab-lesson__toolbar";
			const toggleId = "erp-lab-simple-toggle";
			toolbar.innerHTML = `<input type="checkbox" id="${toggleId}" ${simpleMode ? "checked" : ""} />
			<label for="${toggleId}">Simple mode (hide author-only fields)</label>`;
			root.appendChild(toolbar);
			toolbar.querySelector("#" + toggleId).addEventListener("change", (ev) => {
				setSimpleMode(ev.target.checked);
				simpleMode = ev.target.checked;
				loadLesson(render);
			});
		}

		const h1 = document.createElement("h1");
		h1.textContent = lesson.title || lesson.task_code;
		root.appendChild(h1);

		const meta = document.createElement("p");
		meta.className = "erp-lab-lesson__meta";
		const parts = [lesson.task_code];
		if (lesson.difficulty) {
			parts.push(lesson.difficulty);
		}
		if (lesson.estimated_hours) {
			parts.push(`~${lesson.estimated_hours} h`);
		}
		if (!simpleMode && lesson.erpnext_module) {
			parts.push(lesson.erpnext_module);
		}
		meta.textContent = parts.join(" · ");
		root.appendChild(meta);

		if (!lesson.guest_mode) {
			const deskStrip = document.createElement("div");
			deskStrip.className = "erp-lab-lesson__desk";
			deskStrip.setAttribute("role", "group");
			deskStrip.setAttribute(
				"aria-label",
				showDeskPowerLinks ? "Desk shortcuts for ERPNext work and curriculum" : "Desk shortcuts for ERPNext work",
			);
			if (showDeskPowerLinks) {
				const deskTask = document.createElement("a");
				deskTask.href = deskTaskPath(lesson.task_name);
				deskTask.className = "btn btn-sm btn-outline-secondary";
				deskTask.textContent = "Lab Task (Desk)";
				deskTask.title = "Curriculum record — for authors and coaches";
				deskStrip.appendChild(deskTask);
			}
			(lesson.desk_links || []).forEach((l) => {
				const a = document.createElement("a");
				a.href = deskBase + (l.path || "/app");
				a.className = "btn btn-sm btn-outline-secondary";
				a.textContent = l.label || l.path;
				deskStrip.appendChild(a);
			});
			const deskHeading = document.createElement("p");
			deskHeading.className = "erp-lab-lesson__desk-intro small text-muted mb-1";
			deskHeading.textContent = showDeskPowerLinks
				? "Work in Desk (ERPNext / Frappe) when the lesson tells you to:"
				: "When the lesson tells you to work in ERPNext or Frappe, open these in Desk:";
			root.appendChild(deskHeading);
			root.appendChild(deskStrip);
		}

		let showedModuleContext = false;

		const trackDesc = (lesson.track_description_html || "").trim();
		const trackCanon = (lesson.track_canonical_links_html || "").trim();
		if (trackDesc || trackCanon) {
			showedModuleContext = true;
			const trackSec = document.createElement("section");
			trackSec.className = "erp-lab-lesson__context erp-lab-lesson__context--track";
			const h2Track = document.createElement("h2");
			h2Track.textContent = "About this track";
			trackSec.appendChild(h2Track);
			if (trackDesc) {
				const body = document.createElement("div");
				body.className = "erp-lab-lesson__md";
				body.innerHTML = lesson.track_description_html;
				trackSec.appendChild(body);
			}
			if (trackCanon) {
				const h3 = document.createElement("h3");
				h3.className = "erp-lab-lesson__context-sub";
				h3.textContent = "Canonical references";
				trackSec.appendChild(h3);
				const canonBody = document.createElement("div");
				canonBody.className = "erp-lab-lesson__md";
				canonBody.innerHTML = lesson.track_canonical_links_html;
				trackSec.appendChild(canonBody);
			}
			root.appendChild(trackSec);
		}

		const scenNarr = (lesson.scenario_narrative_html || "").trim();
		const scenObj = (lesson.scenario_objectives_html || "").trim();
		const scenIndustrial =
			(lesson.scenario_constraints_html || "").trim() ||
			(lesson.scenario_stakeholders_html || "").trim() ||
			(lesson.scenario_fixture_html || "").trim();
		if (lesson.scenario_title || scenNarr || scenObj || scenIndustrial) {
			showedModuleContext = true;
			const scenSec = document.createElement("section");
			scenSec.className = "erp-lab-lesson__context erp-lab-lesson__context--scenario";
			const h2Scen = document.createElement("h2");
			h2Scen.textContent = lesson.scenario_title
				? `Scenario: ${lesson.scenario_title}`
				: "Scenario";
			scenSec.appendChild(h2Scen);
			if (scenNarr) {
				const nb = document.createElement("div");
				nb.className = "erp-lab-lesson__md";
				nb.innerHTML = lesson.scenario_narrative_html;
				scenSec.appendChild(nb);
			}
			if (scenObj) {
				const h3o = document.createElement("h3");
				h3o.className = "erp-lab-lesson__context-sub";
				h3o.textContent = "Learning objectives";
				scenSec.appendChild(h3o);
				const ob = document.createElement("div");
				ob.className = "erp-lab-lesson__md";
				ob.innerHTML = lesson.scenario_objectives_html;
				scenSec.appendChild(ob);
			}
			if (scenIndustrial) {
				const det = document.createElement("details");
				det.className = "erp-lab-lesson__industrial";
				const summ = document.createElement("summary");
				summ.textContent = "Industrial context, stakeholders & fixtures";
				det.appendChild(summ);
				function industrialBlock(label, html) {
					if (!(html || "").trim()) {
						return;
					}
					const sub = document.createElement("div");
					sub.className = "erp-lab-lesson__industrial-block";
					const lab = document.createElement("h4");
					lab.className = "erp-lab-lesson__context-sub";
					lab.textContent = label;
					sub.appendChild(lab);
					const div = document.createElement("div");
					div.className = "erp-lab-lesson__md";
					div.innerHTML = html;
					sub.appendChild(div);
					det.appendChild(sub);
				}
				industrialBlock("Constraints & assumptions", lesson.scenario_constraints_html);
				industrialBlock("Stakeholders & handoffs", lesson.scenario_stakeholders_html);
				industrialBlock("Fixture & data setup", lesson.scenario_fixture_html);
				scenSec.appendChild(det);
			}
			root.appendChild(scenSec);
		}

		if (lesson.prerequisites && lesson.prerequisites.length) {
			const pr = document.createElement("div");
			pr.className = "erp-lab-lesson__prereq";
			pr.innerHTML = "<strong>Prerequisites</strong> — pass these first:";
			const ul = document.createElement("ul");
			lesson.prerequisites.forEach((p) => {
				const li = document.createElement("li");
				const a = document.createElement("a");
				a.href = lessonPath(p.task_code);
				a.textContent = `${p.task_code} — ${p.title}`;
				li.appendChild(a);
				ul.appendChild(li);
			});
			pr.appendChild(ul);
			root.appendChild(pr);
		}

		if (showedModuleContext) {
			const taskHead = document.createElement("h2");
			taskHead.className = "erp-lab-lesson__task-heading";
			taskHead.textContent = "Your task";
			root.appendChild(taskHead);
		}

		function mdSection(title, htmlKey) {
			const sec = document.createElement("section");
			sec.className = "erp-lab-lesson__section";
			const h2 = document.createElement("h2");
			h2.textContent = title;
			sec.appendChild(h2);
			const body = document.createElement("div");
			body.className = "erp-lab-lesson__md";
			body.innerHTML = lesson[htmlKey] || "";
			sec.appendChild(body);
			root.appendChild(sec);
		}

		mdSection("Instructions", "instructions_html");
		mdSection("Acceptance criteria", "acceptance_criteria_html");
		if (lesson.reference_links_html && lesson.reference_links_html.trim()) {
			mdSection("Reference links", "reference_links_html");
		}

		function youtubeEmbedUrl(url) {
			if (!url || typeof url !== "string") {
				return null;
			}
			try {
				const u = new URL(url);
				const h = u.hostname.replace(/^www\./, "");
				if (h === "youtu.be") {
					const id = u.pathname.replace(/^\//, "").split("/")[0];
					return id ? `https://www.youtube-nocookie.com/embed/${id}` : null;
				}
				if (h.endsWith("youtube.com")) {
					if (u.pathname.startsWith("/watch")) {
						return u.searchParams.get("v")
							? `https://www.youtube-nocookie.com/embed/${u.searchParams.get("v")}`
							: null;
					}
					const m = u.pathname.match(/^\/embed\/([^/?]+)/);
					return m ? `https://www.youtube-nocookie.com/embed/${m[1]}` : null;
				}
			} catch {
				return null;
			}
			return null;
		}

		if (lesson.resources && lesson.resources.length) {
			const wrap = document.createElement("div");
			wrap.className = "erp-lab-lesson__resources";
			const det = document.createElement("details");
			const summ = document.createElement("summary");
			summ.textContent = "Structured resources";
			det.appendChild(summ);
			const ul = document.createElement("ul");
			lesson.resources.forEach((r) => {
				const li = document.createElement("li");
				const embed = youtubeEmbedUrl(r.url);
				if (embed) {
					const frame = document.createElement("div");
					frame.className = "erp-lab-lesson__resource-embed mb-2";
					const ifr = document.createElement("iframe");
					ifr.width = "400";
					ifr.height = "225";
					ifr.src = embed;
					ifr.title = r.title || "Video";
					ifr.loading = "lazy";
					ifr.setAttribute("allowfullscreen", "true");
					ifr.setAttribute(
						"allow",
						"accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture",
					);
					frame.appendChild(ifr);
					li.appendChild(frame);
				}
				const a = document.createElement("a");
				a.href = r.url;
				a.target = "_blank";
				a.rel = "noopener noreferrer";
				a.textContent = r.title || r.url;
				li.appendChild(a);
				ul.appendChild(li);
			});
			det.appendChild(ul);
			wrap.appendChild(det);
			root.appendChild(wrap);
		}

		function renderLessonFeedbackPanel() {
			const det = document.createElement("details");
			det.className = "erp-lab-lesson__feedback mb-3";
			const summ = document.createElement("summary");
			summ.textContent = "Rate this lesson";
			det.appendChild(summ);
			const fb = lesson.my_lesson_feedback || {};
			const p = document.createElement("p");
			p.className = "text-muted small";
			p.textContent = "Optional feedback for coaches (one rating per lesson).";
			det.appendChild(p);
			const starRow = document.createElement("div");
			starRow.className = "erp-lab-lesson__feedback-stars mb-2";
			starRow.setAttribute("role", "group");
			starRow.setAttribute("aria-label", "Star rating 1 to 5");
			let selectedStars = 0;
			if (fb.rating != null && fb.rating !== "") {
				const rv = Number(fb.rating);
				selectedStars = rv <= 1 ? Math.round(rv * 5) || 0 : Math.round(rv);
			}
			const starBtns = [];
			for (let i = 1; i <= 5; i++) {
				const b = document.createElement("button");
				b.type = "button";
				b.className = "btn btn-sm btn-outline-secondary me-1";
				b.textContent = String(i);
				b.title = `${i} of 5`;
				if (i === selectedStars) {
					b.classList.remove("btn-outline-secondary");
					b.classList.add("btn-primary");
				}
				b.addEventListener("click", () => {
					selectedStars = i;
					starBtns.forEach((btn, j) => {
						btn.classList.toggle("btn-primary", j + 1 === selectedStars);
						btn.classList.toggle("btn-outline-secondary", j + 1 !== selectedStars);
					});
				});
				starBtns.push(b);
				starRow.appendChild(b);
			}
			det.appendChild(starRow);
			const ta = document.createElement("textarea");
			ta.className = "form-control mb-2";
			ta.rows = 2;
			ta.placeholder = "Short comment (optional)";
			ta.value = fb.feedback || "";
			det.appendChild(ta);
			const submit = document.createElement("button");
			submit.type = "button";
			submit.className = "btn btn-secondary btn-sm";
			submit.textContent = "Save feedback";
			submit.addEventListener("click", () => {
				if (!selectedStars) {
					frappe.show_alert({ message: "Pick 1–5 stars first.", indicator: "orange" });
					return;
				}
				frappe.call({
					method: "erp_lab.api.portal_feedback.submit_lab_lesson_feedback",
					args: {
						task_code: lesson.task_code,
						rating: selectedStars,
						feedback: ta.value,
					},
					callback() {
						frappe.show_alert({ message: "Thanks — feedback saved.", indicator: "green" });
						loadLesson(render);
					},
				});
			});
			det.appendChild(submit);
			root.appendChild(det);
		}

		if (!lesson.guest_mode) {
			renderLessonFeedbackPanel();
		}

		if (!simpleMode && lesson.verifier_expect_doctype) {
			const adv = document.createElement("p");
			adv.className = "text-muted small";
			adv.textContent = `Verifier expects DocType: ${lesson.verifier_expect_doctype}`;
			root.appendChild(adv);
		}
		if (!simpleMode && lesson.verifier_expect_page) {
			const adv = document.createElement("p");
			adv.className = "text-muted small";
			adv.textContent = `Verifier expects Desk page: ${lesson.verifier_expect_page}`;
			root.appendChild(adv);
		}
		if (!simpleMode && lesson.verifier_dotted_path) {
			const adv = document.createElement("p");
			adv.className = "text-muted small";
			adv.textContent = `Verifier: ${lesson.verifier_dotted_path}`;
			root.appendChild(adv);
		}

		renderSubmissionPanel(root);
	}

	function startLesson() {
		if (!taskCode) {
			root.textContent = "Missing task.";
			return;
		}
		loadLesson(render);
	}

	if (typeof frappe !== "undefined" && typeof frappe.ready === "function") {
		frappe.ready(startLesson);
	} else {
		root.innerHTML =
			'<p class="text-danger">This page could not initialize. Use a standard Frappe web template or hard-refresh.</p>';
	}
})();
