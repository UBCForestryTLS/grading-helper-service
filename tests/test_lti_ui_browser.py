"""Browser tests for the instructor UI. Run the real rendered JS against a mocked backend."""

import json

import pytest

from playwright.sync_api import Page, expect

from src.lti.ui import render_instructor_ui

BASE = "http://test.local"


def _sub(sid, uid, qid, grade, max_pts=10, **extra):
    d = {
        "submission_id": sid,
        "canvas_user_id": uid,
        "question_id": qid,
        "question_name": f"Q{qid}",
        "question_text": "text",
        "student_answer": "ans",
        "points_possible": max_pts,
        "effective_grade": grade,
        "instructor_grade": None,
        "instructor_feedback": None,
        "effective_feedback": "ok",
        "grading_status": "GRADED",
        "overridden_by": None,
    }
    d.update(extra)
    return d


@pytest.fixture
def app(page: Page):
    subs = {
        s["submission_id"]: s
        for s in [
            _sub("a1", "A", "q1", 8),
            _sub("a2", "A", "q2", 6),  # A = 14/20 = 70%
            _sub("b1", "B", "q1", 10),
            _sub("b2", "B", "q2", 10),  # B = 20/20 = 100%
        ]
    }
    originals = {k: v["effective_grade"] for k, v in subs.items()}
    html = render_instructor_ui(
        launch_id="L1",
        session_token="tok",
        base_url=BASE,
        user_name="T",
        course_title="C",
        roles=["Instructor"],
    )

    def handle(route):
        req = route.request
        path = req.url.replace(BASE, "")
        if path == "/":
            return route.fulfill(status=200, content_type="text/html", body=html)
        if path == "/jobs/job1":
            return route.fulfill(json={"status": "COMPLETED", "effective_prompt": "p"})
        if path == "/jobs/job1/submissions":
            return route.fulfill(json=list(subs.values()))
        if path.startswith("/jobs/job1/submissions/") and req.method == "PATCH":
            sid = path.rsplit("/", 1)[1]
            body = json.loads(req.post_data)
            s = subs[sid]
            if body.get("revert"):
                s["instructor_grade"] = None
                s["effective_grade"] = originals[sid]
            elif "grade" in body:
                s["instructor_grade"] = body["grade"]
                s["effective_grade"] = body["grade"]
            return route.fulfill(json=s)
        return route.fulfill(status=404, json={"detail": "not mocked: " + path})

    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.route(f"{BASE}/**", handle)
    page.on("dialog", lambda d: d.accept())
    page.goto(BASE + "/")
    page.evaluate("viewJobResults('job1', 'Job 1', 'COMPLETED')")
    expect(page.locator("#stat-avg")).to_have_text("85.0%")
    page.js_errors = errors
    return page


def override(page, sid, grade):
    page.fill(f"#input-grade-{sid}", str(grade))
    page.click(f'tr[data-submission-id="{sid}"] .btn-save')


def header(page, uid):
    return page.locator(f'tr.student-header[data-uid="{uid}"]')


def rows(page, uid):
    return page.locator(f'tr.student-row[data-uid="{uid}"]')


def test_page_loads_without_js_errors(app):
    assert app.js_errors == []


def test_avg_updates_after_override(app):
    override(app, "a2", 10)  # A: 18/20 = 90%, B: 100% -> 95%
    expect(app.locator("#stat-avg")).to_have_text("95.0%")
    expect(header(app, "A")).to_contain_text("18.0 / 20.0 points")


def test_avg_returns_after_revert(app):
    override(app, "a2", 10)
    expect(app.locator("#stat-avg")).to_have_text("95.0%")
    app.click('tr[data-submission-id="a2"] .btn-revert')
    expect(app.locator("#stat-avg")).to_have_text("85.0%")
    expect(header(app, "A")).to_contain_text("14.0 / 20.0 points")


def test_groups_start_expanded(app):
    expect(rows(app, "A")).to_have_count(2)
    for r in rows(app, "A").all():
        expect(r).to_be_visible()


