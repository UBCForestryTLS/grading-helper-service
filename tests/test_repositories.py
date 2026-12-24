"""Tests for DynamoDB repository layer."""

import pytest
from uuid import uuid4

from src.models.grading_job import GradingJob, JobStatus
from src.models.submission import Submission
from src.repositories.grading_job import GradingJobRepository
from src.repositories.submission import SubmissionRepository


class TestGradingJobRepository:
    def test_create_and_get(self, dynamodb_table):
        repo = GradingJobRepository(table=dynamodb_table)
        job = GradingJob(course_id="C100", quiz_id="Q50", job_name="Test Job")
        repo.create(job)

        result = repo.get(job.job_id)
        assert result is not None
        assert result.job_id == job.job_id
        assert result.course_id == "C100"
        assert result.quiz_id == "Q50"
        assert result.job_name == "Test Job"
        assert result.status == JobStatus.PENDING

    def test_get_nonexistent(self, dynamodb_table):
        repo = GradingJobRepository(table=dynamodb_table)
        result = repo.get(uuid4())
        assert result is None

    def test_list_by_course(self, dynamodb_table):
        repo = GradingJobRepository(table=dynamodb_table)
        job1 = GradingJob(course_id="C100", quiz_id="Q1", job_name="Job 1")
        job2 = GradingJob(course_id="C100", quiz_id="Q2", job_name="Job 2")
        job3 = GradingJob(course_id="C200", quiz_id="Q3", job_name="Job 3")
        repo.create(job1)
        repo.create(job2)
        repo.create(job3)

        results = repo.list_by_course("C100")
        assert len(results) == 2
        job_ids = {j.job_id for j in results}
        assert job1.job_id in job_ids
        assert job2.job_id in job_ids

    def test_list_by_course_empty(self, dynamodb_table):
        repo = GradingJobRepository(table=dynamodb_table)
        results = repo.list_by_course("NONEXISTENT")
        assert results == []

    def test_list_by_status(self, dynamodb_table):
        repo = GradingJobRepository(table=dynamodb_table)
        job1 = GradingJob(
            course_id="C100",
            quiz_id="Q1",
            job_name="Job 1",
            status=JobStatus.PENDING,
        )
        job2 = GradingJob(
            course_id="C100",
            quiz_id="Q2",
            job_name="Job 2",
            status=JobStatus.COMPLETED,
        )
        repo.create(job1)
        repo.create(job2)

        pending = repo.list_by_status(JobStatus.PENDING)
        assert len(pending) == 1
        assert pending[0].job_id == job1.job_id

        completed = repo.list_by_status(JobStatus.COMPLETED)
        assert len(completed) == 1
        assert completed[0].job_id == job2.job_id

    def test_update_status(self, dynamodb_table):
        repo = GradingJobRepository(table=dynamodb_table)
        job = GradingJob(course_id="C100", quiz_id="Q50", job_name="Test Job")
        repo.create(job)

        updated = repo.update_status(job.job_id, JobStatus.PROCESSING)
        assert updated is not None
        assert updated.status == JobStatus.PROCESSING

        # Verify GSI2 was updated
        processing = repo.list_by_status(JobStatus.PROCESSING)
        assert len(processing) == 1
        pending = repo.list_by_status(JobStatus.PENDING)
        assert len(pending) == 0

    def test_update_status_with_error(self, dynamodb_table):
        repo = GradingJobRepository(table=dynamodb_table)
        job = GradingJob(course_id="C100", quiz_id="Q50", job_name="Test Job")
        repo.create(job)

        updated = repo.update_status(
            job.job_id, JobStatus.FAILED, error_message="Something went wrong"
        )
        assert updated is not None
        assert updated.status == JobStatus.FAILED
        assert updated.error_message == "Something went wrong"

    def test_roundtrip_preserves_all_fields(self, dynamodb_table):
        repo = GradingJobRepository(table=dynamodb_table)
        job = GradingJob(
            course_id="C100",
            quiz_id="Q50",
            job_name="Test Job",
            total_questions=5,
            total_submissions=25,
        )
        repo.create(job)

        result = repo.get(job.job_id)
        assert result.total_questions == 5
        assert result.total_submissions == 25
        assert result.created_at == job.created_at
        assert result.updated_at == job.updated_at

    def test_roundtrip_preserves_custom_and_effective_prompt(self, dynamodb_table):
        repo = GradingJobRepository(table=dynamodb_table)
        job = GradingJob(
            course_id="C100",
            quiz_id="Q50",
            job_name="Test Job",
            total_questions=5,
            total_submissions=25,
            custom_instructions="Focus on partial credit",
        )
        repo.create(job)

        result = repo.get(job.job_id)
        assert result.custom_instructions == "Focus on partial credit"
        assert result.effective_prompt is None

    def test_set_effective_prompt(self, dynamodb_table):
        repo = GradingJobRepository(table=dynamodb_table)
        job = GradingJob(
            course_id="C100",
            quiz_id="Q50",
            job_name="Test Job",
            total_questions=5,
            total_submissions=25,
        )
        repo.create(job)

        updated = repo.set_effective_prompt(job.job_id, "Final assembled prompt text")
        assert updated is not None
        assert updated.effective_prompt == "Final assembled prompt text"

        result = repo.get(job.job_id)
        assert result.effective_prompt == "Final assembled prompt text"


