from django.contrib.auth.models import User
from django.db import IntegrityError, transaction
from django.db.models import Q
from django.utils import timezone
from rest_framework import decorators, permissions, status, viewsets
from rest_framework.response import Response

from .models import Assignment, Course, Enrollment, Lesson, Submission
from .permissions import CoursePermission, StaffCoursePermission, is_instructor, user_role
from .serializers import (
    AssignmentSerializer,
    CourseSerializer,
    EnrollmentSerializer,
    LessonSerializer,
    SubmissionSerializer,
)


class CourseViewSet(viewsets.ModelViewSet):
    serializer_class = CourseSerializer
    permission_classes = [CoursePermission]

    def get_queryset(self):
        queryset = Course.objects.select_related("instructor")
        if user_role(self.request.user) == "admin":
            return queryset
        if user_role(self.request.user) == "instructor":
            return queryset.filter(instructor=self.request.user)
        return queryset.filter(is_available=True)

    def perform_create(self, serializer):
        if not is_instructor(self.request.user):
            from rest_framework.exceptions import PermissionDenied
            raise PermissionDenied("Only instructors and administrators can create courses.")
        serializer.save(instructor=self.request.user)


class EnrollmentViewSet(viewsets.ModelViewSet):
    serializer_class = EnrollmentSerializer
    http_method_names = ["get", "post", "delete", "head", "options"]

    def get_queryset(self):
        queryset = Enrollment.objects.select_related("student", "course", "course__instructor")
        if user_role(self.request.user) == "admin":
            return queryset
        if user_role(self.request.user) == "instructor":
            return queryset.filter(course__instructor=self.request.user)
        return queryset.filter(student=self.request.user)

    def create(self, request, *args, **kwargs):
        if user_role(request.user) != "student":
            return Response(
                {"detail": "Only students can enroll in courses."},
                status=status.HTTP_403_FORBIDDEN,
            )
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        course = serializer.validated_data["course"]
        if not course.is_available:
            return Response({"detail": "This course is not available."}, status=status.HTTP_400_BAD_REQUEST)
        try:
            with transaction.atomic():
                enrollment = Enrollment.objects.create(student=request.user, course=course)
        except IntegrityError:
            return Response({"detail": "You are already enrolled in this course."}, status=status.HTTP_400_BAD_REQUEST)
        return Response(self.get_serializer(enrollment).data, status=status.HTTP_201_CREATED)

    def destroy(self, request, *args, **kwargs):
        enrollment = self.get_object()
        if user_role(request.user) != "admin" and enrollment.student_id != request.user.id:
            return Response(
                {"detail": "You can only leave your own enrollments."},
                status=status.HTTP_403_FORBIDDEN,
            )
        return super().destroy(request, *args, **kwargs)


class LessonViewSet(viewsets.ModelViewSet):
    serializer_class = LessonSerializer

    def get_queryset(self):
        queryset = Lesson.objects.select_related("course", "course__instructor")
        if user_role(self.request.user) == "admin":
            return queryset
        if user_role(self.request.user) == "instructor":
            return queryset.filter(course__instructor=self.request.user)
        return queryset.filter(
            Q(course__is_available=True),
            Q(course__enrollments__student=self.request.user),
        ).distinct()

    def get_permissions(self):
        if self.request.method in permissions.SAFE_METHODS:
            return [permissions.IsAuthenticated()]
        return [StaffCoursePermission()]

    def perform_create(self, serializer):
        course = serializer.validated_data["course"]
        if user_role(self.request.user) != "admin" and course.instructor_id != self.request.user.id:
            from rest_framework.exceptions import PermissionDenied
            raise PermissionDenied("You can only manage lessons in your own courses.")
        serializer.save()


class AssignmentViewSet(viewsets.ModelViewSet):
    serializer_class = AssignmentSerializer

    def get_queryset(self):
        queryset = Assignment.objects.select_related("lesson", "lesson__course", "lesson__course__instructor")
        if user_role(self.request.user) == "admin":
            return queryset
        if user_role(self.request.user) == "instructor":
            return queryset.filter(lesson__course__instructor=self.request.user)
        return queryset.filter(
            lesson__course__is_available=True,
            lesson__course__enrollments__student=self.request.user,
        ).distinct()

    def get_permissions(self):
        if self.request.method in permissions.SAFE_METHODS:
            return [permissions.IsAuthenticated()]
        return [StaffCoursePermission()]

    def perform_create(self, serializer):
        lesson = serializer.validated_data["lesson"]
        if user_role(self.request.user) != "admin" and lesson.course.instructor_id != self.request.user.id:
            from rest_framework.exceptions import PermissionDenied
            raise PermissionDenied("You can only manage assignments in your own courses.")
        serializer.save()


class SubmissionViewSet(viewsets.ModelViewSet):
    serializer_class = SubmissionSerializer
    http_method_names = ["get", "post", "patch", "put", "head", "options"]

    def get_queryset(self):
        queryset = Submission.objects.select_related("student", "assignment", "assignment__lesson__course")
        if user_role(self.request.user) == "admin":
            return queryset
        if user_role(self.request.user) == "instructor":
            return queryset.filter(assignment__lesson__course__instructor=self.request.user)
        return queryset.filter(student=self.request.user)

    def create(self, request, *args, **kwargs):
        if user_role(request.user) != "student":
            return Response({"detail": "Only students can submit assignments."}, status=status.HTTP_403_FORBIDDEN)
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        assignment = serializer.validated_data["assignment"]
        if not Enrollment.objects.filter(
            student=request.user, course=assignment.lesson.course
        ).exists():
            return Response({"detail": "You must be enrolled in this course."}, status=status.HTTP_403_FORBIDDEN)
        if timezone.now() > assignment.deadline:
            return Response({"detail": "The submission deadline has passed."}, status=status.HTTP_400_BAD_REQUEST)
        submission, created = Submission.objects.update_or_create(
            student=request.user,
            assignment=assignment,
            defaults={"submitted_text": serializer.validated_data["submitted_text"]},
        )
        return Response(
            self.get_serializer(submission).data,
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )

    def perform_update(self, serializer):
        update_fields = {"assignment": serializer.instance.assignment}
        if user_role(self.request.user) == "student":
            update_fields.update({
                "grade": serializer.instance.grade,
                "feedback": serializer.instance.feedback,
            })
        serializer.save(**update_fields)


@decorators.api_view(["GET"])
@decorators.permission_classes([permissions.IsAuthenticated])
def dashboard(request):
    role = user_role(request.user)
    if role == "student":
        return Response({
            "role": role,
            "enrollments": EnrollmentSerializer(
                Enrollment.objects.filter(student=request.user).select_related("course"),
                many=True,
            ).data,
            "submissions": SubmissionSerializer(
                Submission.objects.filter(student=request.user).select_related("assignment"),
                many=True,
            ).data,
        })
    if role == "instructor":
        courses = Course.objects.filter(instructor=request.user)
        return Response({
            "role": role,
            "courses": CourseSerializer(courses, many=True).data,
            "enrollment_count": Enrollment.objects.filter(course__instructor=request.user).count(),
            "submission_count": Submission.objects.filter(
                assignment__lesson__course__instructor=request.user
            ).count(),
        })
    return Response({
        "role": "admin",
        "user_count": User.objects.count(),
        "course_count": Course.objects.count(),
        "enrollment_count": Enrollment.objects.count(),
        "submission_count": Submission.objects.count(),
    })