def test_click_header_collapses_only_that_group(app):
    header(app, "A").click()
    for r in rows(app, "A").all():
        expect(r).to_be_hidden()
    for r in rows(app, "B").all():
        expect(r).to_be_visible()
    header(app, "A").click()
    for r in rows(app, "A").all():
        expect(r).to_be_visible()


def test_collapse_keeps_typed_text(app):
    app.fill("#input-feedback-a1", "half-written note")
    header(app, "A").click()
    header(app, "A").click()
    expect(app.locator("#input-feedback-a1")).to_have_value("half-written note")


def test_override_elsewhere_keeps_group_collapsed(app):
    header(app, "A").click()
    override(app, "b1", 5)  # B = 15/20 = 75%, A = 70% -> 72.5%
    expect(app.locator("#stat-avg")).to_have_text("72.5%")
    for r in rows(app, "A").all():
        expect(r).to_be_hidden()


def test_keyboard_toggle_restores_focus(app):
    header(app, "A").focus()

    app.keyboard.press("Enter")
    expect(header(app, "A")).to_be_focused()
    for r in rows(app, "A").all():
        expect(r).to_be_hidden()

    app.keyboard.press("Space")
    expect(header(app, "A")).to_be_focused()
    for r in rows(app, "A").all():
        expect(r).to_be_visible()


def _load_job(page: Page, sub_list):
    """Serve a custom submission list for job1 and open its results."""
    html = render_instructor_ui(
        launch_id="L1",
        session_token="tok",
        base_url=BASE,
        user_name="T",
        course_title="C",
        roles=["Instructor"],
    )
    subs = {s["submission_id"]: s for s in sub_list}
    originals = {k: v["effective_grade"] for k, v in subs.items()}

    def handle(route):
        req = route.request
        path = req.url.replace(BASE, "")
        if path == "/":
            return route.fulfill(status=200, content_type="text/html", body=html)
        if path == "/jobs/job1":
            return route.fulfill(json={"status": "COMPLETED", "effective_prompt": "p"})
        if path == "/jobs/job1/submissions":
            return route.fulfill(json=sub_list)
        if path.startswith("/jobs/job1/submissions/") and req.method == "PATCH":
            sid = path.rsplit("/", 1)[1]
            body = json.loads(req.post_data)
            s = subs[sid]
            if body.get("revert"):
                s["instructor_grade"] = None
                s["effective_grade"] = originals[sid]
            elif "grade" in body:
                s["instructor_grade"] = body["grade"]
                s["effective_grade"] = body["grade"]
            return route.fulfill(json=s)
        return route.fulfill(status=404, json={"detail": "not mocked: " + path})

    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("dialog", lambda d: d.accept())
    page.route(f"{BASE}/**", handle)
    page.goto(BASE + "/")
    page.evaluate("viewJobResults('job1', 'Job 1', 'COMPLETED')")
    expect(page.locator("tr.student-row").first).to_be_visible()
    page.js_errors = errors
    return page


@pytest.mark.parametrize(
    "qids, expected",
    [
        # Numeric ids: 9 / 10 / 100 also catches string sorting ("10" < "100" < "9").
        ([100, 9, 10], ["9", "10", "100"]),
        # Non-numeric ids (like your fixture's "q1"): falls back to question_name,
        # numerically ("Q9" < "Q10" < "Q100").
        (["q100", "q9", "q10"], ["9", "10", "100"]),
    ],
)
def test_questions_sorted_ascending_within_each_student(page, qids, expected):
    subs = []
    for uid in ("A", "B"):
        for qid in qids:
            subs.append(_sub(f"{uid}-{qid}", uid, qid, 5))
    _load_job(page, subs)

    for uid in ("A", "B"):
        ids = rows(page, uid).evaluate_all("rs => rs.map(r => r.dataset.submissionId)")
        got = [i.split("-", 1)[1].lstrip("q") for i in ids]
        assert got == expected, f"student {uid}: {ids}"


SORT = "#sort-select"
CONF = "#conf-filter"
OP = "#conf-op"
VALUE = "#conf-value"
OVERRIDE = "#override-filter"
COUNT = "#view-count"
ALL_IDS = ["a1", "a2", "b1", "b2", "c1", "c2", "c3", "c4"]