class TestSubmissionRepository:
    def test_batch_create_and_list(self, dynamodb_table):
        repo = SubmissionRepository(table=dynamodb_table)
        job_id = uuid4()
        subs = [
            Submission(
                job_id=job_id,
                question_id=101,
                question_name="Q1",
                question_type="short_answer_question",
                question_text="What is X?",
                points_possible=5.0,
                student_answer=f"Answer {i}",
                canvas_points=float(i),
                correct_answers=["X"],
            )
            for i in range(3)
        ]
        repo.batch_create(subs)

        results = repo.list_by_job(job_id)
        assert len(results) == 3
        answers = {r.student_answer for r in results}
        assert answers == {"Answer 0", "Answer 1", "Answer 2"}

    def test_list_by_job_empty(self, dynamodb_table):
        repo = SubmissionRepository(table=dynamodb_table)
        results = repo.list_by_job(uuid4())
        assert results == []

    def test_get_single_submission(self, dynamodb_table):
        repo = SubmissionRepository(table=dynamodb_table)
        job_id = uuid4()
        sub = Submission(
            job_id=job_id,
            question_id=101,
            question_name="Q1",
            question_type="short_answer_question",
            question_text="What is X?",
            points_possible=5.0,
            student_answer="My answer",
            canvas_points=5.0,
            correct_answers=["X", "Y"],
        )
        repo.batch_create([sub])

        result = repo.get(job_id, sub.submission_id)
        assert result is not None
        assert result.submission_id == sub.submission_id
        assert result.student_answer == "My answer"
        assert result.points_possible == 5.0
        assert result.canvas_points == 5.0
        assert result.correct_answers == ["X", "Y"]

    def test_get_nonexistent(self, dynamodb_table):
        repo = SubmissionRepository(table=dynamodb_table)
        result = repo.get(uuid4(), uuid4())
        assert result is None

    def test_submissions_isolated_by_job(self, dynamodb_table):
        repo = SubmissionRepository(table=dynamodb_table)
        job1_id = uuid4()
        job2_id = uuid4()

        subs1 = [
            Submission(
                job_id=job1_id,
                question_id=101,
                question_name="Q1",
                question_type="short_answer_question",
                question_text="What is X?",
                points_possible=5.0,
                student_answer="Job1 answer",
                canvas_points=5.0,
                correct_answers=["X"],
            )
        ]
        subs2 = [
            Submission(
                job_id=job2_id,
                question_id=102,
                question_name="Q2",
                question_type="short_answer_question",
                question_text="What is Y?",
                points_possible=10.0,
                student_answer="Job2 answer",
                canvas_points=10.0,
                correct_answers=["Y"],
            )
        ]
        repo.batch_create(subs1)
        repo.batch_create(subs2)

        results1 = repo.list_by_job(job1_id)
        assert len(results1) == 1
        assert results1[0].student_answer == "Job1 answer"

        results2 = repo.list_by_job(job2_id)
        assert len(results2) == 1
        assert results2[0].student_answer == "Job2 answer"

    def test_update_ai_grade(self, dynamodb_table):
        repo = SubmissionRepository(table=dynamodb_table)
        job_id = uuid4()
        sub = Submission(
            job_id=job_id,
            question_id=101,
            question_name="Q1",
            question_type="short_answer_question",
            question_text="What is X?",
            points_possible=5.0,
            student_answer="My answer",
            canvas_points=3.0,
            correct_answers=["X"],
        )
        repo.batch_create([sub])

        from datetime import datetime, timezone

        now = datetime.now(timezone.utc)
        repo.update_ai_grade(
            job_id=job_id,
            submission_id=sub.submission_id,
            ai_grade=4.5,
            ai_feedback="Good work",
            ai_graded_at=now,
        )

        result = repo.get(job_id, sub.submission_id)
        assert result.ai_grade == 4.5
        assert result.ai_feedback == "Good work"
        assert result.ai_graded_at is not None

    def test_update_ai_grade_preserves_fields(self, dynamodb_table):
        repo = SubmissionRepository(table=dynamodb_table)
        job_id = uuid4()
        sub = Submission(
            job_id=job_id,
            question_id=101,
            question_name="Q1",
            question_type="short_answer_question",
            question_text="What is X?",
            points_possible=5.0,
            student_answer="My answer",
            canvas_points=3.0,
            correct_answers=["X", "Y"],
        )
        repo.batch_create([sub])

        from datetime import datetime, timezone

        repo.update_ai_grade(
            job_id=job_id,
            submission_id=sub.submission_id,
            ai_grade=4.0,
            ai_feedback="Nice",
            ai_graded_at=datetime.now(timezone.utc),
        )

        result = repo.get(job_id, sub.submission_id)
        assert result.student_answer == "My answer"
        assert result.points_possible == 5.0
        assert result.canvas_points == 3.0
        assert result.correct_answers == ["X", "Y"]
        assert result.question_text == "What is X?"

    def test_float_roundtrip(self, dynamodb_table):
        """Verify floats survive the DynamoDB string conversion roundtrip."""
        repo = SubmissionRepository(table=dynamodb_table)
        job_id = uuid4()
        sub = Submission(
            job_id=job_id,
            question_id=101,
            question_name="Q1",
            question_type="short_answer_question",
            question_text="What is X?",
            points_possible=3.14,
            student_answer="Answer",
            canvas_points=2.71,
            correct_answers=["X"],
        )
        repo.batch_create([sub])

        result = repo.get(job_id, sub.submission_id)
        assert result.points_possible == 3.14
        assert result.canvas_points == 2.71

    def test_set_and_clear_override(self, dynamodb_table):
        repo = SubmissionRepository(table=dynamodb_table)
        job_id = uuid4()
        sub = Submission(
            job_id=job_id,
            question_id=101,
            question_name="Q1",
            question_type="short_answer_question",
            question_text="What is X?",
            points_possible=10.0,
            student_answer="My answer",
            canvas_points=5.0,
            correct_answers=["X"],
            ai_grade=6.0,
            ai_feedback="AI feedback",
        )
        repo.batch_create([sub])

        updated = repo.set_override(
            job_id,
            sub.submission_id,
            grade=8.5,
            feedback="Good work but check citation 3",
            overridden_by="instructor_123",
        )
        assert updated.instructor_grade == 8.5
        assert updated.instructor_feedback == "Good work but check citation 3"
        assert updated.overridden_by == "instructor_123"
        assert updated.effective_grade == 8.5
        assert updated.effective_feedback == "Good work but check citation 3"

        cleared = repo.clear_override(job_id, sub.submission_id)
        assert cleared.instructor_grade is None
        assert cleared.effective_grade == cleared.ai_grade
        assert cleared.effective_feedback == cleared.ai_feedback

    def test_override_persists_across_separate_get(self, dynamodb_table):
        repo = SubmissionRepository(table=dynamodb_table)
        job_id = uuid4()
        sub = Submission(
            job_id=job_id,
            question_id=101,
            question_name="Q1",
            question_type="short_answer_question",
            question_text="What is X?",
            points_possible=10.0,
            student_answer="My answer",
            canvas_points=5.0,
            correct_answers=["X"],
            ai_grade=6.0,
            ai_feedback="AI feedback",
        )
        repo.batch_create([sub])

        repo.set_override(
            job_id,
            sub.submission_id,
            grade=8.5,
            feedback="Check citation 3",
            overridden_by="instructor_123",
        )
        refetched = repo.get(job_id, sub.submission_id)
        assert refetched.instructor_grade == 8.5
        assert refetched.instructor_feedback == "Check citation 3"
        assert refetched.overridden_by == "instructor_123"
        assert refetched.effective_grade == 8.5
        assert refetched.effective_feedback == "Check citation 3"

    def test_submission_repository_set_override_stores_name(self, dynamodb_table):
        """set_override() should store the overridden_by name."""
        from uuid import uuid4
        from datetime import datetime, timezone
        from src.models.submission import Submission, GradingStatus
        from src.repositories.submission import SubmissionRepository

        job_id = uuid4()
        submission_id = uuid4()

        repo = SubmissionRepository(table=dynamodb_table)

        # Create a submission first
        sub = Submission(
            submission_id=submission_id,
            job_id=job_id,
            question_id=1,
            question_name="Q1",
            question_type="essay_question",
            question_text="Why is X?",
            points_possible=10.0,
            student_answer="Because Y",
            canvas_points=0.0,
            correct_answers=[],
            canvas_user_id="student123",
            quiz_submission_id=999,
            attempt=1,
            ai_grade=7.0,
            ai_feedback="Good effort",
            ai_graded_at=datetime.now(timezone.utc),
            grading_status=GradingStatus.GRADED,
        )

        repo.batch_create([sub])

        updated = repo.set_override(
            job_id=job_id,
            submission_id=submission_id,
            grade=9.0,
            feedback="Great answer",
            overridden_by="Alice Smith",
        )

        assert updated.overridden_by == "Alice Smith"
        assert updated.instructor_grade == 9.0
        assert updated.instructor_feedback == "Great answer"
        assert updated.overridden_at is not None

    def test_submission_repository_set_override_with_fallback_to_user_id(
        self, dynamodb_table
    ):
        """If name is empty, set_override should store the fallback canvas_user_id."""
        from uuid import uuid4
        from datetime import datetime, timezone
        from src.models.submission import Submission, GradingStatus
        from src.repositories.submission import SubmissionRepository

        job_id = uuid4()
        submission_id = uuid4()

        repo = SubmissionRepository(table=dynamodb_table)

        sub = Submission(
            submission_id=submission_id,
            job_id=job_id,
            question_id=1,
            question_name="Q1",
            question_type="essay_question",
            question_text="Why is X?",
            points_possible=10.0,
            student_answer="Because Y",
            canvas_points=0.0,
            correct_answers=[],
            canvas_user_id="student123",
            quiz_submission_id=999,
            attempt=1,
            ai_grade=7.0,
            ai_feedback="Good effort",
            ai_graded_at=datetime.now(timezone.utc),
            grading_status=GradingStatus.GRADED,
        )

        repo.batch_create([sub])

        # Override with a user ID (simulating fallback when name is empty)
        updated = repo.set_override(
            job_id=job_id,
            submission_id=submission_id,
            grade=9.0,
            feedback="Great answer",
            overridden_by="42",  # Canvas user ID
        )

        assert updated.overridden_by == "42"

    def test_submission_repository_clear_override_removes_attribution(
        self, dynamodb_table
    ):
        """clear_override() should remove overridden_by and overridden_at."""
        from uuid import uuid4
        from datetime import datetime, timezone
        from src.models.submission import Submission, GradingStatus
        from src.repositories.submission import SubmissionRepository

        job_id = uuid4()
        submission_id = uuid4()

        repo = SubmissionRepository(table=dynamodb_table)

        # Create submission with override
        sub = Submission(
            submission_id=submission_id,
            job_id=job_id,
            question_id=1,
            question_name="Q1",
            question_type="essay_question",
            question_text="Why is X?",
            points_possible=10.0,
            student_answer="Because Y",
            canvas_points=0.0,
            correct_answers=[],
            canvas_user_id="student123",
            quiz_submission_id=999,
            attempt=1,
            ai_grade=7.0,
            ai_feedback="Good effort",
            ai_graded_at=datetime.now(timezone.utc),
            instructor_grade=9.0,
            instructor_feedback="Great",
            overridden_by="Alice Smith",
            overridden_at=datetime.now(timezone.utc),
            grading_status=GradingStatus.GRADED,
        )

        repo.batch_create([sub])

        # Clear the override
        cleared = repo.clear_override(job_id, submission_id)

        assert cleared.overridden_by is None
        assert cleared.overridden_at is None
        assert cleared.instructor_grade is None
        assert cleared.instructor_feedback is None

    def test_ai_confidence_zero_roundtrips(self, dynamodb_table):
        from datetime import datetime, timezone

        repo = SubmissionRepository(table=dynamodb_table)
        job_id = uuid4()

        sub = Submission(
            job_id=job_id,
            question_id=1,
            question_name="Q1",
            question_type="essay_question",
            question_text="Why?",
            points_possible=5.0,
            student_answer="A",
            canvas_points=0.0,
            correct_answers=[],
        )

        repo.batch_create([sub])

        repo.update_ai_grade(
            job_id=job_id,
            submission_id=sub.submission_id,
            ai_grade=3.0,
            ai_feedback="Good answer",
            ai_graded_at=datetime.now(timezone.utc),
            ai_confidence=0,
        )

        result = repo.get(job_id, sub.submission_id)

        assert result is not None
        assert result.ai_confidence == 0
        assert result.ai_grade == 3.0

    def test_ai_confidence_roundtrips(self, dynamodb_table):
        from datetime import datetime, timezone

        repo = SubmissionRepository(table=dynamodb_table)
        job_id = uuid4()

        sub = Submission(
            job_id=job_id,
            question_id=1,
            question_name="Q1",
            question_type="essay_question",
            question_text="Why?",
            points_possible=5.0,
            student_answer="A",
            canvas_points=0.0,
            correct_answers=[],
        )

        repo.batch_create([sub])

        repo.update_ai_grade(
            job_id=job_id,
            submission_id=sub.submission_id,
            ai_grade=3.0,
            ai_feedback="Good answer",
            ai_graded_at=datetime.now(timezone.utc),
            ai_confidence=85,
        )

        result = repo.get(job_id, sub.submission_id)

        assert result is not None
        assert result.ai_confidence == 85
        assert result.ai_grade == 3.0

    def test_ai_confidence_missing_defaults_to_none(self, dynamodb_table):
        repo = SubmissionRepository(table=dynamodb_table)
        job_id = uuid4()

        sub = Submission(
            job_id=job_id,
            question_id=1,
            question_name="Q1",
            question_type="essay_question",
            question_text="Why?",
            points_possible=5.0,
            student_answer="A",
            canvas_points=0.0,
            correct_answers=[],
        )

        repo.batch_create([sub])

        from datetime import datetime, timezone

        now = datetime.now(timezone.utc)
        repo.update_ai_grade(
            job_id=job_id,
            submission_id=sub.submission_id,
            ai_grade=3.0,
            ai_feedback="Good answer",
            ai_graded_at=now,
        )

        result = repo.get(job_id, sub.submission_id)

        assert result is not None
        assert result.ai_confidence is None

    def test_review_first_reviewer_wins_and_regrade_clears(self, dynamodb_table):
        from datetime import datetime, timezone

        from src.repositories.submission import AlreadyReviewedError

        repo = SubmissionRepository(table=dynamodb_table)
        sub = Submission(
            job_id=uuid4(),
            question_id=1,
            question_name="Q1",
            question_type="essay_question",
            question_text="Why?",
            points_possible=5.0,
            student_answer="A",
            canvas_points=0.0,
            correct_answers=[],
        )
        repo.batch_create([sub])
        ids = (sub.job_id, sub.submission_id)

        assert repo.mark_reviewed(*ids, "u1", "Alice").reviewed_by == "u1"
        with pytest.raises(AlreadyReviewedError):
            repo.mark_reviewed(*ids, "u2", "Bob")

        repo.update_ai_grade(*ids, 3.0, "ok", datetime.now(timezone.utc))
        assert repo.get(*ids).reviewed_by is None
        assert repo.mark_reviewed(sub.job_id, uuid4(), "u1", "Alice") is None
