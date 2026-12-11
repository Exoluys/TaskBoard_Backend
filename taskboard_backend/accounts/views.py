from knox.models import AuthToken
from rest_framework.generics import CreateAPIView, GenericAPIView, RetrieveAPIView
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from accounts.models import CustomUser
from accounts.serializers import RegisterSerializer, LoginSerializer, UserSerializer


class RegisterApi (CreateAPIView):
    queryset = CustomUser.objects.all()
    serializer_class = RegisterSerializer
    permission_classes = [AllowAny]


class LoginApi(GenericAPIView):
    serializer_class = LoginSerializer
    permission_classes = [AllowAny]

    def post(self, req):
        serializer = self.get_serializer(data=req.data)
        serializer.is_valid(raise_exception=True)

        user = serializer.validated_data["user"]
        token = AuthToken.objects.create(user)[1]
        return Response({
            "success": True,
            "message": "Login successful",
            "token": token,
            "user": UserSerializer(user).data
        }, status=200)



class MeApi(RetrieveAPIView):
    serializer_class = UserSerializer
    permission_classes = [IsAuthenticated]

    def get_object(self):
        return self.request.user


class LogoutApi(GenericAPIView):
    permission_classes = [IsAuthenticated]

    def post(self, req):
        req.auth.delete()
        return Response({
            "success": True,
            "message": "Logout successful"
        })


import secrets
from datetime import timedelta

from django.conf import settings
from django.contrib.auth.hashers import check_password, make_password
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.core.mail import send_mail
from django.db import transaction
from django.utils import timezone
from knox.models import AuthToken
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.throttling import AnonRateThrottle
from rest_framework.views import APIView

from accounts.models import CustomUser, PasswordResetOTP

OTP_EXPIRY_MINUTES = 5
RESET_TOKEN_EXPIRY_MINUTES = 10
MAX_OTP_ATTEMPTS = 5
RESEND_COOLDOWN_SECONDS = 60


class PasswordResetRequestThrottle(AnonRateThrottle):
    rate = "10/hour"


class PasswordResetRequestApi(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [PasswordResetRequestThrottle]

    def post(self, request):
        email = (request.data.get("email") or "").strip().lower()
        generic_msg = {
            "details": "If an account exists for this email, a verification code has been sent."
        }
        if not email:
            return Response({"email": "Email is required."}, status=status.HTTP_400_BAD_REQUEST)

        user = CustomUser.objects.filter(email__iexact=email, is_active=True).first()
        if not user:
            return Response(generic_msg, status=status.HTTP_200_OK)

        now = timezone.now()
        latest = PasswordResetOTP.objects.filter(user=user, is_used=False).first()
        if latest and (now - latest.created_at).total_seconds() < RESEND_COOLDOWN_SECONDS:
            return Response(
                {"details": "Please wait before requesting another verification code."},
                status=status.HTTP_429_TOO_MANY_REQUESTS,
            )

        otp = f"{secrets.randbelow(1_000_000):06d}"
        with transaction.atomic():
            PasswordResetOTP.objects.filter(user=user, is_used=False).update(is_used=True)
            PasswordResetOTP.objects.create(
                user=user,
                otp_hash=make_password(otp),
                expires_at=now + timedelta(minutes=OTP_EXPIRY_MINUTES),
            )

        subject = "Kanly Password Reset Code"
        text_body = (
            f"Your Kanly verification code is: {otp}\n\n"
            f"This code expires in {OTP_EXPIRY_MINUTES} minutes. Do not share it with anyone."
        )
        html_body = (
            f"<p>Your Kanly verification code is: <strong>{otp}</strong></p>"
            f"<p>This code expires in {OTP_EXPIRY_MINUTES} minutes. Do not share it with anyone.</p>"
        )
        try:
            send_mail(
                subject=subject,
                message=text_body,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[user.email],
                html_message=html_body,
                fail_silently=False,
            )
        except Exception:
            return Response(
                {"details": "Unable to send verification email right now. Please try again later."},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        return Response(generic_msg, status=status.HTTP_200_OK)


class PasswordResetVerifyApi(APIView):
    permission_classes = [AllowAny]

    @transaction.atomic
    def post(self, request):
        email = (request.data.get("email") or "").strip().lower()
        otp = (request.data.get("otp") or "").strip()
        if not email or not otp or len(otp) != 6 or not otp.isdigit():
            return Response(
                {"details": "Valid email and 6-digit OTP are required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        user = CustomUser.objects.filter(email__iexact=email, is_active=True).first()
        if not user:
            return Response({"details": "Invalid or expired OTP."}, status=status.HTTP_400_BAD_REQUEST)

        record = (
            PasswordResetOTP.objects.select_for_update()
            .filter(user=user, is_used=False)
            .order_by("-created_at")
            .first()
        )
        if not record:
            return Response({"details": "Invalid or expired OTP."}, status=status.HTTP_400_BAD_REQUEST)

        now = timezone.now()
        if record.expires_at <= now:
            record.is_used = True
            record.save(update_fields=["is_used"])
            return Response({"details": "OTP has expired."}, status=status.HTTP_400_BAD_REQUEST)

        if record.attempts >= MAX_OTP_ATTEMPTS:
            record.is_used = True
            record.save(update_fields=["is_used"])
            return Response(
                {"details": "Too many failed attempts. Please request a new OTP."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not check_password(otp, record.otp_hash):
            record.attempts += 1
            if record.attempts >= MAX_OTP_ATTEMPTS:
                record.is_used = True
            record.save(update_fields=["attempts", "is_used"])
            return Response({"details": "Invalid OTP."}, status=status.HTTP_400_BAD_REQUEST)

        reset_token = secrets.token_urlsafe(32)
        record.is_used = True
        record.reset_token_hash = make_password(reset_token)
        record.reset_expires_at = now + timedelta(minutes=RESET_TOKEN_EXPIRY_MINUTES)
        record.save(update_fields=["is_used", "reset_token_hash", "reset_expires_at"])

        return Response({"reset_token": reset_token}, status=status.HTTP_200_OK)


class PasswordResetConfirmApi(APIView):
    permission_classes = [AllowAny]

    @transaction.atomic
    def post(self, request):
        email = (request.data.get("email") or "").strip().lower()
        reset_token = (request.data.get("reset_token") or "").strip()
        new_password = request.data.get("new_password") or ""

        if not email or not reset_token or not new_password:
            return Response(
                {"details": "Email, reset token, and new password are required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        user = CustomUser.objects.filter(email__iexact=email, is_active=True).first()
        if not user:
            return Response(
                {"details": "Invalid or expired reset authorization."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        record = (
            PasswordResetOTP.objects.select_for_update()
            .filter(user=user, is_used=True, reset_used=False)
            .exclude(reset_token_hash="")
            .order_by("-created_at")
            .first()
        )
        now = timezone.now()
        if (
            not record
            or not record.reset_expires_at
            or record.reset_expires_at <= now
            or not check_password(reset_token, record.reset_token_hash)
        ):
            return Response(
                {"details": "Invalid or expired reset authorization."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            validate_password(new_password, user=user)
        except DjangoValidationError as exc:
            return Response({"new_password": list(exc.messages)}, status=status.HTTP_400_BAD_REQUEST)

        user.set_password(new_password)
        user.save(update_fields=["password"])
        record.reset_used = True
        record.save(update_fields=["reset_used"])
        AuthToken.objects.filter(user=user).delete()

        return Response({"details": "Password has been reset successfully."}, status=status.HTTP_200_OK)