def _conf_subs():
    """8 answers. Confidence sits on the band boundaries (50/51, 79/80); b2 has none.
    a1 is overridden by grade, b1 by feedback only (isOverridden counts both).
    Totals: A 14/20=70%, B 20/20=100%, C 20/40=50% -> avg 73.3%"""
    return [
        _sub(
            "a1", "A", "q1", 8, ai_confidence=30, instructor_grade=8, overridden_by="T"
        ),
        _sub("a2", "A", "q2", 6, ai_confidence=60),
        _sub("b1", "B", "q1", 10, ai_confidence=90, instructor_feedback="note"),
        _sub("b2", "B", "q2", 10, ai_confidence=None),
        _sub("c1", "C", "q1", 5, ai_confidence=50),
        _sub("c2", "C", "q2", 5, ai_confidence=51),
        _sub("c3", "C", "q3", 5, ai_confidence=79),
        _sub("c4", "C", "q4", 5, ai_confidence=80),
    ]


@pytest.fixture
def conf_app(page: Page):
    _load_job(page, _conf_subs())
    return page


def assert_row_order(page, ids):
    """Auto-waiting check of the rendered answer rows, in DOM order."""
    r = page.locator("#results-tbody tr[data-submission-id]")
    expect(r).to_have_count(len(ids))
    for i, sid in enumerate(ids):
        expect(r.nth(i)).to_have_attribute("data-submission-id", sid)


def test_sort_confidence_asc_and_desc_with_missing_last(conf_app):
    conf_app.select_option(SORT, "asc")
    assert_row_order(conf_app, ["a1", "c1", "c2", "a2", "c3", "c4", "b1", "b2"])
    conf_app.select_option(SORT, "desc")
    assert_row_order(conf_app, ["b1", "c4", "c3", "a2", "c2", "c1", "a1", "b2"])


@pytest.mark.parametrize("conf", [70, None])
def test_sort_ties_keep_original_order(page, conf):
    _load_job(page, [_sub(f"{u}1", u, "q1", 5, ai_confidence=conf) for u in "XYZ"])
    for direction in ("asc", "desc"):
        page.select_option(SORT, direction)
        assert_row_order(page, ["X1", "Y1", "Z1"])


def test_sort_flattens_and_unsort_restores_groups(conf_app):
    expect(conf_app.locator("tr.student-header")).to_have_count(3)
    conf_app.select_option(SORT, "asc")
    expect(conf_app.locator("tr.student-header")).to_have_count(0)
    expect(conf_app.locator(".student-tag").first).to_be_visible()
    conf_app.select_option(SORT, "")
    expect(conf_app.locator("tr.student-header")).to_have_count(3)
    assert_row_order(conf_app, ALL_IDS)


def test_collapsed_group_ignored_while_flat_and_restored_after(conf_app):
    header(conf_app, "A").click()
    for r in rows(conf_app, "A").all():
        expect(r).to_be_hidden()
    conf_app.select_option(SORT, "asc")
    expect(conf_app.locator('tr[data-submission-id="a1"]')).to_be_visible()
    conf_app.select_option(SORT, "")
    for r in rows(conf_app, "A").all():
        expect(r).to_be_hidden()


@pytest.mark.parametrize(
    "band, expected",
    [
        ("low", ["a1", "c1"]),
        ("medium", ["a2", "c2", "c3"]),
        ("high", ["b1", "c4"]),
        ("none", ["b2"]),
    ],
)
def test_confidence_band_filter(conf_app, band, expected):
    conf_app.select_option(CONF, band)
    assert_row_order(conf_app, expected)


@pytest.mark.parametrize(
    "op, value, expected",
    [
        ("gte", "80", ["b1", "c4"]),
        ("lte", "50", ["a1", "c1"]),
        # 0 must filter, not mean "empty"; b2 (null) is excluded
        ("gte", "0", ["a1", "a2", "b1", "c1", "c2", "c3", "c4"]),
    ],
)
def test_custom_threshold_is_inclusive(conf_app, op, value, expected):
    conf_app.select_option(CONF, "custom")
    expect(conf_app.locator("#conf-custom")).to_be_visible()
    conf_app.select_option(OP, op)
    conf_app.fill(VALUE, value)
    assert_row_order(conf_app, expected)


