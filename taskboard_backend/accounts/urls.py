from django.urls import path

from accounts.views import (
    LoginApi,
    LogoutApi,
    MeApi,
    PasswordResetConfirmApi,
    PasswordResetRequestApi,
    PasswordResetVerifyApi,
    RegisterApi,
)

urlpatterns = [
    path("register/", RegisterApi.as_view(), name="register"),
    path("login/", LoginApi.as_view(), name="login"),
    path("logout/", LogoutApi.as_view(), name="logout"),
    path("me/", MeApi.as_view(), name="me"),
    path("password-reset/request/", PasswordResetRequestApi.as_view(), name="password-reset-request"),
    path("password-reset/verify/", PasswordResetVerifyApi.as_view(), name="password-reset-verify"),
    path("password-reset/confirm/", PasswordResetConfirmApi.as_view(), name="password-reset-confirm"),
]