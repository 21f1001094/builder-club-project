// Agentic EHR MVP frontend. Plain JS, no build step.
const $ = (s, el = document) => el.querySelector(s);
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const list = (arr) => (arr || []).filter(Boolean);
const splitLines = (s) => s.split(/\n|;/).map((x) => x.trim()).filter(Boolean);

async function api(path, opts = {}) {
  const res = await fetch(path, { headers: { "Content-Type": "application/json" }, ...opts, body: opts.body ? JSON.stringify(opts.body) : undefined });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.detail || `Request failed (${res.status})`);
  return data;
}

const state = { patients: [], patient: null, visit: null, runs: {}, selectedDx: null, rxRows: [] };

// ---------- boot ----------
async function boot() {
  const s = await api("/api/status");
  const m = $("#mode");
  m.textContent = s.live ? `Live agents · ${s.model}` : "Demo mode · no API key";
  m.className = "mode" + (s.live ? "" : " demo");
  $("#search").addEventListener("input", (e) => loadPatients(e.target.value));
  $("#newPatientBtn").onclick = newPatientModal;
  loadPatients();
}

async function loadPatients(q = "") {
  state.patients = await api(`/api/patients?q=${encodeURIComponent(q)}`);
  $("#patientList").innerHTML = state.patients.map((p) => `
    <li data-id="${p.id}" class="${state.patient?.id === p.id ? "active" : ""}">
      <div><strong>${esc(p.name)}</strong></div>
      <div class="sub">${esc(p.age)} ${esc((p.sex || "")[0] || "")} · ${esc(p.city)}, ${esc(p.state)}</div>
    </li>`).join("");
  document.querySelectorAll("#patientList li").forEach((li) => (li.onclick = () => openPatient(+li.dataset.id)));
}

// ---------- patient ----------
async function openPatient(id, tab = "visit") {
  state.patient = await api(`/api/patients/${id}`);
  state.visit = null; state.runs = {}; state.selectedDx = null; state.rxRows = [];
  document.querySelectorAll("#patientList li").forEach((li) => li.classList.toggle("active", +li.dataset.id === id));
  renderPatient(tab);
}

function patientHeader(p) {
  return `<div class="card"><div class="phead">
    <div><h2>${esc(p.name)}</h2>
      <div class="muted">${esc(p.age)} y · ${esc(p.sex)} · ${esc(p.city)}, ${esc(p.state)} · ${esc(p.language || "")}</div>
      <div class="muted small">ABHA ${esc(p.abha_id || "not linked")} · Blood group ${esc(p.blood_group || "?")} · ${p.weight_kg ? esc(p.weight_kg) + " kg" : "weight not recorded"}${p.pregnancy_status ? " · " + esc(p.pregnancy_status) : ""}</div>
    </div>
    <div style="max-width:55%">
      <div>${list(p.allergies).length ? list(p.allergies).map((a) => `<span class="pill red">⚠ ${esc(a)}</span>`).join("") : '<span class="pill">No known allergies</span>'}</div>
      <div>${list(p.chronic_conditions).map((c) => `<span class="pill amber">${esc(c)}</span>`).join("")}</div>
      <div>${list(p.current_medications).map((c) => `<span class="pill blue">${esc(c)}</span>`).join("")}</div>
    </div></div></div>`;
}

function renderPatient(tab) {
  const p = state.patient;
  $("#main").innerHTML = patientHeader(p) + `
    <div class="tabs"><button data-t="visit">New visit</button><button data-t="record">Past record (${p.visits.length} visits, ${p.labs.length} labs)</button></div>
    <div id="tabBody"></div>`;
  document.querySelectorAll(".tabs button").forEach((b) => { b.classList.toggle("active", b.dataset.t === tab); b.onclick = () => renderPatient(b.dataset.t); });
  tab === "visit" ? renderIntake() : renderRecord();
}