def test_custom_prefills_zero_and_hides_unscored(conf_app):
    conf_app.select_option(CONF, "custom")
    expect(conf_app.locator(VALUE)).to_have_value("0")
    assert_row_order(
        conf_app, [i for i in ALL_IDS if i != "b2"]
    )  # unscored excluded at >= 0
    expect(conf_app.locator(COUNT)).to_have_text("Showing 7 of 8 answers")


def test_custom_box_can_be_cleared_without_refilling(conf_app):
    conf_app.select_option(CONF, "custom")
    conf_app.fill(VALUE, "")
    expect(conf_app.locator(VALUE)).to_have_value("")
    assert_row_order(conf_app, ALL_IDS)


def test_custom_lte_with_prefilled_zero_matches_only_zero(conf_app):
    conf_app.select_option(CONF, "custom")
    conf_app.select_option(OP, "lte")
    expect(conf_app.locator("#results-tbody")).to_contain_text(
        "No answers match the current filters."
    )


def test_override_filter_counts_feedback_only_overrides(conf_app):
    conf_app.select_option(OVERRIDE, "overridden")
    assert_row_order(conf_app, ["a1", "b1"])  # b1 is feedback-only
    conf_app.select_option(OVERRIDE, "not_overridden")
    assert_row_order(conf_app, ["a2", "b2", "c1", "c2", "c3", "c4"])


def test_filters_combine_with_and(conf_app):
    conf_app.select_option(CONF, "low")
    conf_app.select_option(OVERRIDE, "overridden")
    assert_row_order(conf_app, ["a1"])
    conf_app.select_option(OVERRIDE, "not_overridden")
    assert_row_order(conf_app, ["c1"])


def test_sort_and_filter_compose_and_survive_clear(conf_app):
    conf_app.select_option(SORT, "desc")
    conf_app.select_option(CONF, "custom")
    conf_app.fill(VALUE, "51")
    assert_row_order(conf_app, ["b1", "c4", "c3", "a2", "c2"])
    conf_app.get_by_role("button", name="Clear filters").click()
    assert_row_order(conf_app, ["b1", "c4", "c3", "a2", "c2", "c1", "a1", "b2"])


def test_view_count_tracks_filters(conf_app):
    expect(conf_app.locator(COUNT)).to_have_text("Showing 8 of 8 answers")
    conf_app.select_option(CONF, "low")
    expect(conf_app.locator(COUNT)).to_have_text("Showing 2 of 8 answers")


def test_no_matches_shows_message_then_recovers(conf_app):
    conf_app.select_option(CONF, "custom")
    conf_app.fill(VALUE, "100")  # nothing >= 100 (max is 90)
    expect(conf_app.locator("#results-tbody")).to_contain_text(
        "No answers match the current filters."
    )
    expect(conf_app.locator(COUNT)).to_have_text("Showing 0 of 8 answers")
    conf_app.get_by_role("button", name="Clear filters").click()
    assert_row_order(conf_app, ALL_IDS)


def test_clear_filters_resets_controls_and_regroups(conf_app):
    conf_app.select_option(CONF, "custom")
    conf_app.select_option(OP, "lte")
    conf_app.fill(VALUE, "40")
    conf_app.select_option(OVERRIDE, "overridden")
    conf_app.get_by_role("button", name="Clear filters").click()
    expect(conf_app.locator(CONF)).to_have_value("all")
    expect(conf_app.locator(OP)).to_have_value("gte")
    expect(conf_app.locator(VALUE)).to_have_value("")
    expect(conf_app.locator(OVERRIDE)).to_have_value("all")
    expect(conf_app.locator("#conf-custom")).to_be_hidden()
    expect(conf_app.locator("tr.student-header")).to_have_count(3)


def test_clear_filters_does_not_clear_sort(conf_app):
    conf_app.select_option(SORT, "asc")
    conf_app.select_option(CONF, "low")
    conf_app.get_by_role("button", name="Clear filters").click()
    expect(conf_app.locator("tr.student-header")).to_have_count(0)
    assert_row_order(conf_app, ["a1", "c1", "c2", "a2", "c3", "c4", "b1", "b2"])


