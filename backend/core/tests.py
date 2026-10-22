from datetime import timedelta

from django.contrib.auth.models import User
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from .models import Assignment, Course, Enrollment, Lesson, Submission, UserProfile


class LearningApiTests(APITestCase):
    def setUp(self):
        self.instructor = self.make_user("instructor", "instructor")
        self.student = self.make_user("student", "student")
        self.other_student = self.make_user("other", "student")
        self.course = Course.objects.create(
            instructor=self.instructor,
            title="Django",
            description="Backend",
            category="Programming",
        )

    def make_user(self, username, role):
        user = User.objects.create_user(username=username, password="StrongPass123!")
        UserProfile.objects.create(user=user, role=role)
        return user

    def authenticate(self, user):
        response = self.client.post(
            reverse("login"), {"username": user.username, "password": "StrongPass123!"}
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {response.data['access']}")

    def test_register_and_login(self):
        response = self.client.post(
            reverse("register"),
            {"username": "new-user", "email": "new@example.com", "password": "StrongPass123!"},
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["username"], "new-user")

    def test_logout_blacklists_refresh_token(self):
        response = self.client.post(
            reverse("login"), {"username": self.student.username, "password": "StrongPass123!"}
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {response.data['access']}")
        logout_response = self.client.post(reverse("logout"), {"refresh": response.data["refresh"]})
        self.assertEqual(logout_response.status_code, status.HTTP_204_NO_CONTENT)
        refresh_response = self.client.post(
            reverse("token-refresh"), {"refresh": response.data["refresh"]}
        )
        self.assertEqual(refresh_response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_instructor_can_create_lessons_and_assignments(self):
        self.authenticate(self.instructor)
        lesson_response = self.client.post(
            reverse("lesson-list"),
            {"course": self.course.id, "title": "Intro", "description": "Start here"},
        )
        self.assertEqual(lesson_response.status_code, status.HTTP_201_CREATED)
        assignment_response = self.client.post(
            reverse("assignment-list"),
            {
                "lesson": lesson_response.data["id"],
                "title": "Task",
                "description": "Practice",
                "instructions": "Write code",
                "deadline": (timezone.now() + timedelta(days=1)).isoformat(),
            },
        )
        self.assertEqual(assignment_response.status_code, status.HTTP_201_CREATED)

    def test_student_only_sees_enrolled_material_and_cannot_manage_course(self):
        self.authenticate(self.student)
        self.assertEqual(self.client.get(reverse("lesson-list")).status_code, status.HTTP_200_OK)
        self.assertEqual(self.client.get(reverse("lesson-list")).data, [])
        response = self.client.patch(
            reverse("course-detail", args=[self.course.id]), {"title": "Changed"}
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_duplicate_enrollment_is_rejected(self):
        self.authenticate(self.student)
        payload = {"course": self.course.id}
        self.assertEqual(
            self.client.post(reverse("enrollment-list"), payload).status_code,
            status.HTTP_201_CREATED,
        )
        response = self.client.post(reverse("enrollment-list"), payload)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(Enrollment.objects.count(), 1)

    def test_student_submission_is_private_and_instructor_can_grade(self):
        lesson = Lesson.objects.create(course=self.course, title="Lesson", description="Details")
        assignment = Assignment.objects.create(
            lesson=lesson,
            title="Assignment",
            description="Work",
            instructions="Submit",
            deadline=timezone.now() + timedelta(days=1),
        )
        Enrollment.objects.create(student=self.student, course=self.course)
        self.authenticate(self.student)
        response = self.client.post(
            reverse("submission-list"),
            {"assignment": assignment.id, "submitted_text": "My answer"},
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        submission_id = response.data["id"]
        self.authenticate(self.other_student)
        self.assertEqual(
            self.client.get(reverse("submission-detail", args=[submission_id])).status_code,
            status.HTTP_404_NOT_FOUND,
        )
        self.authenticate(self.instructor)
        response = self.client.patch(
            reverse("submission-detail", args=[submission_id]),
            {"grade": "95.00", "feedback": "Good work"},
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(Submission.objects.get(pk=submission_id).grade, 95)
