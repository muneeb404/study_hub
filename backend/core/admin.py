from django.contrib import admin
from .models import UserProfile, Course, Enrollment, Lesson, Assignment, Submission

# Register all models in one line
admin.site.register((UserProfile, Course, Enrollment, Lesson, Assignment, Submission))