def test_filters_do_not_change_stats(conf_app):
    def snapshot():
        return [
            conf_app.locator(s).inner_text()
            for s in ("#stat-students", "#stat-questions", "#stat-avg", "#stat-max")
        ]

    expect(conf_app.locator("#stat-avg")).to_have_text("73.3%")
    before = snapshot()
    assert before[0] == "3" and before[1] == "4"
    conf_app.select_option(CONF, "low")  # leaves student B with zero visible rows
    conf_app.select_option(OVERRIDE, "overridden")
    assert snapshot() == before


def test_new_override_shows_up_under_overridden_filter_and_updates_stats(conf_app):
    override(conf_app, "a2", 10)  # A: 18/20 = 90% -> (90 + 100 + 50) / 3
    expect(conf_app.locator("#stat-avg")).to_have_text("80.0%")
    conf_app.select_option(OVERRIDE, "overridden")
    assert_row_order(conf_app, ["a1", "a2", "b1"])
    expect(conf_app.locator(COUNT)).to_have_text("Showing 3 of 8 answers")


def test_override_removes_row_under_not_overridden_filter(conf_app):
    # pins current behavior: row vanishes immediately, "Saved." message with it
    conf_app.select_option(OVERRIDE, "not_overridden")
    override(conf_app, "c1", 9)
    assert_row_order(conf_app, ["a2", "b2", "c2", "c3", "c4"])


def test_revert_removes_row_under_overridden_filter(conf_app):
    conf_app.select_option(OVERRIDE, "overridden")
    conf_app.click('tr[data-submission-id="a1"] .btn-revert')
    assert_row_order(conf_app, ["b1"])


def test_typed_text_survives_being_filtered_out_and_back(conf_app):
    conf_app.fill("#input-feedback-a1", "half-written note")
    conf_app.select_option(CONF, "high")  # a1 (30) leaves the DOM
    assert_row_order(conf_app, ["b1", "c4"])
    conf_app.get_by_role("button", name="Clear filters").click()
    expect(conf_app.locator("#input-feedback-a1")).to_have_value("half-written note")


def test_reopening_job_resets_sort_and_filters(conf_app):
    conf_app.select_option(SORT, "asc")
    conf_app.select_option(CONF, "low")
    conf_app.evaluate("viewJobResults('job1', 'Job 1', 'COMPLETED')")
    expect(conf_app.locator(SORT)).to_have_value("")
    expect(conf_app.locator(CONF)).to_have_value("all")
    expect(conf_app.locator("tr.student-header")).to_have_count(3)


def test_sort_and_filter_cause_no_js_errors(conf_app):
    conf_app.select_option(SORT, "desc")
    conf_app.select_option(CONF, "none")
    conf_app.select_option(OVERRIDE, "overridden")
    conf_app.get_by_role("button", name="Clear filters").click()
    assert conf_app.js_errors == []


def test_review_checkbox_and_filter(app):
    reviewed = {
        "reviewed_by": "u1",
        "reviewed_by_name": "Alice",
        "reviewed_at": "2026-01-01T00:00:00Z",
    }
    app.route(
        f"{BASE}/jobs/job1/submissions/a1/review",
        lambda route: route.fulfill(json=reviewed),
    )
    box = app.locator('tr[data-submission-id="a1"] .review-box')
    badge = app.locator('tr[data-submission-id="a1"] .review-badge')
    expect(badge).to_be_hidden()
    box.locator("input").click()
    expect(box).to_contain_text("by Alice")
    expect(badge).to_be_visible()
    app.select_option("#review-filter", "reviewed")
    assert_row_order(app, ["a1"])
    assert app.js_errors == []


def test_shows_who_already_reviewed(page):
    _load_job(
        page,
        [
            _sub(
                "a1",
                "A",
                "q1",
                8,
                reviewed_by="u2",
                reviewed_by_name="Bob",
                reviewed_at="2026-01-01T00:00:00Z",
            )
        ],
    )
    box = page.locator('tr[data-submission-id="a1"] .review-box')
    expect(box).to_contain_text("by Bob")
    expect(box.locator("input")).to_be_checked()
    expect(page.locator(".review-badge")).to_be_visible()