function renderRecord() {
  const p = state.patient;
  $("#tabBody").innerHTML = `<div class="consult">
    <div class="card"><h3>Visits</h3>${p.visits.map((v) => `<div class="visit">
      <div><strong>${esc(v.visit_date)}</strong> · ${esc(v.chief_complaint)}</div>
      <div class="muted small">${esc(v.symptoms)}</div>
      <div>Dx: ${esc(v.final_diagnosis || "—")}</div>
      ${list(v.final_prescription).length ? `<div class="small">Rx: ${list(v.final_prescription).map((r) => esc(`${r.generic_name} ${r.dose || ""} ${r.frequency || ""} × ${r.duration || ""}`)).join("; ")}</div>` : ""}
    </div>`).join("") || '<div class="muted">No visits yet.</div>'}</div>
    <div class="card"><h3>Labs</h3>${p.labs.map((l) => `<div class="item"><strong>${esc(l.test)}</strong>: ${esc(l.value)} ${esc(l.unit || "")}
      ${l.flag && l.flag !== "normal" ? `<span class="pill red">${esc(l.flag)}</span>` : ""}<span class="muted small"> · ${esc(l.test_date)}</span></div>`).join("") || '<div class="muted">No labs.</div>'}
      <h3 style="margin-top:14px">Other history</h3>
      <ul class="tight">${list(p.past_history).map((h) => `<li>${esc(h)}</li>`).join("")}</ul>
      <div class="small"><strong>Family:</strong> ${esc(p.family_history || "—")}</div>
      <div class="small"><strong>Social:</strong> ${esc(p.social_history || "—")}</div>
      <div class="small muted" style="margin-top:8px">Consent recorded: ${esc(p.consent_at || "—")}</div>
    </div></div>`;
}

// ---------- intake ----------
function renderIntake() {
  $("#tabBody").innerHTML = `<div class="card"><h3>Visit intake <span class="tag">entered by staff or patient</span></h3>
    <form id="intake">
      <label>Chief complaint *<input name="chief_complaint" required placeholder="e.g. Fever and body ache"></label>
      <label>Symptoms (in the patient's words is fine)<textarea name="symptoms" placeholder="e.g. High fever since 3 days, severe body ache, pain behind eyes, no cough"></textarea></label>
      <div class="grid">
        <label>Duration<input name="duration" placeholder="3 days"></label>
        <label>Temp (°C)<input name="temp_c" type="number" step="0.1"></label>
        <label>BP (mmHg)<input name="bp" placeholder="120/80"></label>
        <label>Pulse (/min)<input name="pulse" type="number"></label>
        <label>Resp. rate (/min)<input name="resp_rate" type="number"></label>
        <label>SpO₂ (%)<input name="spo2" type="number"></label>
        <label>Weight (kg)<input name="weight_kg" type="number" step="0.1"></label>
        <label>Blood sugar (mg/dL)<input name="rbs" type="number"></label>
        <label>Entered by<select name="entered_by"><option>staff</option><option>patient</option><option>doctor</option></select></label>
      </div>
      <label>Examination findings (doctor, optional)<textarea name="exam_notes" placeholder="e.g. Flushed, mild hepatomegaly, tourniquet test positive"></textarea></label>
      <button class="btn primary">Save visit and start AI review</button> <span id="intakeErr" class="err"></span>
    </form></div>`;
  $("#intake").onsubmit = async (e) => {
    e.preventDefault();
    const f = Object.fromEntries(new FormData(e.target));
    const vitals = {};
    ["temp_c", "bp", "pulse", "resp_rate", "spo2", "weight_kg", "rbs"].forEach((k) => { if (f[k]) vitals[k] = isNaN(+f[k]) ? f[k] : +f[k]; });
    try {
      state.visit = await api(`/api/patients/${state.patient.id}/visits`, { method: "POST", body: {
        chief_complaint: f.chief_complaint, symptoms: f.symptoms, duration: f.duration, vitals, exam_notes: f.exam_notes, entered_by: f.entered_by } });
      startConsult();
    } catch (err) { $("#intakeErr").textContent = err.message; }
  };
}

// ---------- consult ----------
function startConsult() {
  const v = state.visit;
  const vit = Object.entries(v.vitals || {}).map(([k, val]) => `<span class="pill">${esc(k)}: ${esc(val)}</span>`).join("");
  $("#tabBody").innerHTML = `
    <div class="card"><h3>Today · ${esc(v.chief_complaint)} <span class="tag">${esc(v.duration || "")}</span></h3>
      <div>${esc(v.symptoms)}</div><div style="margin-top:6px">${vit}</div>${v.exam_notes ? `<div class="small muted">Exam: ${esc(v.exam_notes)}</div>` : ""}</div>
    <div class="consult">
      <div class="card" id="histCard"></div>
      <div class="card" id="dxCard"></div>
      <div class="card wide" id="rxCard"><h3>3 · Prescription suggestions</h3><div class="muted">Pick a diagnosis above (or type your own) to get treatment suggestions.</div></div>
      <div class="card wide" id="finalCard" style="display:none"></div>
    </div>`;
  runHistoryThenDx();
}

