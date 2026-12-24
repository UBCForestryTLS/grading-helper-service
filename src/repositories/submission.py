"""DynamoDB repository for Submission entities."""

from datetime import datetime, timezone
from uuid import UUID

from boto3.dynamodb.conditions import Key
from botocore.exceptions import ClientError

from src.core.aws import get_dynamodb_table
from src.models.submission import GradingStatus, Submission


class AlreadyReviewedError(Exception):
    def __init__(self, submission: Submission):
        self.submission = submission
        super().__init__(f"Submission {submission.submission_id} already reviewed")


class SubmissionRepository:
    """CRUD operations for submissions in DynamoDB."""

    def __init__(self, table=None):
        self._table = table

    @property
    def table(self):
        if self._table is None:
            self._table = get_dynamodb_table()
        return self._table

    def _to_item(self, sub: Submission) -> dict:
        item = {
            "pk": f"JOB#{sub.job_id}",
            "sk": f"SUB#{sub.submission_id}",
            "submission_id": str(sub.submission_id),
            "job_id": str(sub.job_id),
            "question_id": sub.question_id,
            "question_name": sub.question_name,
            "question_type": sub.question_type,
            "question_text": sub.question_text,
            "points_possible": str(sub.points_possible),
            "student_answer": sub.student_answer,
            "canvas_points": str(sub.canvas_points),
            "correct_answers": sub.correct_answers,
            "canvas_user_id": sub.canvas_user_id,
            "quiz_submission_id": sub.quiz_submission_id,
            "attempt": sub.attempt,
            "grading_status": str(sub.grading_status),
        }
        if sub.ai_grade is not None:
            item["ai_grade"] = str(sub.ai_grade)
        if sub.ai_feedback is not None:
            item["ai_feedback"] = sub.ai_feedback
        if sub.ai_graded_at is not None:
            item["ai_graded_at"] = sub.ai_graded_at.isoformat()
        if sub.ai_confidence is not None:
            item["ai_confidence"] = sub.ai_confidence

        if sub.instructor_grade is not None:
            item["instructor_grade"] = str(sub.instructor_grade)
        if sub.instructor_feedback is not None:
            item["instructor_feedback"] = sub.instructor_feedback
        if sub.overridden_by is not None:
            item["overridden_by"] = sub.overridden_by
        if sub.overridden_at is not None:
            item["overridden_at"] = sub.overridden_at.isoformat()

        if sub.reviewed_by is not None:
            item["reviewed_by"] = sub.reviewed_by
        if sub.reviewed_by_name is not None:
            item["reviewed_by_name"] = sub.reviewed_by_name
        if sub.reviewed_at is not None:
            item["reviewed_at"] = sub.reviewed_at.isoformat()

        if sub.grading_error is not None:
            item["grading_error"] = sub.grading_error
        return item

    def _from_item(self, item: dict) -> Submission:
        if "ai_confidence" in item:
            ai_confidence = int(item["ai_confidence"])
        else:
            ai_confidence = None

        return Submission(
            submission_id=UUID(item["submission_id"]),
            job_id=UUID(item["job_id"]),
            question_id=int(item["question_id"]),
            question_name=item["question_name"],
            question_type=item["question_type"],
            question_text=item["question_text"],
            points_possible=float(item["points_possible"]),
            student_answer=item["student_answer"],
            canvas_points=float(item["canvas_points"]),
            correct_answers=item["correct_answers"],
            canvas_user_id=item.get("canvas_user_id", ""),
            quiz_submission_id=int(item.get("quiz_submission_id", 0)),
            attempt=int(item.get("attempt", 1)),
            ai_grade=float(item["ai_grade"]) if item.get("ai_grade") else None,
            ai_feedback=item.get("ai_feedback"),
            ai_graded_at=(
                datetime.fromisoformat(item["ai_graded_at"])
                if item.get("ai_graded_at")
                else None
            ),
            ai_confidence=ai_confidence,
            instructor_grade=float(item["instructor_grade"])
            if item.get("instructor_grade")
            else None,
            instructor_feedback=item.get("instructor_feedback"),
            overridden_by=item.get("overridden_by"),
            overridden_at=(
                datetime.fromisoformat(item["overridden_at"])
                if item.get("overridden_at")
                else None
            ),
            reviewed_by=item.get("reviewed_by"),
            reviewed_by_name=item.get("reviewed_by_name"),
            reviewed_at=(
                datetime.fromisoformat(item["reviewed_at"])
                if item.get("reviewed_at")
                else None
            ),
            grading_status=GradingStatus(item.get("grading_status", "PENDING")),
            grading_error=item.get("grading_error"),
        )

    def batch_create(self, submissions: list[Submission]) -> None:
        with self.table.batch_writer() as batch:
            for sub in submissions:
                batch.put_item(Item=self._to_item(sub))

    def list_by_job(self, job_id: UUID) -> list[Submission]:
        response = self.table.query(
            KeyConditionExpression=(
                Key("pk").eq(f"JOB#{job_id}") & Key("sk").begins_with("SUB#")
            ),
        )
        return [self._from_item(item) for item in response["Items"]]

    def get(self, job_id: UUID, submission_id: UUID) -> Submission | None:
        response = self.table.get_item(
            Key={"pk": f"JOB#{job_id}", "sk": f"SUB#{submission_id}"}
        )
        item = response.get("Item")
        if item is None:
            return None
        return self._from_item(item)

    def update_ai_grade(
        self,
        job_id: UUID,
        submission_id: UUID,
        ai_grade: float,
        ai_feedback: str,
        ai_graded_at: datetime,
        ai_confidence: int | None = None,
    ) -> None:
        update_expression = "SET ai_grade = :grade, ai_feedback = :feedback, ai_graded_at = :graded_at, grading_status = :status"

        expression_values = {
            ":grade": str(ai_grade),
            ":status": str(GradingStatus.GRADED),
            ":feedback": ai_feedback,
            ":graded_at": ai_graded_at.isoformat(),
        }

        if ai_confidence is not None:
            update_expression += ", ai_confidence = :confidence"
            expression_values[":confidence"] = ai_confidence

        update_expression += " REMOVE reviewed_by, reviewed_by_name, reviewed_at"
        self.table.update_item(
            Key={"pk": f"JOB#{job_id}", "sk": f"SUB#{submission_id}"},
            UpdateExpression=update_expression,
            ExpressionAttributeValues=expression_values,
        )

    def set_override(
        self,
        job_id: UUID,
        submission_id: UUID,
        grade: float | None,
        feedback: str | None,
        overridden_by: str,
    ) -> Submission:
        now = datetime.now(timezone.utc)
        update_expr_parts = ["overridden_by = :ob", "overridden_at = :oa"]
        expr_values = {":ob": overridden_by, ":oa": now.isoformat()}

        if grade is not None:
            update_expr_parts.append("instructor_grade = :ig")
            expr_values[":ig"] = str(grade)
        if feedback is not None:
            update_expr_parts.append("instructor_feedback = :ifb")
            expr_values[":ifb"] = feedback

        self.table.update_item(
            Key={"pk": f"JOB#{job_id}", "sk": f"SUB#{submission_id}"},
            UpdateExpression="SET " + ", ".join(update_expr_parts),
            ExpressionAttributeValues=expr_values,
        )
        return self.get(job_id, submission_id)

    def clear_override(self, job_id: UUID, submission_id: UUID) -> Submission:
        self.table.update_item(
            Key={"pk": f"JOB#{job_id}", "sk": f"SUB#{submission_id}"},
            UpdateExpression="REMOVE instructor_grade, instructor_feedback, overridden_by, overridden_at",
        )
        return self.get(job_id, submission_id)

    def mark_failed(self, job_id: UUID, submission_id: UUID, error: str) -> None:
        self.table.update_item(
            Key={"pk": f"JOB#{job_id}", "sk": f"SUB#{submission_id}"},
            UpdateExpression="SET grading_status = :status, grading_error = :error",
            ExpressionAttributeValues={
                ":status": str(GradingStatus.FAILED),
                ":error": error,
            },
        )

    def list_failed_by_job(self, job_id: UUID) -> list[Submission]:
        subs = self.list_by_job(job_id)
        return [s for s in subs if s.grading_status == GradingStatus.FAILED]

    def mark_reviewed(
        self, job_id: UUID, submission_id: UUID, user_id: str, user_name: str
    ) -> Submission | None:
        """First reviewer wins. Returns None if the submission does not exist."""
        try:
            response = self.table.update_item(
                Key={"pk": f"JOB#{job_id}", "sk": f"SUB#{submission_id}"},
                UpdateExpression=(
                    "SET reviewed_by = :rb, reviewed_by_name = :rn, reviewed_at = :ra"
                ),
                ConditionExpression=(
                    "attribute_exists(pk) AND attribute_not_exists(reviewed_by)"
                ),
                ExpressionAttributeValues={
                    ":rb": user_id,
                    ":rn": user_name,
                    ":ra": datetime.now(timezone.utc).isoformat(),
                },
                ReturnValues="ALL_NEW",
            )
        except ClientError as e:
            if e.response["Error"]["Code"] != "ConditionalCheckFailedException":
                raise
            item = self.table.get_item(
                Key={"pk": f"JOB#{job_id}", "sk": f"SUB#{submission_id}"},
                ConsistentRead=True,
            ).get("Item")
            existing = self._from_item(item) if item else None
            if existing is None or existing.reviewed_by in (None, user_id):
                return existing
            raise AlreadyReviewedError(existing) from e
        return self._from_item(response["Attributes"])

    def clear_review(self, job_id: UUID, submission_id: UUID) -> Submission | None:
        try:
            response = self.table.update_item(
                Key={"pk": f"JOB#{job_id}", "sk": f"SUB#{submission_id}"},
                UpdateExpression="REMOVE reviewed_by, reviewed_by_name, reviewed_at",
                ConditionExpression="attribute_exists(pk)",
                ReturnValues="ALL_NEW",
            )
        except ClientError as e:
            if e.response["Error"]["Code"] == "ConditionalCheckFailedException":
                return None
            raise
        return self._from_item(response["Attributes"])
