from django.contrib.auth.models import User
from rest_framework import serializers
from core.models import UserProfile


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField( write_only=True, min_length=8)

    class Meta:
        model = User
        fields = ["username", "email", "password"]

    def create(self, validated_data):
        user = User.objects.create_user(
            username=validated_data["username"],
            email=validated_data["email"],
            password=validated_data["password"],
        )
        UserProfile.objects.create(user=user, role="student")
        # UserProfile.objects.create(
        #     user=user,
        #     role=UserProfile.Role.STUDENT
        #     if hasattr(UserProfile, "Role")
        #     else "student",
        # )

        return user