const loading = (title, msg) => `<h3>${title}</h3><div class="muted"><span class="spinner"></span> ${msg}</div>`;
const errBox = (title, msg, retry) => `<h3>${title}</h3><div class="err">${esc(msg)}</div><button class="btn sm" onclick="${retry}">Retry</button>`;

async function runHistoryThenDx() {
  await runHistory();
  await runDiagnosis();
}

async function runHistory() {
  const el = $("#histCard");
  el.innerHTML = loading("1 · Relevant history", "History agent is reading the full record…");
  try {
    const r = await api(`/api/visits/${state.visit.id}/agents/history`, { method: "POST" });
    state.runs.history = r; renderHistory(r);
  } catch (e) { el.innerHTML = errBox("1 · Relevant history", e.message, "runHistory()"); }
}

function feedbackBar(run) {
  return `<div class="feedback" data-run="${run.run_id}">Was this useful?
    <button class="btn sm" data-a="accepted">👍 Accept</button><button class="btn sm" data-a="edited">✎ Partly</button><button class="btn sm" data-a="rejected">👎 Reject</button>
    <span class="muted">· ${esc(run.meta.model)}${run.meta.latency_ms ? ` · ${(run.meta.latency_ms / 1000).toFixed(1)} s` : ""}</span></div>`;
}
function wireFeedback(el) {
  el.querySelectorAll(".feedback button").forEach((b) => (b.onclick = async () => {
    const box = b.closest(".feedback");
    await api(`/api/ai_runs/${box.dataset.run}/feedback`, { method: "POST", body: { action: b.dataset.a } });
    box.innerHTML = `<span class="done">Feedback saved: ${b.dataset.a}</span>`;
  }));
}

function renderHistory(r) {
  const o = r.output, el = $("#histCard");
  const order = { high: 0, medium: 1, low: 2 };
  const items = [...list(o.relevant_items)].sort((a, b) => order[a.importance] - order[b.importance]);
  el.innerHTML = `<h3>1 · Relevant history <span class="tag">History agent</span></h3>
    <div>${esc(o.summary)}</div>
    ${list(o.red_flags).map((f) => `<div class="alert critical">⚠ ${esc(f)}</div>`).join("")}
    <div style="margin:8px 0">${list(o.allergies).map((a) => `<span class="pill red">Allergy: ${esc(a)}</span>`).join("")}${list(o.current_medications).map((m) => `<span class="pill blue">${esc(m)}</span>`).join("")}</div>
    ${items.map((i) => `<div class="item"><span class="imp ${i.importance}">${i.importance}</span><strong>${esc(i.item)}</strong>
       <span class="muted small">${esc(i.category)}${i.date ? " · " + esc(i.date) : ""}</span><div class="small">${esc(i.relevance)}</div></div>`).join("")}
    ${list(o.missing_information).length ? `<details open><summary>Ask the patient</summary><ul class="tight">${o.missing_information.map((q) => `<li>${esc(q)}</li>`).join("")}</ul></details>` : ""}
    ${feedbackBar(r)}`;
  wireFeedback(el);
}

async function runDiagnosis() {
  const el = $("#dxCard");
  el.innerHTML = loading("2 · Differential diagnosis", "Diagnosis agent is checking guidelines and evidence… (can take a minute)");
  try {
    const r = await api(`/api/visits/${state.visit.id}/agents/diagnosis`, { method: "POST" });
    state.runs.diagnosis = r; renderDiagnosis(r);
  } catch (e) { el.innerHTML = errBox("2 · Differential diagnosis", e.message, "runDiagnosis()"); }
}

function sourcesBlock(o) {
  const s = list(o.sources);
  return s.length ? `<details><summary>Sources (${s.length})</summary><div class="sources">${s.map((x) => `<a href="${esc(x.url)}" target="_blank" rel="noopener">${esc(x.title || x.url)}</a>`).join("")}</div></details>` : "";
}

