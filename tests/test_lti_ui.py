"""Tests for the instructor UI renderer."""

import json
import re
import shutil
import subprocess

from src.lti.ui import render_instructor_ui
import pytest


def _render() -> str:
    return render_instructor_ui(
        launch_id="l1",
        session_token="tok",
        base_url="https://api.example.com",
        roles=["Instructor"],
    )


needs_node = pytest.mark.skipif(
    shutil.which("node") is None, reason="node not installed"
)

_HARNESS = r"""
const vm = require('vm');
const input = JSON.parse(require('fs').readFileSync(0, 'utf8'));
const els = {};
const noop = new Proxy(function () {}, {
  get: (t, p) => (p === Symbol.toPrimitive ? () => '' : noop),
  apply: () => noop,
  construct: () => noop,
  set: () => true,
});
function makeEl() {
  const store = {};
  return new Proxy(store, {
    get: (t, p) => (p in t ? t[p] : p === Symbol.toPrimitive ? () => '' : noop),
    set: (t, p, v) => { t[p] = v; return true; },
  });
}
const document = {
  getElementById: (id) => (els[id] = els[id] || makeEl()),
  querySelector: () => makeEl(),
  querySelectorAll: () => [],
  createElement: () => makeEl(),
  createTextNode: () => makeEl(),
  addEventListener: () => {},
};
const ctx = vm.createContext({ document, window: {}, console, DATA: input.data, __els: els });
vm.runInContext(input.script, ctx);
const out = vm.runInContext(input.expr, ctx);
process.stdout.write(JSON.stringify(out === undefined ? null : out));
"""


