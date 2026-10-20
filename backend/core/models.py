from django.db import models
from django.contrib.auth.models import User

# Create your models here.
ROLE_CHOICES = [("admin", "Administrator"), ("instructor", "Instructor"), ("student", "Student"),]

class UserProfile(models.Model):
	user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
	role = models.DateTimeField(max_length=50, choices=ROLE_CHOICES, default= "student")
	created_at = models.DateTimeField(auto_now_add=True)

	def __str__(self):
		return f"{self.user.username} - {self.role}"

class Course(models.Model):
	instructor = models.ForeignKey(User, on_delete=models.CASCADE, related_name="courses")
	title = models.CharField(max_length=200)
	description = models.TextField()
	category = models.CharField(max_length=200)
	is_available = models.BooleanField(default=True)
	created_at = models.DateTimeField(auto_now_add=True)

	def __str__(self):
		return f"{self.title}"


class Enrollment(models.Model):
	student = models.ForeignKey(User, on_delete=models.CASCADE, related_name="enrollments")
	courses = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="enrollments")
	enrolled_at = models.DateTimeField(auto_now_add=True)

	class Meta:
		constraints = [models.UniqueConstraint(fields=["student", "courses"], name="unique_student_course_enrollment")]
	
	def __str__(self):
		return f"{self.student.username} - {self.course.title}"

class Lesson(models.Model):
	courses = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="lessons")
	title = models.CharField(max_length=250)
	description = models.TextField()
	created_at = models.DateTimeField(auto_now_add=True)

	def __str__(self):
		return f"{self.title} - {self.description}"

class Assignment(models.Model):
	lesson = models.ForeignKey(Lesson, on_delete=models.CASCADE, related_name="assignments")
	title = models.CharField(max_length=200)
	description = models.CharField(max_length=255)
	instructions = models.TextField()
	deadline = models.DateTimeField()
	created_at = models.DateTimeField(auto_now_add=True)

	def __str__(self):
		return f"{self.title} - {self.description}"

class Submission(models.Model):
	student = models.ForeignKey(User, on_delete=models.CASCADE, related_name="submissions")
	assignments = models.ForeignKey(Assignment, on_delete=models.CASCADE, related_name="submission")
	submitted_text = models.TextField()
	submitted_at = models.DateTimeField(auto_now_add=True)
	grade = models.DecimalField(max_digits=5,  decimal_places=2, null= True, blank=True)
	feedback = models.TextField(blank=True)

	class Meta:
		constraints = [models.UniqueConstraint(fields=["student", "assignments"], name="unique_student_assignment_submission")]
	
	def __str__(self):
		return f"{self.student.username} - {self.assignment.title}"