function renderDiagnosis(r) {
  const o = r.output, el = $("#dxCard");
  el.innerHTML = `<h3>2 · Differential diagnosis <span class="tag">Diagnosis agent</span></h3>
    ${list(o.urgent_red_flags).map((f) => `<div class="alert critical">🚩 ${esc(f)}</div>`).join("")}
    ${list(o.differentials).map((d, i) => `<div class="dx" data-i="${i}">
      <div class="dx-top"><div class="dx-name">${esc(d.condition)} <span class="muted small">${esc(d.icd10)}</span></div><div class="dx-pct">${d.probability}%</div>
        <button class="btn sm sel">Select</button></div>
      <div class="bar"><div style="width:${d.probability}%"></div></div>
      <details><summary>Why · tests</summary>
        <div class="small">${esc(d.reasoning)}</div>
        ${list(d.supporting_findings).length ? `<div class="small"><strong>For:</strong> ${d.supporting_findings.map(esc).join("; ")}</div>` : ""}
        ${list(d.against_findings).length ? `<div class="small"><strong>Against:</strong> ${d.against_findings.map(esc).join("; ")}</div>` : ""}
        ${list(d.suggested_tests).length ? `<div class="small"><strong>Tests:</strong> ${d.suggested_tests.map(esc).join("; ")}</div>` : ""}
      </details></div>`).join("")}
    <div style="display:flex;gap:6px;margin-top:6px"><input id="customDx" placeholder="Or type your own diagnosis"><button class="btn sm" id="customDxBtn">Use</button></div>
    ${list(o.questions_to_ask).length ? `<details><summary>Questions to ask</summary><ul class="tight">${o.questions_to_ask.map((q) => `<li>${esc(q)}</li>`).join("")}</ul></details>` : ""}
    ${list(o.examination_focus).length ? `<details><summary>Examination focus</summary><ul class="tight">${o.examination_focus.map((q) => `<li>${esc(q)}</li>`).join("")}</ul></details>` : ""}
    ${sourcesBlock(o)}
    ${o.caveats ? `<div class="small muted" style="margin-top:6px">${esc(o.caveats)}</div>` : ""}
    ${feedbackBar(r)}`;
  el.querySelectorAll(".dx .sel").forEach((b) => (b.onclick = () => {
    const i = +b.closest(".dx").dataset.i;
    el.querySelectorAll(".dx").forEach((d) => d.classList.toggle("selected", +d.dataset.i === i));
    selectDiagnosis(o.differentials[i].condition);
  }));
  $("#customDxBtn").onclick = () => { const v = $("#customDx").value.trim(); if (v) { el.querySelectorAll(".dx").forEach((d) => d.classList.remove("selected")); selectDiagnosis(v); } };
  wireFeedback(el);
}

async function selectDiagnosis(dx) {
  state.selectedDx = dx;
  const el = $("#rxCard");
  el.innerHTML = loading(`3 · Prescription suggestions for ${esc(dx)}`, "Prescription agent is checking guidelines, allergies and interactions…");
  try {
    const r = await api(`/api/visits/${state.visit.id}/agents/prescription`, { method: "POST", body: { diagnosis: dx } });
    state.runs.prescription = r; renderPrescription(r);
  } catch (e) { el.innerHTML = errBox("3 · Prescription suggestions", e.message, `selectDiagnosis(${JSON.stringify(dx).replace(/"/g, "&quot;")})`); }
}

