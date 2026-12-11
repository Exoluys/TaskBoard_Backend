from datetime import timedelta
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core import mail
from django.utils import timezone
from knox.models import AuthToken
from rest_framework import status
from rest_framework.test import APIClient, APITestCase

from accounts.models import PasswordResetOTP

User = get_user_model()


class PasswordResetOTPTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="reset-user@example.com",
            password="OldPassword123!",
            first_name="Reset",
            last_name="User",
        )
        self.client = APIClient()

    def test_generic_response_and_full_otp_reset_flow_and_knox_invalidation(self):
        # Create an existing Knox token
        _, existing_token = AuthToken.objects.create(self.user)

        # Unregistered email returns generic 200
        res_unknown = self.client.post(
            "/api/accounts/password-reset/request/",
            {"email": "nobody@example.com"},
            format="json",
        )
        self.assertEqual(res_unknown.status_code, status.HTTP_200_OK)
        self.assertEqual(len(mail.outbox), 0)

        # Registered email sends 6-digit OTP email
        res_req = self.client.post(
            "/api/accounts/password-reset/request/",
            {"email": self.user.email},
            format="json",
        )
        self.assertEqual(res_req.status_code, status.HTTP_200_OK)
        self.assertEqual(len(mail.outbox), 1)
        # Extract 6-digit OTP from email body
        import re

        otp_match = re.search(r"\b(\d{6})\b", mail.outbox[0].body)
        self.assertIsNotNone(otp_match)
        otp = otp_match.group(1)

        # Resend cooldown enforced
        res_cool = self.client.post(
            "/api/accounts/password-reset/request/",
            {"email": self.user.email},
            format="json",
        )
        self.assertEqual(res_cool.status_code, status.HTTP_429_TOO_MANY_REQUESTS)

        # Wrong OTP increments attempts
        bad_verify = self.client.post(
            "/api/accounts/password-reset/verify/",
            {"email": self.user.email, "otp": "000000" if otp != "000000" else "111111"},
            format="json",
        )
        self.assertEqual(bad_verify.status_code, status.HTTP_400_BAD_REQUEST)

        # Valid OTP returns reset_token and marks OTP used
        ok_verify = self.client.post(
            "/api/accounts/password-reset/verify/",
            {"email": self.user.email, "otp": otp},
            format="json",
        )
        self.assertEqual(ok_verify.status_code, status.HTTP_200_OK)
        reset_token = ok_verify.data["reset_token"]

        # OTP cannot be reused
        reuse_verify = self.client.post(
            "/api/accounts/password-reset/verify/",
            {"email": self.user.email, "otp": otp},
            format="json",
        )
        self.assertEqual(reuse_verify.status_code, status.HTTP_400_BAD_REQUEST)

        # Weak password rejected
        weak_confirm = self.client.post(
            "/api/accounts/password-reset/confirm/",
            {"email": self.user.email, "reset_token": reset_token, "new_password": "123"},
            format="json",
        )
        self.assertEqual(weak_confirm.status_code, status.HTTP_400_BAD_REQUEST)

        # Valid password resets password and invalidates Knox tokens
        ok_confirm = self.client.post(
            "/api/accounts/password-reset/confirm/",
            {"email": self.user.email, "reset_token": reset_token, "new_password": "NewStrongPassword99!"},
            format="json",
        )
        self.assertEqual(ok_confirm.status_code, status.HTTP_200_OK)
        self.assertEqual(AuthToken.objects.filter(user=self.user).count(), 0)

        # Reset token cannot be reused
        reuse_confirm = self.client.post(
            "/api/accounts/password-reset/confirm/",
            {"email": self.user.email, "reset_token": reset_token, "new_password": "AnotherPassword99!"},
            format="json",
        )
        self.assertEqual(reuse_confirm.status_code, status.HTTP_400_BAD_REQUEST)

        # Can log in with new password
        login_res = self.client.post(
            "/api/accounts/login/",
            {"email": self.user.email, "password": "NewStrongPassword99!"},
            format="json",
        )
        self.assertEqual(login_res.status_code, status.HTTP_200_OK)

    def test_expired_otp_and_email_failure(self):
        with patch("accounts.views.send_mail", side_effect=RuntimeError("SMTP down")):
            fail_res = self.client.post(
                "/api/accounts/password-reset/request/",
                {"email": self.user.email},
                format="json",
            )
            self.assertEqual(fail_res.status_code, status.HTTP_503_SERVICE_UNAVAILABLE)

        # Expired OTP
        PasswordResetOTP.objects.filter(user=self.user).update(
            is_used=False,
            expires_at=timezone.now() - timedelta(minutes=1),
        )
        exp_res = self.client.post(
            "/api/accounts/password-reset/verify/",
            {"email": self.user.email, "otp": "123456"},
            format="json",
        )
        self.assertEqual(exp_res.status_code, status.HTTP_400_BAD_REQUEST)
