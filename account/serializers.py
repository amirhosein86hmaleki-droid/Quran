from rest_framework import serializers
from .models import Otp, User
from rest_framework.serializers import ModelSerializer


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = [
            "id",
            "phone",
            "email",
            "fullname",
            "is_active",
            "is_staff",
            "is_admin",
            "is_verified",
        ]
        read_only_fields = ("id", "is_active", "is_staff", "is_admin", "is_verified")


class OtpSerializer(serializers.ModelSerializer):
    class Meta:
        model = Otp
        fields = ["token", "success", "code", "expiration_code"]

class SendOtpSerializer(serializers.Serializer):
    phone = serializers.CharField(max_length=16)
    
class CheckOtpSerializer(serializers.Serializer):
    phone = serializers.CharField(max_length=16)
    otp = serializers.RegexField(r'^\d{6}$', max_length=6)


class AuthUserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["id", "phone", "is_verified"]


class LoginDataSerializer(serializers.Serializer):
    access_token = serializers.CharField()
    refresh_token = serializers.CharField()
    token_type = serializers.CharField()
    expires_in = serializers.IntegerField()
    user = AuthUserSerializer()


class LoginResponseSerializer(serializers.Serializer):
    success = serializers.BooleanField()
    message = serializers.CharField()
    data = LoginDataSerializer()


class LogoutSerializer(serializers.Serializer):
    refresh = serializers.CharField()

from rest_framework import serializers
from .models import Profile


class ProfileSerializer(serializers.ModelSerializer):
    fullname = serializers.CharField(read_only=True)
    age = serializers.IntegerField(read_only=True)
    phone = serializers.CharField(source="user.phone", read_only=True)
    email = serializers.EmailField(source="user.email", read_only=True)

    class Meta:
        model = Profile
        fields = ["first_name", "last_name", "fullname", "birth_date",
                  "age", "avatar", "phone", "email"]

    def validate_birth_date(self, value):
        from datetime import date
        if value and value > date.today():
            raise serializers.ValidationError("تاریخ تولد نمی‌تواند در آینده باشد")
        return value