function renderPrescription(r) {
  const o = r.output, el = $("#rxCard");
  state.rxRows = list(o.medications).map((m) => ({ ...m, include: m.line !== "alternative" }));
  const order = { critical: 0, warning: 1, info: 2 };
  el.innerHTML = `<h3>3 · Prescription suggestions for ${esc(o.for_diagnosis)} <span class="tag">Prescription agent</span></h3>
    ${[...list(o.safety_alerts)].sort((a, b) => order[a.severity] - order[b.severity]).map((a) => `<div class="alert ${a.severity}">${a.severity === "critical" ? "⛔" : a.severity === "warning" ? "⚠" : "ℹ"} ${esc(a.message)}</div>`).join("")}
    <table class="rx"><thead><tr><th></th><th>Medicine</th><th>Dose</th><th>Frequency</th><th>Duration</th><th>Instructions</th></tr></thead><tbody>
    ${state.rxRows.map((m, i) => `<tr data-i="${i}">
      <td><input type="checkbox" class="inc" ${m.include ? "checked" : ""}></td>
      <td><strong>${esc(m.generic_name)}</strong> <span class="muted small">${esc(m.strength_and_form)}</span>
        <div class="small muted">${list(m.indian_brand_examples).map(esc).join(", ")} · ${esc(m.line.replace("_", " "))}${m.in_nlem ? " · NLEM" : ""}</div>
        <details><summary>Why</summary><div class="small">${esc(m.rationale)}</div></details></td>
      <td><input data-k="dose" value="${esc(m.dose)}"></td><td><input data-k="frequency" value="${esc(m.frequency)}"></td>
      <td><input data-k="duration" value="${esc(m.duration)}"></td><td><input data-k="instructions" value="${esc(m.instructions)}"></td></tr>`).join("")}
    </tbody></table>
    <button class="btn sm" id="addRx" style="margin-top:6px">+ Add medicine</button>
    ${list(o.avoid).length ? `<div style="margin-top:10px"><strong>Avoid:</strong><ul class="tight">${o.avoid.map((a) => `<li>${esc(a)}</li>`).join("")}</ul></div>` : ""}
    ${list(o.non_drug_advice).length ? `<div><strong>Advice:</strong><ul class="tight">${o.non_drug_advice.map((a) => `<li>${esc(a)}</li>`).join("")}</ul></div>` : ""}
    ${o.follow_up ? `<div><strong>Follow-up:</strong> ${esc(o.follow_up)}</div>` : ""}
    ${list(o.referral_criteria).length ? `<details><summary>Refer if</summary><ul class="tight">${o.referral_criteria.map((a) => `<li>${esc(a)}</li>`).join("")}</ul></details>` : ""}
    ${sourcesBlock(o)}
    ${o.caveats ? `<div class="small muted" style="margin-top:6px">${esc(o.caveats)}</div>` : ""}
    ${feedbackBar(r)}`;
  el.querySelectorAll("tr[data-i]").forEach((tr) => {
    const row = state.rxRows[+tr.dataset.i];
    tr.querySelector(".inc").onchange = (e) => (row.include = e.target.checked);
    tr.querySelectorAll("input[data-k]").forEach((inp) => (inp.oninput = () => (row[inp.dataset.k] = inp.value)));
  });
  $("#addRx").onclick = () => {
    const name = prompt("Generic name of the medicine to add");
    if (!name) return;
    state.rxRows.push({ generic_name: name, dose: "", frequency: "", duration: "", instructions: "", strength_and_form: "", indian_brand_examples: [], line: "first_line", rationale: "Added by doctor", include: true });
    renderRxTableOnly(o);
  };
  wireFeedback(el);
  renderFinalize(o);
}
function renderRxTableOnly(o) { const saved = state.rxRows; renderPrescription({ ...state.runs.prescription, output: { ...o, medications: saved } }); state.rxRows = saved; }

function renderFinalize(o) {
  const el = $("#finalCard"); el.style.display = "";
  el.innerHTML = `<h3>4 · Doctor's final decision</h3>
    <label>Final diagnosis<input id="fDx" value="${esc(state.selectedDx)}"></label>
    <label>Examination notes<textarea id="fExam">${esc(state.visit.exam_notes || "")}</textarea></label>
    <label>Advice to patient<textarea id="fAdvice">${esc(list(o.non_drug_advice).join("\n"))}</textarea></label>
    <label>Follow-up<input id="fFollow" value="${esc(o.follow_up || "")}"></label>
    <button class="btn primary" id="saveVisit">Sign and save to record</button> <span id="saveMsg"></span>`;
  $("#saveVisit").onclick = async () => {
    const meds = state.rxRows.filter((m) => m.include).map(({ generic_name, strength_and_form, dose, frequency, duration, instructions, indian_brand_examples }) =>
      ({ generic_name, strength_and_form, dose, frequency, duration, instructions, brand: list(indian_brand_examples)[0] || "" }));
    try {
      const v = await api(`/api/visits/${state.visit.id}/finalize`, { method: "POST", body: {
        final_diagnosis: $("#fDx").value, final_prescription: meds, advice: $("#fAdvice").value, follow_up: $("#fFollow").value, exam_notes: $("#fExam").value } });
      $("#saveMsg").innerHTML = `<span class="done" style="color:var(--accent)">Saved to the patient's record.</span> <button class="btn sm" id="printRx">Print prescription</button>`;
      $("#printRx").onclick = () => printRx(v);
    } catch (e) { $("#saveMsg").innerHTML = `<span class="err">${esc(e.message)}</span>`; }
  };
}