def _run_js(expr, data=None):
    """Load the rendered page's <script> in Node against a fake DOM, then evaluate expr."""
    script = re.search(r"<script>(.*)</script>", _render(), re.S).group(1)
    proc = subprocess.run(
        ["node", "-e", _HARNESS],
        input=json.dumps({"script": script, "data": data, "expr": expr}),
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert proc.returncode == 0, proc.stderr
    return json.loads(proc.stdout)


def _js_sub(uid, qid, grade, max_pts=10):
    return {
        "canvas_user_id": uid,
        "question_id": qid,
        "question_name": f"Q{qid}",
        "points_possible": max_pts,
        "effective_grade": grade,
        "grading_status": "GRADED",
    }


def _displayed_avg(subs):
    return _run_js(
        "(() => { currentSubs = DATA; updateStats(); return __els['stat-avg'].textContent; })()",
        subs,
    )


class TestRenderInstructorUI:
    def test_returns_html_string(self):
        html = render_instructor_ui(
            launch_id="launch-abc",
            session_token="test.jwt.token",
            base_url="https://test.example.com/dev",
        )
        assert isinstance(html, str)
        assert html.startswith("<!DOCTYPE html>")

    def test_includes_session_token_in_meta_tag(self):
        html = render_instructor_ui(
            launch_id="launch-abc",
            session_token="my.session.token",
            base_url="https://test.example.com/dev",
        )
        assert 'name="session-token"' in html
        assert "my.session.token" in html

    def test_includes_launch_id(self):
        html = render_instructor_ui(
            launch_id="my-launch-id-12345",
            session_token="tok",
            base_url="https://base.example.com",
        )
        assert "my-launch-id-12345" in html

    def test_includes_base_url(self):
        html = render_instructor_ui(
            launch_id="l1",
            session_token="tok",
            base_url="https://api.example.com/dev",
        )
        assert "https://api.example.com/dev" in html

    def test_includes_user_name(self):
        html = render_instructor_ui(
            launch_id="l1",
            session_token="tok",
            base_url="https://api.example.com",
            user_name="Test User",
            course_title="Intro to Forestry",
            roles=["Instructor"],
        )
        assert "Test User" in html
        assert "Intro to Forestry" in html
        assert "Instructor" in html

    def test_escapes_html_in_user_info(self):
        html = render_instructor_ui(
            launch_id="l1",
            session_token="tok",
            base_url="https://api.example.com",
            user_name="<img src=x onerror=alert(1)>",
            course_title="<b>Course</b>",
        )
        # Raw tags from user input must not appear unescaped
        assert "<img src=x onerror=alert(1)>" not in html
        assert "&lt;img" in html
        assert "&lt;b&gt;" in html

    def test_contains_js_api_calls(self):
        html = render_instructor_ui(
            launch_id="l1",
            session_token="tok",
            base_url="https://api.example.com",
        )
        assert "/lti/quizzes" in html
        assert "/lti/jobs" in html
        assert "/lti/passback/" in html

    def test_no_cdn_dependencies(self):
        html = render_instructor_ui(
            launch_id="l1",
            session_token="tok",
            base_url="https://api.example.com",
        )
        # Should not load any external scripts or stylesheets
        assert "cdn." not in html
        assert 'src="http' not in html
        assert 'href="http' not in html

    def test_default_roles_is_empty(self):
        # Should not raise when roles is None
        html = render_instructor_ui(
            launch_id="l1",
            session_token="tok",
            base_url="https://api.example.com",
        )
        assert html is not None


class TestConfidenceUI:
    @pytest.mark.parametrize(
        "cls", [".conf-badge", ".conf-low", ".conf-medium", ".conf-high"]
    )
    def test_confidence_badge_styles_present(self, cls):
        assert cls in _render()

    def test_confidence_column_header(self):
        assert "<th>Grade / AI Confidence</th>" in _render()

    def test_student_header_spans_all_five_columns(self):
        assert "headerTd.colSpan = 5" in _render()

    @pytest.mark.parametrize(
        "element_id",
        [
            "sort-select",
            "conf-filter",
            "conf-custom",
            "conf-op",
            "conf-value",
            "override-filter",
            "review-filter",
            "view-count",
        ],
    )
    def test_controls_present(self, element_id):
        assert f'id="{element_id}"' in _render()

    @pytest.mark.parametrize(
        "name",
        [
            "function applyView",
            "function matchesFilters",
            "function matchesConfidenceFilter",
            "function matchesOverrideFilter",
            "function isOverridden",
            "function clearFilters",
            "function syncSubmission",
            "function confidenceBand",
        ],
    )
    def test_functions_present(self, name):
        assert name in _render()

    def test_f_string_braces_render_as_single_braces(self):
        assert "let filterState = { conf: 'all'" in _render()

    def test_band_boundaries(self):
        html = _render()
        assert "c <= 50" in html
        assert "c <= 79" in html

    def test_filter_uses_confidence_band(self):
        assert "confidenceBand(c) === m" in _render()

    def test_empty_custom_input_is_null_not_zero(self):
        assert "raw === '' ? null" in _render()

    def test_view_controls_wrap(self):
        assert "flex-wrap: wrap" in _render()

    def test_override_column_css_targets_column_4(self):
        html = _render()
        assert "td:nth-child(4)" in html
        assert "td:nth-child(7)" not in html


@needs_node
class TestUiLogicInNode:
    """Runs the real rendered JS in Node with a fake DOM. No browser needed."""

    def test_script_loads_without_errors(self):
        # Catches syntax errors and f-string brace mistakes in the rendered JS.
        assert _run_js("1 + 1") == 2

    def test_avg_is_mean_of_per_student_percentages(self):
        subs = [
            _js_sub("A", 1, 8),
            _js_sub("A", 2, 6),  # A = 14/20 = 70%
            _js_sub("B", 1, 10),
            _js_sub("B", 2, 10),  # B = 20/20 = 100%
        ]
        assert _displayed_avg(subs) == "85.0%"

    def test_avg_after_grade_change(self):
        subs = [
            _js_sub("A", 1, 8),
            _js_sub("A", 2, 10),  # A = 90%
            _js_sub("B", 1, 10),
            _js_sub("B", 2, 10),
        ]
        assert _displayed_avg(subs) == "95.0%"

    def test_avg_counts_ungraded_answer_as_zero(self):
        # Pins CURRENT behaviour: a null grade adds 0 points but still adds to the max.
        # Change this expectation if ungraded answers should be excluded instead.
        subs = [
            _js_sub("A", 1, 8),
            _js_sub("A", 2, None),  # A = 8/20 = 40%
            _js_sub("B", 1, 10),
            _js_sub("B", 2, 10),
        ]
        assert _displayed_avg(subs) == "70.0%"

    @pytest.mark.parametrize(
        "qids, expected",
        [
            ([100, 9, 10], [9, 10, 100]),  # numeric ids, not string-sorted
            (
                ["q100", "q9", "q10"],
                ["q9", "q10", "q100"],
            ),  # falls back to question_name
        ],
    )
    def test_compare_questions_sorts_numerically(self, qids, expected):
        subs = [_js_sub("A", q, 5) for q in qids]
        got = _run_js(
            "DATA.slice().sort(compareQuestions).map(s => s.question_id)", subs
        )
        assert got == expected

    def test_confidence_and_grade_column_center_aligned(self):
        """Confidence and grade values should be centered in their column."""
        html = _render()

        assert ".cg-cell" in html
        assert "text-align: center;" in html

    def test_results_table_has_column_resizing_structure(self):
        """Results table should have a container and five resizable columns."""
        html = _render()

        assert 'class="results-table-container"' in html
        assert 'id="results-colgroup"' in html
        assert html.count("<col>") >= 5
        assert "function setupColumnResizing()" in html
        assert "className = 'column-resizer'" in html

    def test_column_resizing_initial_widths_and_minimums(self):
        """Each results column should have an initial and minimum width."""
        html = _render()

        assert "let resultsColumnWidths = [360, 180, 80, 320, 260]" in html
        assert "const resultsColumnMinWidths = [280, 130, 60, 180, 180]" in html
        assert "const MAX_TABLE_WIDTH = 1600" in html

    def test_column_resizing_uses_pointer_events(self):
        """Column resizing should support pointer-based dragging."""
        html = _render()

        assert "pointerdown" in html
        assert "pointermove" in html
        assert "pointerup" in html
        assert "handle.classList.add('dragging')" in html
        assert "handle.classList.remove('dragging')" in html

    def test_column_resizing_respects_minimum_and_maximum_widths(self):
        """Dragging should respect minimum column widths and maximum table width."""
        html = _render()

        assert "Math.max(" in html
        assert "resultsColumnMinWidths[index]" in html
        assert "Math.min(startWidth + delta, maxWidth)" in html
        assert "MAX_TABLE_WIDTH - otherColumnsWidth" in html

    def test_column_resizing_initialized_only_once(self):
        """Column resizing should not create duplicate event listeners."""
        html = _render()

        assert "let columnResizingInitialized = false" in html
        assert "if (columnResizingInitialized) return;" in html
        assert "columnResizingInitialized = true;" in html

    def test_results_table_has_column_separators(self):
        """Results table should have visible vertical separators between columns."""
        html = _render()

        assert "#results-table th," in html
        assert "#results-table td" in html
        assert "border-right: 1px solid #cbd5e1;" in html

    def test_filtered_view_hides_student_group_headers(self):
        """Applying filters should switch to a flat view without group headers."""
        html = _render()

        assert (
            "const flat = sortDir !== null || "
            "filterState.conf !== 'all' || "
            "filterState.override !== 'all' || "
            "filterState.review !== 'all';"
        ) in html

        assert "table.classList.toggle('flat-view', flat)" in html

        # Group headers are only appended in the non-flat view.
        assert "tbody.appendChild(headerNodes[uid])" in html

    def test_flat_view_displays_student_identifiers(self):
        """Student identifiers should be generated for submissions in flat view."""
        html = _render()

        assert "student-tag" in html
        assert "Student " in html
        assert "subUid" in html
        assert "flat-view .student-tag" in html

    def test_clearing_filters_restores_grouped_view(self):
        """Clearing filters should reset the controls and restore grouped view."""
        html = _render()

        assert "function clearFilters()" in html
        assert "document.getElementById('conf-filter').value = 'all'" in html
        assert "document.getElementById('override-filter').value = 'all'" in html
        assert "document.getElementById('conf-value').value = ''" in html
        assert "onFilterChange();" in html

        # With no active filters or sorting, the table returns to grouped view.
        assert "if (!flat) {" in html
        assert "groupOrder.forEach(uid =>" in html

    def test_group_headers_support_collapsing(self):
        """Student group headers should support mouse and keyboard interaction."""
        html = _render()

        assert "headerRow.setAttribute('tabindex', 0)" in html
        assert "headerRow.setAttribute('role','button')" in html
        assert "headerRow.addEventListener('click'" in html
        assert "headerRow.addEventListener('keydown'" in html
        assert "e.key === 'Enter' || e.key === ' '" in html

    def test_results_table_initializes_resizing_after_rendering(self):
        """Column resizing should be initialized after results are rendered."""
        html = _render()

        assert "setupColumnResizing();" in html
        assert html.index("setupColumnResizing();") > html.index(
            "async function showResults()"
        )
