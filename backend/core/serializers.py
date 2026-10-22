from rest_framework import serializers

from .models import Assignment, Course, Enrollment, Lesson, Submission


class CourseSerializer(serializers.ModelSerializer):
    instructor = serializers.ReadOnlyField(source="instructor.username")

    class Meta:
        model = Course
        fields = ["id", "instructor", "title", "description", "category", "is_available", "created_at"]
        read_only_fields = ["id", "instructor", "created_at"]


class EnrollmentSerializer(serializers.ModelSerializer):
    student = serializers.ReadOnlyField(source="student.username")
    course_title = serializers.ReadOnlyField(source="course.title")

    class Meta:
        model = Enrollment
        fields = ["id", "student", "course", "course_title", "enrolled_at"]
        read_only_fields = ["id", "student", "course_title", "enrolled_at"]


class LessonSerializer(serializers.ModelSerializer):
    course_title = serializers.ReadOnlyField(source="course.title")

    class Meta:
        model = Lesson
        fields = ["id", "course", "course_title", "title", "description", "created_at"]
        read_only_fields = ["id", "course_title", "created_at"]


class AssignmentSerializer(serializers.ModelSerializer):
    course = serializers.ReadOnlyField(source="lesson.course_id")

    class Meta:
        model = Assignment
        fields = ["id", "lesson", "course", "title", "description", "instructions", "deadline", "created_at"]
        read_only_fields = ["id", "course", "created_at"]


class SubmissionSerializer(serializers.ModelSerializer):
    student = serializers.ReadOnlyField(source="student.username")
    assignment_title = serializers.ReadOnlyField(source="assignment.title")

    class Meta:
        model = Submission
        fields = [
            "id", "student", "assignment", "assignment_title", "submitted_text",
            "submitted_at", "grade", "feedback",
        ]
        read_only_fields = ["id", "student", "assignment_title", "submitted_at"]

    def validate_grade(self, value):
        if value is not None and not 0 <= value <= 100:
            raise serializers.ValidationError("Grade must be between 0 and 100.")
        return value