function printRx(v) {
  const p = state.patient;
  const w = window.open("", "_blank");
  w.document.write(`<html><head><title>Prescription</title><style>body{font-family:system-ui;margin:32px;max-width:720px}td,th{padding:6px;border-bottom:1px solid #ddd;text-align:left}table{border-collapse:collapse;width:100%}</style></head><body>
    <h2>℞ Prescription</h2><div>Dr. ____________________ · Reg. No. __________</div><hr>
    <div><strong>${esc(p.name)}</strong>, ${esc(p.age)} y, ${esc(p.sex)} · ${esc(v.visit_date)}</div>
    <div>Allergies: ${list(p.allergies).map(esc).join(", ") || "None known"}</div>
    <p><strong>Diagnosis:</strong> ${esc(v.final_diagnosis)}</p>
    <table><tr><th>Medicine</th><th>Dose</th><th>Frequency</th><th>Duration</th><th>Instructions</th></tr>
    ${list(v.final_prescription).map((m) => `<tr><td>${esc(m.generic_name)} ${esc(m.strength_and_form || "")}${m.brand ? ` (${esc(m.brand)})` : ""}</td><td>${esc(m.dose)}</td><td>${esc(m.frequency)}</td><td>${esc(m.duration)}</td><td>${esc(m.instructions)}</td></tr>`).join("")}</table>
    <p><strong>Advice:</strong><br>${esc(v.advice).replace(/\n/g, "<br>")}</p><p><strong>Follow-up:</strong> ${esc(v.follow_up)}</p>
    <p style="margin-top:48px">Signature ____________________</p></body></html>`);
  w.document.close(); w.print();
}

// ---------- new patient ----------
function newPatientModal() {
  const bg = document.createElement("div"); bg.className = "modal-bg";
  bg.innerHTML = `<div class="modal"><h3>New patient</h3><form id="np"><div class="grid">
    <label>Full name *<input name="name" required></label><label>Age<input name="age" type="number"></label>
    <label>Sex<select name="sex"><option>Female</option><option>Male</option><option>Other</option></select></label>
    <label>Phone<input name="phone"></label><label>ABHA ID<input name="abha_id"></label><label>City<input name="city"></label>
    <label>State<select name="state"><option>Delhi</option><option>Uttar Pradesh</option><option>Maharashtra</option><option>Tamil Nadu</option><option>Other</option></select></label>
    <label>Language<input name="language"></label><label>Blood group<input name="blood_group"></label><label>Weight (kg)<input name="weight_kg" type="number" step="0.1"></label>
    </div>
    <label>Allergies (one per line)<textarea name="allergies"></textarea></label>
    <label>Chronic conditions (one per line)<textarea name="chronic_conditions"></textarea></label>
    <label>Current medications (one per line)<textarea name="current_medications"></textarea></label>
    <label>Past history (one per line)<textarea name="past_history"></textarea></label>
    <label>Family history<input name="family_history"></label><label>Social history<input name="social_history"></label>
    <label>Pregnancy status<input name="pregnancy_status"></label>
    <label style="color:var(--ink)"><input type="checkbox" name="consent" style="width:auto"> Patient has given informed consent to store their health data digitally and to AI-assisted review by the doctor (DPDP Act, 2023).</label>
    <button class="btn primary">Create</button> <button type="button" class="btn" id="npCancel">Cancel</button> <span class="err" id="npErr"></span></form></div>`;
  document.body.appendChild(bg);
  $("#npCancel").onclick = () => bg.remove();
  $("#np").onsubmit = async (e) => {
    e.preventDefault();
    const f = Object.fromEntries(new FormData(e.target));
    const body = { ...f, age: f.age ? +f.age : null, weight_kg: f.weight_kg ? +f.weight_kg : null, consent: !!f.consent,
      allergies: splitLines(f.allergies), chronic_conditions: splitLines(f.chronic_conditions), current_medications: splitLines(f.current_medications), past_history: splitLines(f.past_history) };
    try { const p = await api("/api/patients", { method: "POST", body }); bg.remove(); await loadPatients(); openPatient(p.id); }
    catch (err) { $("#npErr").textContent = err.message; }
  };
}

boot();
