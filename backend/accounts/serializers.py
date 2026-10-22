from django.contrib.auth.models import User
from rest_framework import serializers

from core.models import ROLE_CHOICES, UserProfile


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8)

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
        return user


class UserSerializer(serializers.ModelSerializer):
    role = serializers.CharField(source="profile.role", read_only=True)

    class Meta:
        model = User
        fields = ["id", "username", "email", "first_name", "last_name", "role", "date_joined"]
        read_only_fields = ["id", "date_joined", "role"]


class AdminUserSerializer(UserSerializer):
    role = serializers.ChoiceField(choices=ROLE_CHOICES, source="profile.role", required=False)

    def update(self, instance, validated_data):
        profile_data = validated_data.pop("profile", {})
        if "role" in profile_data:
            instance.profile.role = profile_data["role"]
            instance.profile.save(update_fields=["role"])
        return super().update(instance, validated_data)
