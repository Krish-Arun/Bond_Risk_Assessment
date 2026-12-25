from django.conf import settings
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.middleware.csrf import get_token
from drf_spectacular.utils import extend_schema
from rest_framework import serializers as s
from rest_framework.authentication import SessionAuthentication
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import InvalidToken, TokenError
from rest_framework_simplejwt.serializers import (
    TokenObtainPairSerializer,
    TokenRefreshSerializer,
)
from rest_framework_simplejwt.tokens import RefreshToken

from .models import Audit


class Profile(s.ModelSerializer):
    role = s.SerializerMethodField()

    def get_role(self, obj) -> str:
        return "admin" if obj.is_staff else "investor"

    class Meta:
        model = User
        fields = ("id", "username", "role")


class Registration(s.ModelSerializer):
    password = s.CharField(write_only=True, trim_whitespace=False, max_length=128)

    class Meta:
        model = User
        fields = ("username", "password")

    def validate(self, attrs):
        validate_password(attrs["password"], User(username=attrs["username"]))
        return attrs

    def create(self, validated_data):
        return User.objects.create_user(**validated_data)


class Public(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []


class CSRF(Public):
    @extend_schema(responses={200: dict})
    def get(self, request):
        return Response({"csrfToken": get_token(request)})


class Register(Public):
    @extend_schema(request=Registration, responses={201: Profile})
    def post(self, request):
        data = Registration(data=request.data)
        data.is_valid(raise_exception=True)
        user = data.save()
        Audit.objects.create(user=user, action="register")
        return Response(Profile(user).data, status=201)


class Me(APIView):
    @extend_schema(responses=Profile)
    def get(self, request):
        return Response(Profile(request.user).data)


cookie_path = "/api/v1/auth/"


def tokens(pair):
    response = Response({"access": pair["access"]})
    response.set_cookie(
        "refresh",
        pair["refresh"],
        httponly=True,
        secure=not settings.DEBUG,
        samesite="Lax",
        path=cookie_path,
        max_age=86400,
    )
    response["Cache-Control"] = "no-store"
    return response


class Login(Public):
    @extend_schema(request=TokenObtainPairSerializer, responses={200: dict})
    def post(self, request):
        SessionAuthentication().enforce_csrf(request)
        data = TokenObtainPairSerializer(
            data=request.data, context={"request": request}
        )
        data.is_valid(raise_exception=True)
        Audit.objects.create(user=data.user, action="login")
        return tokens(data.validated_data)


class Refresh(Public):
    @extend_schema(request=None, responses={200: dict})
    def post(self, request):
        SessionAuthentication().enforce_csrf(request)
        data = TokenRefreshSerializer(
            data={"refresh": request.COOKIES.get("refresh", "")}
        )
        try:
            data.is_valid(raise_exception=True)
        except TokenError as exc:
            raise InvalidToken() from exc
        return tokens(data.validated_data)


class Logout(Public):
    @extend_schema(request=None, responses={204: None})
    def post(self, request):
        SessionAuthentication().enforce_csrf(request)
        try:
            token = RefreshToken(request.COOKIES.get("refresh", ""))
            token.blacklist()
            Audit.objects.create(user_id=token["user_id"], action="logout")
        except TokenError:
            pass
        response = Response(status=204)
        response.delete_cookie("refresh", path=cookie_path)
        return response
