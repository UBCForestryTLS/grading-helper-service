"""Instructor SPA rendered as HTML from the LTI launch endpoint."""

from html import escape


def render_instructor_ui(
    launch_id: str,
    session_token: str,
    base_url: str,
    user_name: str = "",
    course_title: str = "",
    roles: list[str] | None = None,
) -> str:
    """Render the instructor single-page application as an HTML string."""
    roles = roles or []
    safe_name = escape(user_name)
    safe_course = escape(course_title)
    safe_roles = ", ".join(escape(r) for r in roles)
    safe_token = escape(session_token)
    safe_base_url = escape(base_url)
    safe_launch_id = escape(launch_id)

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <meta name="session-token" content="{safe_token}">
  <title>Grading Helper</title>
  <style>
    body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
           margin: 0; padding: 16px; background: #f5f5f5; color: #333; }}
    .card {{ background: white; border-radius: 8px; padding: 16px; margin-bottom: 16px;
             box-shadow: 0 1px 3px rgba(0,0,0,0.1); }}
    .user-info {{ font-size: 0.9em; color: #666; }}
    h1 {{ margin: 0 0 4px 0; font-size: 1.4em; color: #1a1a1a; }}
    h2 {{ margin: 0 0 12px 0; font-size: 1.1em; }}
    button {{ background: #0066cc; color: white; border: none; border-radius: 4px;
              padding: 8px 16px; cursor: pointer; font-size: 0.95em; }}
    button:hover {{ background: #0052a3; }}
    button:disabled {{ background: #999; cursor: not-allowed; }}
    select {{ width: 100%; padding: 8px; font-size: 0.95em; border: 1px solid #ccc;
              border-radius: 4px; margin-bottom: 12px; }}
    .hidden {{ display: none; }}
    .error {{ color: #cc0000; font-size: 0.9em; margin-top: 8px; }}
    .success {{ color: #006600; font-size: 0.9em; margin-top: 8px; }}
    .status {{ font-size: 0.9em; color: #555; margin-top: 8px; }}
    table {{ width: 100%; border-collapse: collapse; font-size: 0.9em; }}
    th, td {{ padding: 8px; text-align: left; border-bottom: 1px solid #eee; }}
    th {{ background: #f0f0f0; font-weight: 600; }}
    .results-table-container {{width: 100%; overflow-x: auto;}}
    #results-table {{table-layout: fixed; width: 1200px; min-width: 100%; }}
    #results-table th {{position: relative; }}
    #results-table td {{overflow-wrap: anywhere; }}
    #results-table th,
    #results-table td {{ border-right: 1px solid #cbd5e1;}}
    #results-table .column-resizer {{position: absolute; top: 0; right: -5px; width: 10px; height: 100%; cursor: col-resize; user-select: none; touch-action: none; z-index: 5; }}
    #results-table .column-resizer::after {{ content: ''; position: absolute; top: 0; bottom: 0; left: 50%; width: 1px; transform: translateX(-50%); background: transparent;}}
    #results-table .column-resizer:hover::after,
    #results-table .column-resizer.dragging::after {{background: #0066cc;}}
    .badge {{ display: inline-block; padding: 2px 8px; border-radius: 12px;
              font-size: 0.8em; font-weight: 600; }}
    .badge-pending {{ background: #fff3cd; color: #856404; }}
    .badge-processing {{ background: #cce5ff; color: #004085; }}
    .badge-done {{ background: #d4edda; color: #155724; }}
    .badge-partial {{ background: #fff3cd; color: #856404; border: 1px solid #f0d78c; }}
    .badge-failed {{ background: #f8d7da; color: #721c24; }}
    .badge-cancelled {{ background: #b9bdba; color: #666967; }}
    a.authorize-link {{ color: #0066cc; text-decoration: none; }}
    a.authorize-link:hover {{ text-decoration: underline; }}

    .tab-bar {{ display: flex; border-bottom: 2px solid #ddd; margin-bottom: 16px; }}
    .tab {{ padding: 10px 20px; cursor: pointer; border: none; background: none;
            font-size: 0.95em; color: #666; border-bottom: 2px solid transparent;
            margin-bottom: -2px; }}
    .tab.active {{ color: #0066cc; border-bottom-color: #0066cc; font-weight: 600; }}
    .tab:hover {{ color: #0052a3; background: none; }}
    .tab-content {{ display: none; }}
    .tab-content.active {{ display: block; }}

    .steps {{ display: flex; align-items: center; padding: 12px 16px;
              background: white; border-radius: 8px; margin-bottom: 16px;
              box-shadow: 0 1px 3px rgba(0,0,0,0.1); }}
    .step {{ display: flex; align-items: center; color: #999; font-size: 0.9em; }}
    .step.active {{ color: #0066cc; font-weight: 600; }}
    .step.done {{ color: #006600; }}
    .step-num {{ display: inline-flex; align-items: center; justify-content: center;
                 width: 22px; height: 22px; border-radius: 50%;
                 background: #ddd; color: #666; font-size: 0.8em; font-weight: 700;
                 margin-right: 6px; }}
    .step.active .step-num {{ background: #0066cc; color: white; }}
    .step.done .step-num {{ background: #006600; color: white; }}
    .step-arrow {{ margin: 0 12px; color: #ccc; font-size: 1.1em; }}

    .stats-bar {{ display: flex; gap: 24px; padding: 14px 20px; background: #f0f7ff;
                  border-radius: 6px; margin-bottom: 16px; }}
    .stat {{ text-align: center; flex: 1; }}
    .stat-value {{ font-size: 1.3em; font-weight: 700; color: #0066cc; }}
    .stat-label {{ font-size: 0.8em; color: #666; margin-top: 2px; }}

    .student-header td {{ background: #e8f0fe; font-weight: 600;
                          padding: 10px 8px; border-bottom: 2px solid #c4d8f0; }}
    .student-header {{ cursor: pointer; user-select: none; }}
    .student-header .chevron {{ display: inline-block; width: 1em; transition: transform .15s; }}
    .student-header.collapsed .chevron {{ transform: rotate(-90deg); }}

    .results-header {{ display: flex; justify-content: space-between;
                       align-items: center; margin-bottom: 12px; }}
    .results-header h2 {{ margin: 0; }}

    .btn-small {{ padding: 4px 12px; font-size: 0.85em; }}
    .btn-link {{ background: none; border: none; color: #0066cc; cursor: pointer;
                 font-size: 0.9em; padding: 0; }}
    .btn-link:hover {{ text-decoration: underline; background: none; }}
    .overridden {{ color: #0066cc; font-weight: 600; }}
    .badge-override {{ background: #e8f0fe; color: #1a56db; font-size: 0.75em; 
                    padding: 1px 6px; border-radius: 10px; margin-left: 4px; }}
    .override-form {{ display: flex; flex-direction: column; gap: 4px; min-width: 160px; }}
    .override-form input {{ padding: 4px 6px; font-size: 0.85em; border: 1px solid #ccc;
                            border-radius: 4px; width: 70px; }}
    .override-form textarea {{ padding: 4px 6px; font-size: 0.85em; border: 1px solid #ccc;
                            border-radius: 4px; resize: vertical; width: auto; }}
    .override-form .btn-row {{ display: flex; gap: 4px; }}
    .btn-save {{ background: #006600; padding: 3px 10px; font-size: 0.82em; }}
    .btn-save:hover {{ background: #004d00; }}
    .btn-revert {{ background: #cc0000; padding: 3px 10px; font-size: 0.82em; }}
    .btn-revert:hover {{ background: #990000; }}
    tr.row-failed {{ background: #fff5f5; }}
    tr.row-failed td {{ border-bottom-color: #f5c6cb; }}
    .qa-cell {{ word-break: break-word; vertical-align: top; }}
    .qa-name {{ font-weight: 700; margin-bottom: 4px; }}
    .qa-question {{ font-style: italic; color: #444; }}
    .qa-divider {{ border: 0; border-top: 1px solid #333; margin: 12px 0; }}
    .qa-label {{ font-weight: 700; margin-bottom: 4px; }}
    .cg-cell {{ white-space: nowrap; vertical-align: middle; text-align: center; }}
    .conf-line {{ margin-bottom: 8px; }}
    .grade-line {{ font-weight: 600; }}
    #results-table th:nth-child(2) {{text-align: center;}}
    #results-table td:nth-child(4) {{ word-break: break-word; }}
    #history-table tbody tr:hover {{ background: #f8f8f8; }}
    .prompt-section {{
        margin: 16px 0;
    }}

    .prompt-section h3 {{
        margin: 0 0 6px 0;
        font-size: 1em;
    }}

    .prompt-description {{
        font-size: 0.9em;
        color: #666;
        margin: 0 0 8px 0;
    }}

    #grading-prompt {{
        width: 100%;
        box-sizing: border-box;
        padding: 10px;
        font-family: inherit;
        font-size: 0.9em;
        line-height: 1.4;
        border: 1px solid #ccc;
        border-radius: 4px;
        resize: vertical;
    }}

    #grading-prompt:focus {{
        outline: none;
        border-color: #0066cc;
    }}

    .prompt-notice {{
        margin-top: 6px;
        font-size: 0.8em;
        color: #666;
    }}
    .conf-badge {{ display: inline-block; padding: 2px 8px; border-radius: 12px;
                font-size: 0.85em; font-weight: 600; white-space: nowrap; }}
    .conf-low {{ background: #f8d7da; color: #721c24; }}
    .conf-medium {{ background: #ffe5cc; color: #8a4b00; }}
    .conf-high {{ background: #d4edda; color: #155724; }}
    .view-controls {{ display: flex; flex-wrap: wrap; align-items: center; gap: 8px; margin-bottom: 12px;font-size: 0.9em; }}
    .view-controls select {{ width: auto; margin-bottom: 0; }}
    .student-tag {{ display: none; font-size: 0.8em; color: #666; margin-bottom: 6px; }}
    #results-table.flat-view .student-tag {{ display: block; }}
    .review-box {{ margin-top: 10px; font-size: 0.85em; }}
    .review-badge {{ width: fit-content; margin-bottom: 6px; padding: 2px 8px;
    border-radius: 10px; background: #d4edda; color: #155724;
    font-size: 0.8em; font-weight: 600; }}
  </style>
</head>
<body>
  <div class="card">
    <h1>UBC Forestry Grading Helper</h1>
    <div class="user-info">
      <span>User: {safe_name}</span> &nbsp;|&nbsp;
      <span>Course: {safe_course}</span> &nbsp;|&nbsp;
      <span>Roles: {safe_roles}</span>
    </div>
  </div>

  <div class="tab-bar">
    <button class="tab active" id="tab-btn-grade" onclick="switchTab('grade')">Grade a Quiz</button>
    <button class="tab" id="tab-btn-history" onclick="switchTab('history')">Past Jobs</button>
  </div>

  <div id="tab-grade" class="tab-content active">
    <div class="steps">
      <div class="step active" id="step-1">
        <span class="step-num">1</span> Select Quiz
      </div>
      <span class="step-arrow">&rarr;</span>
      <div class="step" id="step-2">
        <span class="step-num">2</span> Grade
      </div>
      <span class="step-arrow">&rarr;</span>
      <div class="step" id="step-3">
        <span class="step-num">3</span> Review &amp; Push
      </div>
    </div>

    <div id="section-quiz" class="card">
      <h2>Select Quiz to Grade</h2>
      <button id="btn-load-quizzes" onclick="loadQuizzes()">Load Quizzes</button>
      <div id="quiz-list-container" class="hidden">
        <br>
        <select id="quiz-select">
          <option value="">-- Select a quiz --</option>
        </select>
        <div id="prompt-section" class="prompt-section">
            <h3>Grading Instructions</h3>
            <p class="prompt-description">
            These instructions will be used by the AI when grading student submissions.
            You can customize them before starting the grading job.
            </p>

            <textarea
            id="grading-prompt"
            rows="8"
            placeholder="Enter grading instructions here"
            ></textarea>

            <div class="prompt-notice">
            Additional technical grading instructions are automatically applied and
            cannot be modified.
            </div>
        </div>
        <button id="btn-start-grading" onclick="startGrading()" disabled>
          Start AI Grading
        </button>
        <button id="btn-cancel-grading" style="display:none;">Cancel Grading</button>
      </div>
      <div id="auth-prompt" class="hidden">
        <p>Canvas access not authorized yet.</p>
        <a class="authorize-link" id="authorize-link" href="#">
          Click here to authorize Canvas access
        </a>
      </div>
      <div id="quiz-error" class="error hidden"></div>
    </div>

    <div id="section-grading" class="card hidden">
      <h2>Grading in Progress</h2>
      <div id="grading-status" class="status">Starting...</div>
    </div>

    <div id="section-results" class="card hidden">
      <div class="results-header">
        <div>
          <h2 id="results-title">Grading Results</h2>
          <button id="btn-toggle-prompt" style="margin-top:4px; display:block;" onclick="togglePromptDisplay()">Show prompt used</button>
        </div>
        <button id="btn-back-history" class="btn-link hidden"
                onclick="backToHistory()">&larr; Back to Past Jobs</button>
      </div>
      <div id="prompt-display" class="card hidden" style="background:#f8f9fa; margin-bottom:12px;">
       <h3 style="margin:0 0 8px 0; font-size:0.95em;">Prompt used for this job</h3>
       <pre id="prompt-display-text" style="white-space:pre-wrap; font-size:0.85em; margin:0; font-family:inherit;"></pre>
      </div>
      <div class="stats-bar">
        <div class="stat">
          <div class="stat-value" id="stat-students">0</div>
          <div class="stat-label">Students</div>
        </div>
        <div class="stat">
          <div class="stat-value" id="stat-questions">0</div>
          <div class="stat-label">Questions</div>
        </div>
        <div class="stat">
          <div class="stat-value" id="stat-avg">&mdash;</div>
          <div class="stat-label">Avg Score</div>
        </div>
        <div class="stat">
          <div class="stat-value" id="stat-max">&mdash;</div>
          <div class="stat-label">Max Points</div>
        </div>
      </div>
      <div id="results-summary" class="status"></div>
      <br>
      <div class="view-controls">
        <label for="sort-select">Sort by:</label>
        <select id="sort-select" onchange="sortConfidence(this.value)">
          <option value="">Student</option>
          <option value="asc">AI confidence: lowest first</option>
          <option value="desc">AI confidence: highest first</option>
        </select>

        <label for="conf-filter">Confidence:</label>
        <select id="conf-filter" onchange="onConfFilterChange()">
          <option value="all">All</option>
          <option value="low">Low (0–50)</option>
          <option value="medium">Medium (51–79)</option>
          <option value="high">High (80–100)</option>
          <option value="none">No confidence</option>
          <option value="custom">Custom…</option>
        </select>
        <div id="conf-custom" class="hidden" role="group">
          <select id="conf-op" aria-label="Confidence comparison operator" onchange="onFilterChange()">
            <option value="gte">&ge;</option>
            <option value="lte">&le;</option>
          </select>
          <input type="number" id="conf-value" min="0" max="100" step="1" aria-label="Confidence threshold"
                 style="width:70px" oninput="onFilterChange()">
        </div>

        <label for="override-filter">Show Results:</label>
        <select id="override-filter" onchange="onFilterChange()">
          <option value="all">All</option>
          <option value="overridden">Overridden</option>
          <option value="not_overridden">Not overridden</option>
        </select>

        <label for="review-filter">Review status:</label>
        <select id="review-filter" onchange="onFilterChange()">
          <option value="all">All</option>
          <option value="reviewed">Reviewed</option>
          <option value="not_reviewed">Not reviewed</option>
        </select>

        <button class="btn-link" onclick="clearFilters()">Clear filters</button>
        <span id="view-count" class="status"></span>
      </div>
      <div class="results-table-container">
        <table id="results-table">
            <colgroup id="results-colgroup">
            <col>
            <col>
            <col>
            <col>
            <col>
            </colgroup>
            <thead>
            <tr>
                <th>Question / Student Answer</th>
                <th>Grade / AI Confidence</th>
                <th>Max</th>
                <th>Feedback</th>
                <th>Override</th>
            </tr>
            </thead>
            <tbody id="results-tbody"></tbody>
        </table>
        </div>
      <br>
      <button id="btn-passback" onclick="pushGrades()">Push Grades to Canvas</button>
      <button id="btn-retry-failed" style="display:none;" onclick="retryFailed()">Retry Failed Submissions</button>
      <div id="passback-status" class="status hidden"></div>
    </div>
  </div>

  <div id="tab-history" class="tab-content">
    <div class="card">
      <h2>Past Grading Jobs</h2>
      <table id="history-table">
        <thead>
          <tr>
            <th>Quiz Name</th>
            <th>Date</th>
            <th>Submissions</th>
            <th>Status</th>
            <th></th>
          </tr>
        </thead>
        <tbody id="history-tbody"></tbody>
      </table>
      <div id="history-empty" class="status hidden">No past jobs found.</div>
      <div id="history-error" class="error hidden"></div>
    </div>
  </div>

  <script>
    const SESSION_TOKEN = document.querySelector('meta[name="session-token"]').getAttribute('content');
    const BASE_URL = '{safe_base_url}';
    const LAUNCH_ID = '{safe_launch_id}';
    const USER_ROLES = {list(roles)};    
    const ALLOWED_ROLES = ["Instructor", "TeachingAssistant", "Administrator"];
    const IS_AUTHORIZED = USER_ROLES.some(r => ALLOWED_ROLES.includes(r));	
    let currentJobId = null;
    let currentJobStatus = null;
    let pollTimer = null;
    let cameFromHistory = false;
    let defaultPrompt = '';
    let currentPrompt = '';
    let currentGroups = {{}};
    let currentSubs = [];
    let groupOrder = [];
    let headerNodes = {{}};
    let rowNodes = {{}};
    let sortDir = null;
    const collapsedGroups = new Set();
    let lastReviewRefresh = 0;

    let filterState = {{ conf: 'all', op: 'gte', value: null, override: 'all', review: 'all' }};

    function readFilters() {{
      const raw = document.getElementById('conf-value').value;
      const num = raw === '' ? null : Number(raw);   // Number('') is 0, so guard it
      filterState.conf = document.getElementById('conf-filter').value;
      filterState.op = document.getElementById('conf-op').value;
      filterState.value = (num === null || isNaN(num)) ? null : num;
      filterState.override = document.getElementById('override-filter').value;
      filterState.review = document.getElementById('review-filter').value;
      document.getElementById('conf-custom')
        .classList.toggle('hidden', filterState.conf !== 'custom');
    }}

    function onFilterChange() {{ readFilters(); applyView(); }}

    function onConfFilterChange() {{
        const sel = document.getElementById('conf-filter').value;
        const input = document.getElementById('conf-value');
        if (sel === 'custom' && input.value === '') input.value = '0';
        onFilterChange();
    }}

    function clearFilters() {{
      document.getElementById('conf-filter').value = 'all';
      document.getElementById('conf-op').value = 'gte';
      document.getElementById('conf-value').value = '';
      document.getElementById('override-filter').value = 'all';
      document.getElementById('review-filter').value = 'all';
      onFilterChange();
    }}

    function isOverridden(sub) {{
      return sub.instructor_grade != null ||
        (sub.instructor_feedback != null && sub.instructor_feedback !== '');
    }}

    function confidenceBand(c) {{
        if (c == null) return null;
        if (c <= 50) return 'low';
        if (c <= 79) return 'medium';
        return 'high';
    }}

    function matchesConfidenceFilter(sub) {{
      const c = sub.ai_confidence, m = filterState.conf;
      if (m === 'all') return true;
      if (m === 'none') return c == null;
      if (m === 'custom' && filterState.value == null) return true;
      if (c == null) return false;
      if (m === 'low' || m === 'medium' || m === 'high') return confidenceBand(c) === m;

      if (m === 'custom') {{
        if (filterState.value == null) {{
            return true;
        }}

        if (filterState.op === 'gte') {{
            return c >= filterState.value;
        }}

        return c <= filterState.value;
      }}
      return true;
    }}

    function matchesOverrideFilter(sub) {{
      if (filterState.override === 'all') return true;
      return (filterState.override === 'overridden') === isOverridden(sub);
    }}

    function matchesFilters(sub) {{ return matchesConfidenceFilter(sub) && matchesOverrideFilter(sub) && matchesReviewFilter(sub); }}

    function syncSubmission(submissionId, updated) {{
      for (const uid of groupOrder) {{
        const sub = currentGroups[uid].find(s => String(s.submission_id) === String(submissionId));
        if (sub) {{
            Object.assign(sub,updated);
            renderReview(sub);
            return;
        }}
      }}
    }}

    function authHeaders() {{
      return {{
        'Authorization': 'Bearer ' + SESSION_TOKEN,
        'Content-Type': 'application/json',
      }};
    }}

    // Canvas returns question text and (sometimes) student answers wrapped in
    // HTML markup like <p><span>...</span></p>. Render that into a detached
    // element and read textContent to get the plain-text version. Using a
    // detached node means any <script> in the HTML never executes.
    function stripHtml(value) {{
      if (value == null) return '';
      const s = String(value);
      if (s.indexOf('<') === -1) return s;

      // detached nodes can still trigger requests (e.g. <img src="..." /> elements)
      // thus, attempt to remove tags via regex as an extra safety precaution
      const sNoTags = s.replace(/<\/*[^>]*\/*>/gm, "");

      const tmp = document.createElement('div');
      tmp.innerHTML = sNoTags;
      return (tmp.textContent || tmp.innerText || '').trim();
    }}

    function createEl(tag, cls, text) {{
        const e = document.createElement(tag);
        if (cls) e.className = cls;
        if (text != null) e.textContent = text;
        return e;
    }}

    function showError(elementId, msg) {{
      const el = document.getElementById(elementId);
      el.textContent = msg;
      el.classList.remove('hidden');
    }}

    async function getErrorMessage(resp) {{
      try {{
        const body = await resp.clone().json();
        if (body.detail && typeof body.detail === 'string') return body.detail;
      }} catch (e) {{}}
      const messages = {{
        403: 'You do not have permission to perform this action.',
        404: 'The requested resource was not found.',
        409: 'This quiz has already been graded.',
        422: 'No gradable submissions were found in this quiz.',
        502: 'Could not reach Canvas. Please try again later.',
        503: 'Canvas API is not configured. Contact your administrator.',
      }};
      return messages[resp.status] || 'Something went wrong. Please try again.';
    }}

    function switchTab(tab) {{
      // If the user is currently viewing a past job's results (which renders
      // inside the Grade tab) and clicks "Grade a Quiz", reset the Grade tab
      // back to step 1 so they can start a fresh grading job.
      if (tab === 'grade' && cameFromHistory) {{
        resetGradeTab();
      }}
      document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
      document.querySelectorAll('.tab-content').forEach(c => c.classList.remove('active'));
      document.getElementById('tab-btn-' + tab).classList.add('active');
      document.getElementById('tab-' + tab).classList.add('active');
      if (tab === 'history') loadPastJobs();
    }}

    // Restore the Grade tab to its initial "select a quiz" state. Used when
    // returning from a past-job results view so the next grading run starts
    // cleanly without leftover UI from the previous job.
    function resetGradeTab() {{
        collapsedGroups.clear();
      cameFromHistory = false;
      currentJobId = null;
      document.getElementById('section-quiz').classList.remove('hidden');
      document.getElementById('section-grading').classList.add('hidden');
      document.getElementById('section-results').classList.add('hidden');
      document.getElementById('btn-back-history').classList.add('hidden');
      document.getElementById('results-title').textContent = 'Grading Results';
      document.getElementById('passback-status').classList.add('hidden');
      document.getElementById('btn-passback').disabled = false;
      document.getElementById('grading-prompt').value = defaultPrompt;
      document.getElementById('prompt-display').classList.add('hidden');
      document.getElementById('btn-toggle-prompt').classList.add('hidden');
      currentPrompt = '';
      setStep(1);
    }}

    function setStep(n) {{
      [1, 2, 3].forEach(i => {{
        const el = document.getElementById('step-' + i);
        el.classList.remove('active', 'done');
        if (i < n) el.classList.add('done');
        if (i === n) el.classList.add('active');
      }});
    }}

    async function loadDefaultPrompt() {{
        const promptInput = document.getElementById('grading-prompt');

        try {{
            const resp = await fetch(BASE_URL + '/jobs/default-prompt', {{
            headers: authHeaders(),
            }});

            if (!resp.ok) {{
            promptInput.placeholder = 'Could not load grading instructions.';
            return;
            }}

            const data = await resp.json();
            defaultPrompt = data.default_prompt || '';
            promptInput.value = defaultPrompt;
        }} catch (e) {{
            promptInput.placeholder = 'Could not load grading instructions.';
        }}
        }}

    // Fetch the instructor's quizzes from Canvas via the LTI proxy endpoint.
    // If Canvas returns 401 the instructor needs to OAuth-authorize the tool;
    // we surface the authorize link instead of an error.
    async function loadQuizzes() {{
		if (!IS_AUTHORIZED) return;

      document.getElementById('btn-load-quizzes').disabled = true;
      document.getElementById('quiz-error').classList.add('hidden');
      document.getElementById('auth-prompt').classList.add('hidden');
      try {{
        const resp = await fetch(BASE_URL + '/lti/quizzes?launch_id=' + LAUNCH_ID, {{
          headers: authHeaders(),
        }});
        if (resp.status === 401) {{
          const authLink = BASE_URL + '/lti/oauth/authorize?launch_id=' + LAUNCH_ID;
          document.getElementById('authorize-link').href = authLink;
          document.getElementById('auth-prompt').classList.remove('hidden');
          document.getElementById('btn-load-quizzes').disabled = false;
          return;
        }}
        if (!resp.ok) {{
          showError('quiz-error', await getErrorMessage(resp));
          document.getElementById('btn-load-quizzes').disabled = false;
          return;
        }}
        const quizzes = await resp.json();
        const select = document.getElementById('quiz-select');
        quizzes.forEach(q => {{
          const opt = document.createElement('option');
          opt.value = q.id;
          opt.textContent = q.title || ('Quiz ' + q.id);
          select.appendChild(opt);
        }});
        document.getElementById('quiz-list-container').classList.remove('hidden');
        await loadDefaultPrompt();
        select.addEventListener('change', () => {{
          document.getElementById('btn-start-grading').disabled = !select.value;
        }});
      }} catch (e) {{
        showError('quiz-error', 'Could not connect to the server. Please try again.');
        document.getElementById('btn-load-quizzes').disabled = false;
      }}
    }}

    // Three-step flow: (1) create the grading job from the chosen quiz,
    // (2) kick off the AI grading run, (3) start polling for completion.
    // The AI grading endpoint returns immediately; results land in DynamoDB
    // as Bedrock calls finish, which is why we poll the job status below.
    async function startGrading() {{
      const select = document.getElementById('quiz-select');
      const quizId = select.value;
      if (!quizId) return;
      const quizTitle = select.options[select.selectedIndex].text;

      document.getElementById('btn-start-grading').disabled = true;
      setStep(2);
      document.getElementById('section-grading').classList.remove('hidden');
      document.getElementById('grading-status').textContent = 'Creating grading job...';

      try {{
        const promptValue = document.getElementById('grading-prompt').value.trim();
        const customPrompt = promptValue === defaultPrompt.trim() ? null : promptValue;

        const resp = await fetch(BASE_URL + '/lti/jobs', {{
          method: 'POST',
          headers: authHeaders(),
          body: JSON.stringify({{ launch_id: LAUNCH_ID, quiz_id: quizId, quiz_title: quizTitle, custom_instructions: customPrompt }}),
        }});
        if (!resp.ok) {{
          document.getElementById('grading-status').textContent = await getErrorMessage(resp);
          document.getElementById('btn-start-grading').disabled = false;
          setStep(1);
          return;
        }}
        const job = await resp.json();
        currentJobId = job.job_id;
        
        document.getElementById('btn-cancel-grading').style.display = 'inline-block';

        document.getElementById('grading-status').textContent = 'Starting AI grading...';
        const gradeResp = await fetch(BASE_URL + '/jobs/' + currentJobId + '/grade', {{
          method: 'POST',
          headers: authHeaders(),
        }});
        if (!gradeResp.ok) {{
          document.getElementById('grading-status').textContent = await getErrorMessage(gradeResp);
          document.getElementById('btn-start-grading').disabled = false;
          document.getElementById('btn-cancel-grading').style.display = 'none';
          setStep(1);
          return;
        }}

        document.getElementById('grading-status').textContent = 'Grading in progress...';
        pollJobStatus();
      }} catch (e) {{
        document.getElementById('grading-status').textContent =
          'Could not connect to the server. Please try again.';
        document.getElementById('btn-start-grading').disabled = false;
        document.getElementById('btn-cancel-grading').style.display = 'none';
        setStep(1);
      }}
    }}

    function pollJobStatus() {{
      // Guard against overlapping pollers if startGrading is triggered twice
      // before a previous interval clears (e.g. user double-clicks).
      if (pollTimer) {{
        clearInterval(pollTimer);
        pollTimer = null;
      }}
      pollTimer = setInterval(async () => {{
        try {{
          const resp = await fetch(BASE_URL + '/jobs/' + currentJobId, {{
            headers: authHeaders(),
          }});
          if (!resp.ok) return;
          const job = await resp.json();
          document.getElementById('grading-status').textContent =
            'Status: ' + job.status + ' (' + job.total_submissions + ' submissions)';

          if (job.status === 'COMPLETED') {{
            clearInterval(pollTimer);
            setStep(3);
            currentJobStatus = job.status;
            document.getElementById('btn-cancel-grading').style.display = 'none';
			document.getElementById('btn-start-grading').disabled = true;
            await showResults();
          }} else if (job.status === 'COMPLETED_WITH_ERRORS') {{
            clearInterval(pollTimer);
            setStep(3);
            currentJobStatus = job.status;
            document.getElementById('btn-cancel-grading').style.display = 'none';
            document.getElementById('btn-start-grading').disabled = true;
            await showResults();
          }} else if (job.status === 'FAILED') {{
            clearInterval(pollTimer);
            document.getElementById('grading-status').textContent =
              'Grading failed: ' + (job.error_message || 'Unknown error');
              document.getElementById('btn-cancel-grading').style.display = 'none';
			  document.getElementById('btn-start-grading').disabled = false;
          }} else if (job.status === 'CANCELLED') {{
                clearInterval(pollTimer);
				currentJobId = null;
                document.getElementById('grading-status').textContent = 'Grading cancelled.';
                document.getElementById('btn-cancel-grading').style.display = 'none';
                document.getElementById('btn-cancel-grading').disabled = false;
                document.getElementById('section-results').classList.add('hidden');
                document.getElementById('btn-start-grading').disabled = false;
                document.getElementById('section-grading').classList.add('hidden');
                setStep(1);
		  }}
        }} catch (e) {{
          // Keep polling on transient errors
        }}
      }}, 2000);
    }}

    function togglePromptDisplay() {{
        const el = document.getElementById('prompt-display');
        const btn = document.getElementById('btn-toggle-prompt');
        const isHidden = el.classList.contains('hidden');

        if(isHidden) {{
            document.getElementById('prompt-display-text').textContent = currentPrompt;
            el.classList.remove('hidden');
            btn.textContent = 'Hide prompt used';
        }} else {{
            el.classList.add('hidden');
            btn.textContent = 'Show prompt used';
                }}
            }}
        

    function subUid(sub) {{ 
        return sub.canvas_user_id || 'unknown'; 
    }}

    function compareQuestions(a, b) {{
        const na = Number(a.question_id), nb = Number(b.question_id);
        if (!isNaN(na) && !isNaN(nb) && na !== nb) return na - nb;
        return String(a.question_name || '').localeCompare(
            String(b.question_name || ''), undefined, {{ numeric: true }});
    }}

    function computeTotals() {{
        const totals = {{}};
        currentSubs.forEach(sub => {{
            const uid = subUid(sub);
            if (!totals[uid]){{
                totals[uid] = {{ score: 0, max: 0, failed: 0 }};
            }}
            if (sub.effective_grade != null) totals[uid].score += sub.effective_grade;
            totals[uid].max += sub.points_possible;
            if (sub.grading_status === 'FAILED' && sub.effective_grade == null) totals[uid].failed++;
        }});
    return totals;
    }}

    function updateGroupHeader(uid, t) {{
        const td = headerNodes[uid] && headerNodes[uid].firstElementChild;
        if (!td) return;
        td.textContent = '';
        const chev = document.createElement('span');
        chev.className = 'chevron';
        chev.textContent = '\u25be';
        td.appendChild(chev);
        td.appendChild(document.createTextNode(
            ' Student ' + uid + '  \u2014  ' + t.score.toFixed(1) + ' / ' + t.max.toFixed(1) + ' points' +
            (t.failed ? '  \u26a0 ' + t.failed + ' failed' : '')));
        }}

    function updateStats() {{
        const totals = computeTotals();
        const uids = Object.keys(totals);
        const questionPoints = {{}};
        currentSubs.forEach(s => {{ questionPoints[s.question_id] = s.points_possible; }});
        const maxPoints = Object.values(questionPoints).reduce((a, b) => a + b, 0);

        let percentSum = 0, counted = 0;
        uids.forEach(uid => {{
            const t = totals[uid];
            if (t.max > 0) {{ percentSum += t.score / t.max * 100; counted++; }}
        }});

        document.getElementById('stat-students').textContent = uids.length;
        document.getElementById('stat-questions').textContent = Object.keys(questionPoints).length;
        document.getElementById('stat-avg').textContent =
            counted > 0 ? (percentSum / counted).toFixed(1) + '%' : '\u2014';
        document.getElementById('stat-max').textContent =
            maxPoints > 0 ? maxPoints.toFixed(1) : '\u2014';

        const graded = currentSubs.filter(s => s.effective_grade != null).length;
        document.getElementById('results-summary').textContent =
            graded + ' of ' + currentSubs.length + ' answers graded.';

        uids.forEach(uid => updateGroupHeader(uid, totals[uid]));
    }}

    function toggleGroup(uid, trigger) {{
        const nowCollapsed = collapsedGroups.has(uid);
        if (nowCollapsed) {{
            collapsedGroups.delete(uid); 
            }}
        else {{
            collapsedGroups.add(uid);
            }}
        applyView();

        if (trigger){{
            trigger.focus();
        }}
    }}

    // Fetch all submissions for the current job and render them grouped by
    // student. Computes summary stats (student count, question count, average
    // percentage, max points) and populates the results table with one
    // student-header row followed by one row per question.
    async function showResults() {{
      document.getElementById('btn-passback').disabled = false;
      document.getElementById('passback-status').classList.add('hidden');
      document.getElementById('prompt-display').classList.add('hidden');
      document.getElementById('btn-toggle-prompt').textContent = 'Show prompt used';

      const [subsResp, jobResp] = await Promise.all([
      fetch(BASE_URL + '/jobs/' + currentJobId + '/submissions', {{
        headers: authHeaders(),
      }}),
      fetch(BASE_URL + '/jobs/' + currentJobId, {{
        headers: authHeaders() 
      }}),
      ]);

      if (!subsResp.ok) return;
      const subs = await subsResp.json();

      currentSubs = subs;
      
      currentPrompt = '';

      if (jobResp.ok) {{
        const job = await jobResp.json();
        currentPrompt = job.effective_prompt || '';
      }}
      document.getElementById('btn-toggle-prompt').classList.toggle('hidden', !currentPrompt);
      const groups = {{}};
      const order = [];
      subs.forEach(sub => {{
        const uid = subUid(sub);
        if (!groups[uid]) {{
          groups[uid] = [];
          order.push(uid);
        }}
        groups[uid].push(sub);
      }});

      order.forEach(uid => groups[uid].sort(compareQuestions));
      currentGroups = groups;
      groupOrder = order;

      headerNodes = {{}};
      rowNodes = {{}};

      lastReviewRefresh = Date.now();
      
      const totals = computeTotals();

      order.forEach(uid => {{
        const studentSubs = groups[uid];
        const headerRow = document.createElement('tr');
        headerRow.classList.add('student-header');
        headerRow.dataset.uid = uid;
        headerRow.setAttribute('tabindex', 0)
        headerRow.setAttribute('role','button')
        headerRow.addEventListener('click', () => toggleGroup(uid, headerRow));
        headerRow.addEventListener('keydown', e => {{
        if (e.key === 'Enter' || e.key === ' ') {{ 
            e.preventDefault();
            toggleGroup(uid, headerRow);
            }}
        }});
        const studentTotals = totals[uid]
        const headerTd = document.createElement('td');
        headerTd.colSpan = 5;
        headerRow.appendChild(headerTd);
        headerNodes[uid] = headerRow;
        updateGroupHeader(uid, studentTotals);

        studentSubs.forEach(sub => {{
          const tr = document.createElement('tr');
          tr.dataset.submissionId = sub.submission_id;
          tr.classList.add('student-row');
          tr.dataset.uid = uid;
          
          if (sub.grading_status === 'FAILED') {{
            tr.classList.add('row-failed');
          }}
          
        const tdQA = createEl('td', 'qa-cell');
        tdQA.appendChild(createEl('div', 'review-badge hidden', 'Reviewed'));
        tdQA.appendChild(createEl('div', 'student-tag', 'Student ' + uid));
        tdQA.appendChild(createEl('div', 'qa-name', stripHtml(sub.question_name) || ('Q' + sub.question_id)));
        tdQA.appendChild(createEl('div', 'qa-question', stripHtml(sub.question_text) || '\u2014'));
        tdQA.appendChild(createEl('hr', 'qa-divider'));
        tdQA.appendChild(createEl('div', 'qa-label', 'Student Answer'));
        tdQA.appendChild(createEl('div', 'qa-answer', stripHtml(sub.student_answer)));
        tr.appendChild(tdQA);

        const tdCG = createEl('td', 'cg-cell');
        
        const hasGradeOverride = sub.instructor_grade != null;
        const confDiv = createEl('div', 'conf-line');
        confDiv.id = 'confidence-cell-' + sub.submission_id;
        confDiv.classList.toggle('hidden', hasGradeOverride);
        const band = confidenceBand(sub.ai_confidence);
        if (band) {{
        confDiv.appendChild(createEl('span', 'conf-badge conf-' + band,
            band.charAt(0).toUpperCase() + band.slice(1) + ' (' + sub.ai_confidence + ')'));
        }} else {{
        confDiv.textContent = '\u2014';
        }}

        const tdG = createEl('div', 'grade-line');
        tdG.id = 'grade-cell-' + sub.submission_id;

        const hasFeedbackOverride = sub.instructor_feedback != null && sub.instructor_feedback !== '';
        const isOverridden = hasGradeOverride || hasFeedbackOverride;
        tdG.textContent = sub.effective_grade != null ? sub.effective_grade : '\u2014';

        if (hasGradeOverride) {{
        tdG.appendChild(createEl('span', 'badge-override', 'edited'));
        }}

        tdCG.append(tdG, confDiv);
        tr.appendChild(tdCG);

          if (sub.grading_status === 'FAILED' && !isOverridden) {{
              const errBadge = document.createElement('span');
              errBadge.className = 'badge-override';
              errBadge.style.background = '#f8d7da';
              errBadge.style.color = '#721c24';
              errBadge.textContent = 'failed';
              errBadge.title = sub.grading_error || 'Grading failed';
              tdG.appendChild(errBadge);
          }}

          const tdM = document.createElement('td');
          tdM.textContent = sub.points_possible;
          tr.appendChild(tdM);

          const tdF = document.createElement('td');
          tdF.id = 'feedback-cell-' + sub.submission_id;
          tdF.textContent = stripHtml(sub.effective_feedback) || '\u2014';
          if (hasFeedbackOverride) {{
              const feedbackBadge = document.createElement('span');
              feedbackBadge.className = 'badge-override';
              feedbackBadge.textContent = 'edited';
              tdF.appendChild(feedbackBadge);
          }}
          tr.appendChild(tdF);

          const tdO = document.createElement('td');
          tdO.innerHTML = `
          <div class="override-form">
          <input type="number" id="input-grade-${{sub.submission_id}}"
                 placeholder="Grade" min="0" max="${{sub.points_possible}}"
                 step="0.5" value="${{sub.instructor_grade != null ? sub.instructor_grade : ''}}">
          <textarea id="input-feedback-${{sub.submission_id}}"
                    placeholder="Feedback" rows="2"></textarea>
          <div class="btn-row">
          <button class="btn-save" onclick="saveOverride('${{currentJobId}}', '${{sub.submission_id}}', ${{sub.points_possible}})">Save</button>
          ${{isOverridden && sub.grading_status !== 'FAILED' ? `<button class="btn-revert" onclick="revertOverride('${{currentJobId}}', '${{sub.submission_id}}')">Revert</button>` : ''}}
        </div>
        <div id="override-msg-${{sub.submission_id}}" class="status"></div>
        ${{isOverridden ? `<div class="override-info" style="font-size:0.8rem; color:#666; margin-top:4px;">Last override by user ${{sub.overridden_by || 'unknown'}}</div>` : ''}}
        </div>
        `;
        tdO.querySelector('textarea').value = sub.instructor_feedback ?? '';
        tdO.appendChild(createEl('div', 'review-box'));

        tr.appendChild(tdO);
        rowNodes[sub.submission_id] = tr;
        renderReview(sub);
        }});
      }});

      sortDir = null;
      document.getElementById('sort-select').value = '';
      clearFilters(); 

      const retryBtn = document.getElementById('btn-retry-failed');
      retryBtn.style.display = currentJobStatus === 'COMPLETED_WITH_ERRORS' ? 'inline-block' : 'none';

      updateStats();
      document.getElementById('section-results').classList.remove('hidden');
      setupColumnResizing();
    }}

    // Load all past grading jobs for this course and render them in the
    // history table, sorted newest-first. Only COMPLETED jobs get a
    // "View Results" button.
    async function loadPastJobs() {{
	  if (!IS_AUTHORIZED) return;
      const tbody = document.getElementById('history-tbody');
      const emptyMsg = document.getElementById('history-empty');
      const errorEl = document.getElementById('history-error');
      tbody.innerHTML = '';
      emptyMsg.classList.add('hidden');
      errorEl.classList.add('hidden');

      try {{
        const resp = await fetch(BASE_URL + '/jobs', {{ headers: authHeaders() }});
        if (!resp.ok) {{
          showError('history-error', await getErrorMessage(resp));
          return;
        }}
        const jobs = await resp.json();
        if (jobs.length === 0) {{
          emptyMsg.classList.remove('hidden');
          return;
        }}
        // Sort newest-first so the most recently graded jobs appear at the top.
        jobs.sort((a, b) => {{
          const da = new Date(a.created_at).getTime();
          const db = new Date(b.created_at).getTime();
          return db - da;
        }});
        jobs.forEach(job => {{
          const tr = document.createElement('tr');

          const tdName = document.createElement('td');
          tdName.textContent = job.job_name;
          tr.appendChild(tdName);

          const tdDate = document.createElement('td');
          tdDate.textContent = new Date(job.created_at).toLocaleDateString();
          tr.appendChild(tdDate);

          const tdSubs = document.createElement('td');
          tdSubs.textContent = job.total_submissions;
          tr.appendChild(tdSubs);

          const tdStatus = document.createElement('td');
          const badge = document.createElement('span');
          badge.classList.add('badge');
          const statusClass = {{
            'COMPLETED': 'badge-done',
            'COMPLETED_WITH_ERRORS': 'badge-partial',
            'FAILED': 'badge-failed',
            'PROCESSING': 'badge-processing',
            'PENDING': 'badge-pending',
            'CANCELLED': 'badge-cancelled',
          }}[job.status] || 'badge-pending';
          badge.classList.add(statusClass);
          badge.textContent = job.status;
          tdStatus.appendChild(badge);
          tr.appendChild(tdStatus);

          
          const tdAction = document.createElement('td');
          if (job.status === 'COMPLETED' || job.status === 'COMPLETED_WITH_ERRORS') {{
            const btn = document.createElement('button');
            btn.textContent = 'View Results';
            btn.classList.add('btn-small');
            btn.addEventListener('click', () => viewJobResults(job.job_id, job.job_name, job.status));
            tdAction.appendChild(btn);
          }}
          tr.appendChild(tdAction);

          tbody.appendChild(tr);
        }});
      }} catch (e) {{
        showError('history-error', 'Could not load past jobs. Please try again.');
      }}
    }}

    // Open a past job's results in the Grade tab. Hides the quiz selector
    // and grading-progress sections, surfaces the "Back to Past Jobs" link,
    // and reuses showResults() to render the table.
    async function viewJobResults(jobId, jobName, status) {{
        collapsedGroups.clear();	  
      currentJobId = jobId;
      currentJobStatus = status;
      cameFromHistory = true;

      document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
      document.querySelectorAll('.tab-content').forEach(c => c.classList.remove('active'));
      document.getElementById('tab-btn-grade').classList.add('active');
      document.getElementById('tab-grade').classList.add('active');

      setStep(3);
      document.getElementById('section-quiz').classList.add('hidden');
      document.getElementById('section-grading').classList.add('hidden');
      document.getElementById('results-title').textContent = jobName;
      document.getElementById('btn-back-history').classList.remove('hidden');
      await showResults();
    }}
document.getElementById('btn-cancel-grading').addEventListener('click', async () => {{
  if (!currentJobId) return;

  document.getElementById('btn-cancel-grading').disabled = true;
  document.getElementById('grading-status').textContent = 'Cancelling...';

  try {{
    const resp = await fetch(BASE_URL + '/jobs/' + currentJobId + '/cancel', {{
      method: 'POST',
      headers: authHeaders(),
    }});
    if (!resp.ok) {{
      document.getElementById('grading-status').textContent = await getErrorMessage(resp);
      document.getElementById('btn-cancel-grading').disabled = false;
    }}
    // If successful, do nothing — the poller sees CANCELLED and resets the UI
  }} catch (e) {{
    document.getElementById('grading-status').textContent = 'Failed to cancel. Please try again.';
    document.getElementById('btn-cancel-grading').disabled = false;
  }}
}});
    function backToHistory() {{
      // Reset the Grade tab so a future visit starts fresh, then switch back
      // to the Past Jobs list view.
      resetGradeTab();
      switchTab('history');
    }}

    // Send the current job's AI grades back to Canvas. The server picks the
    // right passback path (REST per-question PUT for quizzes, AGS score
    // submission otherwise) based on whether the job has a quiz_id.
    async function pushGrades() {{
      document.getElementById('btn-passback').disabled = true;
      document.getElementById('passback-status').classList.remove('hidden');
      document.getElementById('passback-status').textContent = 'Pushing grades to Canvas...';

      try {{
        const resp = await fetch(BASE_URL + '/lti/passback/' + currentJobId, {{
          method: 'POST',
          headers: authHeaders(),
          body: JSON.stringify({{ launch_id: LAUNCH_ID }}),
        }});
        if (!resp.ok) {{
          document.getElementById('passback-status').textContent = await getErrorMessage(resp);
          document.getElementById('btn-passback').disabled = false;
          return;
        }}
        const result = await resp.json();
        document.getElementById('passback-status').textContent =
          'Done! ' + result.submitted + ' grades submitted to Canvas.' +
          (result.errors.length ? ' Errors: ' + result.errors.join(', ') : '');
      }} catch (e) {{
        document.getElementById('passback-status').textContent =
          'Could not connect to the server. Please try again.';
        document.getElementById('btn-passback').disabled = false;
      }}
    }}

      async function retryFailed() {{
        document.getElementById('btn-retry-failed').disabled = true;
        document.getElementById('grading-status').textContent = 'Retrying failed submissions...';
        document.getElementById('section-results').classList.add('hidden');
        document.getElementById('section-grading').classList.remove('hidden');
        try {{
            const resp = await fetch(BASE_URL + '/jobs/' + currentJobId + '/retry-failed', {{
            method: 'POST',
            headers: authHeaders(),
            }});
            if (!resp.ok) {{
            document.getElementById('grading-status').textContent = await getErrorMessage(resp);
            document.getElementById('btn-retry-failed').disabled = false;
            document.getElementById('section-results').classList.remove('hidden');
            document.getElementById('section-grading').classList.add('hidden');
            return;
            }}
            pollJobStatus();
        }} catch (e) {{
            document.getElementById('grading-status').textContent = 'Could not connect. Please try again.';
            document.getElementById('btn-retry-failed').disabled = false;
            document.getElementById('section-results').classList.remove('hidden');
            document.getElementById('section-grading').classList.add('hidden');
        }}
        }}
	if (!IS_AUTHORIZED) {{
		document.getElementById('tab-btn-grade').style.display = 'none';
		document.getElementById('tab-grade').innerHTML = '<div class="card"><p>You do not have permission to access this tool.</p></div>';
	}}
    
    async function saveOverride(jobId, submissionId, pointsPossible) {{
        const gradeInput = document.getElementById('input-grade-' + submissionId);
        const feedbackInput = document.getElementById('input-feedback-' + submissionId);
        const msgEl = document.getElementById('override-msg-' + submissionId);

        const grade = gradeInput.value !== '' ? parseFloat(gradeInput.value) : null;
        const feedback = feedbackInput.value.trim() || null;

        if (grade === null && feedback === null) {{
            msgEl.textContent = 'Enter a grade or feedback to save.';
            msgEl.style.color = '#cc0000';
            return;
        }}

        if (grade !== null && (isNaN(grade) || grade < 0 || grade > pointsPossible)) {{
            msgEl.textContent = 'Grade must be a valid number between 0 and ' + pointsPossible + '.';
            msgEl.style.color = '#cc0000';
            return;
        }}

        msgEl.textContent = 'Saving...';
        msgEl.style.color = '#555';

        try {{
            const body = {{}};
            if (grade !== null) body.grade = grade;
            if (feedback !== null) body.feedback = feedback;

            const resp = await fetch(BASE_URL + '/jobs/' + jobId + '/submissions/' + submissionId, {{
            method: 'PATCH',
            headers: authHeaders(),
            body: JSON.stringify(body),
            }});

            if (!resp.ok) {{
            msgEl.textContent = await getErrorMessage(resp);
            msgEl.style.color = '#cc0000';
            return;
            }}

            const updated = await resp.json();
            syncSubmission(submissionId, updated);
            updateStats();
            msgEl.textContent = 'Saved.';
            msgEl.style.color = '#006600';

            const gradeCell = document.getElementById('grade-cell-' + submissionId);
            gradeCell.textContent = updated.effective_grade != null ? updated.effective_grade : '\u2014';
            if (updated.instructor_grade != null) {{
            const badge = document.createElement('span');
            badge.className = 'badge-override';
            badge.textContent = 'edited';
            gradeCell.appendChild(badge);
            }}
            document.getElementById('confidence-cell-' + submissionId)
            .classList.toggle('hidden', updated.instructor_grade != null);
    
            const feedbackCell = document.getElementById('feedback-cell-' + submissionId);
            feedbackCell.textContent = stripHtml(updated.effective_feedback) || '\u2014';
            if (updated.instructor_feedback != null && updated.instructor_feedback !== '') {{
                const feedbackBadge = document.createElement('span');
                feedbackBadge.className = 'badge-override';
                feedbackBadge.textContent = 'edited';
                feedbackCell.appendChild(feedbackBadge);
            }}

            const overrideForm = gradeInput.closest('.override-form');
            const btnRow = overrideForm.querySelector('.btn-row');
            if (updated.grading_status !== 'FAILED' && !btnRow.querySelector('.btn-revert')) {{
                const revertBtn = document.createElement('button');
                revertBtn.className = 'btn-revert';
                revertBtn.textContent = 'Revert';
                revertBtn.onclick = () => revertOverride(jobId, submissionId);
                btnRow.appendChild(revertBtn);
            }}


            let overrideInfo = overrideForm.querySelector('.override-info');
            if (!overrideInfo) {{
                overrideInfo = document.createElement('div');
                overrideInfo.className = 'override-info';
                overrideInfo.style.cssText = 'font-size:0.8rem; color:#666; margin-top:4px;';
                overrideForm.appendChild(overrideInfo);
            }}
            overrideInfo.textContent = 'Last override by user ' + (updated.overridden_by || 'unknown');

        }} catch (e) {{
            msgEl.textContent = 'Could not connect. Please try again.';
            msgEl.style.color = '#cc0000';
        }}
        
        applyView()
    }}

    async function revertOverride(jobId, submissionId){{
        if (!confirm('Are you sure you want to revert this override? The AI grade and feedback will be restored.')) {{
            return;
        }}
        const msgEl = document.getElementById('override-msg-' + submissionId);
        msgEl.textContent = 'Reverting...';
        msgEl.style.color = '#555';

        try {{
            const resp = await fetch(BASE_URL + '/jobs/' + jobId + '/submissions/' + submissionId, {{
            method: 'PATCH',
            headers: authHeaders(),
            body: JSON.stringify({{ revert: true }}),
            }});

            if (!resp.ok) {{
            msgEl.textContent = await getErrorMessage(resp);
            msgEl.style.color = '#cc0000';
            return;
            }}

            const updated = await resp.json();
            updated.instructor_grade = null;
            updated.instructor_feedback = null;
            updated.overridden_by = null;
            updated.overridden_at = null;
            syncSubmission(submissionId, updated);
            updateStats();
            msgEl.textContent = 'Reverted to AI grade.';
            msgEl.style.color = '#006600';
            
            const gradeCell = document.getElementById('grade-cell-' + submissionId);
            gradeCell.textContent = updated.effective_grade != null ? updated.effective_grade : '\u2014';
            
            document.getElementById('confidence-cell-' + submissionId).classList.remove('hidden');
            document.getElementById('feedback-cell-' + submissionId).textContent =
            stripHtml(updated.effective_feedback) || '\u2014';

            document.getElementById('input-grade-' + submissionId).value = '';
            document.getElementById('input-feedback-' + submissionId).value = '';
            
            const gradeInput = document.getElementById('input-grade-' + submissionId);
            const overrideForm = gradeInput.closest('.override-form');
            const revertBtn = overrideForm.querySelector('.btn-revert');
            if (revertBtn) revertBtn.remove();
            const overrideInfo = overrideForm.querySelector('.override-info');
            if (overrideInfo) overrideInfo.remove();

        }} catch (e) {{
            msgEl.textContent = 'Could not connect. Please try again.';
            msgEl.style.color = '#cc0000';
        }}

        applyView()
    }}


    // Column widths are maintained while the current page is open.
    let resultsColumnWidths = [360, 180, 80, 320, 260];
    const resultsColumnMinWidths = [280, 130, 60, 180, 180];
    const MAX_TABLE_WIDTH = 1600;
    let columnResizingInitialized = false;
    function setupColumnResizing() {{
        const table = document.getElementById('results-table');
        const container = document.querySelector('.results-table-container');
        const colgroup = document.getElementById('results-colgroup');
        const headers = table.querySelectorAll('thead th');
        const columns = colgroup.querySelectorAll('col');

        if (columnResizingInitialized) return;

        columnResizingInitialized = true;

        function updateColumnWidths() {{
            resultsColumnWidths.forEach((width, index) => {{
                columns[index].style.width = width + 'px';
            }});

            const totalWidth = resultsColumnWidths.reduce(
                (sum, width) => sum + width, 0
            );

            table.style.width = Math.min(totalWidth, MAX_TABLE_WIDTH) + 'px';
        }}

        headers.forEach((header, index) => {{
            const handle = document.createElement('div');
            handle.className = 'column-resizer';
            handle.title = 'Drag to resize column';
            handle.setAttribute('aria-hidden', 'true');

            header.appendChild(handle);

            handle.addEventListener('pointerdown', (e) => {{
                e.preventDefault();
                e.stopPropagation();

                const startX = e.clientX;
                const startWidth = resultsColumnWidths[index];

                handle.classList.add('dragging');

                function onPointerMove(e) {{
                    const delta = e.clientX - startX;

                    const otherColumnsWidth = resultsColumnWidths.reduce(
                        (sum, width, i) => i === index ? sum : sum + width,
                        0
                    );

                    const maxWidth = MAX_TABLE_WIDTH - otherColumnsWidth;

                    resultsColumnWidths[index] = Math.max(
                        resultsColumnMinWidths[index],
                        Math.min(startWidth + delta, maxWidth)
                    );

                    updateColumnWidths();
                }}

                function onPointerUp() {{
                    handle.classList.remove('dragging');

                    document.removeEventListener(
                        'pointermove', onPointerMove
                    );

                    document.removeEventListener(
                        'pointerup', onPointerUp
                    );
                }};

                document.addEventListener('pointermove', onPointerMove);
                document.addEventListener('pointerup', onPointerUp);
            }});
        }});

        updateColumnWidths();
    }}

    function isReviewed(sub) {{ return sub.reviewed_by != null; }}

    function matchesReviewFilter(sub) {{
        if (filterState.review === 'all') return true;
        return (filterState.review === 'reviewed') === isReviewed(sub);
    }}

    function renderReview(sub) {{
        const row = rowNodes[sub.submission_id];
        const box = row && row.querySelector('.review-box');
        if (!box) return;
        row.querySelector('.review-badge').classList.toggle('hidden', !isReviewed(sub));
        box.textContent = '';
        const label = createEl('label');
        const checkbox = createEl('input');
        checkbox.type = 'checkbox';
        checkbox.checked = isReviewed(sub);
        checkbox.addEventListener('change', () => setReview(sub, checkbox));
        label.append(checkbox, ' Reviewed');
        box.appendChild(label);
        if (isReviewed(sub)) {{
            box.appendChild(createEl('div', 'status',
            'by ' + (sub.reviewed_by_name || sub.reviewed_by) + ', ' +
            new Date(sub.reviewed_at).toLocaleString()));
        }}
        box.appendChild(createEl('div', 'error review-msg'));
    }}

    async function setReview(sub, checkbox) {{
        const row = rowNodes[sub.submission_id];
        let error = '';
        checkbox.disabled = true;
        try {{
            const resp = await fetch(
            BASE_URL + '/jobs/' + currentJobId + '/submissions/' + sub.submission_id + '/review',
            {{ method: checkbox.checked ? 'POST' : 'DELETE', headers: authHeaders() }});
            if (resp.ok) {{
            Object.assign(sub, await resp.json());
            }} else {{
            error = await getErrorMessage(resp);
            if (resp.status === 409) await refreshReviewState(true);
            }}
        }} catch (e) {{
            error = 'Could not connect. Please try again.';
        }}
        renderReview(sub);
        row.querySelector('.review-msg').textContent = error;
        if (filterState.review !== 'all') applyView();
    }}

    async function refreshReviewState(force) {{
        const jobId = currentJobId;
        if (!jobId || (!force && Date.now() - lastReviewRefresh < 15000)) return;
        lastReviewRefresh = Date.now();
        try {{
            const resp = await fetch(BASE_URL + '/jobs/' + jobId + '/submissions',
            {{ headers: authHeaders() }});
            if (!resp.ok || jobId !== currentJobId) return;
            (await resp.json()).forEach(f => {{
            const sub = currentSubs.find(s => s.submission_id === f.submission_id);
            if (!sub || sub.reviewed_by === f.reviewed_by) return;
            sub.reviewed_by = f.reviewed_by;
            sub.reviewed_by_name = f.reviewed_by_name;
            sub.reviewed_at = f.reviewed_at;
            renderReview(sub);
            }});
            if (filterState.review !== 'all') applyView();
        }} catch (e) {{}}
    }}

    document.addEventListener('visibilitychange', () => {{
      if (!document.hidden) refreshReviewState(false);
    }});

    function applyView() {{
        const tbody = document.getElementById('results-tbody');
        const table = document.getElementById('results-table');
        tbody.innerHTML = '';

        const flat = sortDir !== null || filterState.conf !== 'all' || filterState.override !== 'all' || filterState.review !== 'all';
        table.classList.toggle('flat-view', flat);
        let shown = 0, total = 0;

        if (!flat) {{
            groupOrder.forEach(uid => {{
                total += currentGroups[uid].length;
                const matches = currentGroups[uid].filter(matchesFilters);
                if (matches.length === 0) return;
                const collapsed = collapsedGroups.has(uid);
                headerNodes[uid].classList.toggle('collapsed', collapsed);
                headerNodes[uid].setAttribute('aria-expanded', String(!collapsed));
                tbody.appendChild(headerNodes[uid]);
                matches.forEach(sub => {{
                    const r = rowNodes[sub.submission_id];
                    r.classList.toggle('hidden', collapsed);
                    tbody.appendChild(r);
                }});
                shown += matches.length;
            }});
        }} else {{
            const all = [];
            groupOrder.forEach(uid => currentGroups[uid].forEach(sub => {{
                total++;
                if (matchesFilters(sub)) all.push(sub);
            }}));
            if(sortDir != null) {{
                all.sort((a, b) => {{
                    const ca = a.ai_confidence, cb = b.ai_confidence;
                    if (ca == null && cb == null) return 0;
                    if (ca == null) return 1;
                    if (cb == null) return -1;
                    return sortDir === 'asc' ? ca - cb : cb - ca;
                }});
            }}
            all.forEach(sub => {{
            const r = rowNodes[sub.submission_id];
            r.classList.remove('hidden');   
            tbody.appendChild(r);
            }});
            shown = all.length;
        }}

        if (shown === 0 && total > 0) {{
            const tr = document.createElement('tr');
            const td = document.createElement('td');
            td.colSpan = 5;
            td.textContent = 'No answers match the current filters.';
            tr.appendChild(td);
            tbody.appendChild(tr);
        }}
        document.getElementById('view-count').textContent =
            'Showing ' + shown + ' of ' + total + ' answers';
    }}

    async function sortConfidence(value){{
        sortDir = value || null;
        applyView();
    }}

  </script>
</body>
</html>"""
