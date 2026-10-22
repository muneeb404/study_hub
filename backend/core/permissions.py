from rest_framework.permissions import BasePermission, SAFE_METHODS


def user_role(user):
    if user.is_superuser:
        return "admin"
    return getattr(getattr(user, "profile", None), "role", None)


def is_instructor(user):
    return user_role(user) in {"instructor", "admin"}


class CoursePermission(BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated

    def has_object_permission(self, request, view, obj):
        return (
            user_role(request.user) == "admin"
            or obj.instructor_id == request.user.id
            or request.method in SAFE_METHODS
        )


class StaffCoursePermission(BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and is_instructor(request.user)

    def has_object_permission(self, request, view, obj):
        if user_role(request.user) == "admin":
            return True
        course = getattr(obj, "course", None)
        if course is None and hasattr(obj, "lesson"):
            course = obj.lesson.course
        return course is not None and course.instructor_id == request.user.id


class AdminRolePermission(BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and user_role(request.user) == "admin"
