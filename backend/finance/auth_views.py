"""Login, logout and password reset endpoints (JWT)."""
import logging
import threading

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.contrib.auth.tokens import default_token_generator
from django.core.exceptions import ValidationError as DjangoValidationError
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode
from rest_framework import serializers, status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import SimpleRateThrottle
from rest_framework.views import APIView
from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken, OutstandingToken
from rest_framework_simplejwt.views import TokenBlacklistView, TokenObtainPairView

logger = logging.getLogger(__name__)
User = get_user_model()


class LoginRateThrottle(SimpleRateThrottle):
    """
    Limits login attempts per username (not per IP: behind a proxy every visitor can look
    like the same address, and the header can be forged). Slows down password guessing.
    """
    scope = 'login'

    def get_cache_key(self, request, view):
        username = str(request.data.get('username', '')).strip().lower()[:150]
        if not username:
            return None  # nothing to guess for; the serializer rejects the request anyway
        return self.cache_format % {'scope': self.scope, 'ident': username}


class ThrottledTokenObtainPairView(TokenObtainPairView):
    throttle_classes = [LoginRateThrottle]


class LogoutView(TokenBlacklistView):
    """POST {"refresh": "..."}: the refresh token can no longer be used."""


# --- Password reset by e-mail ---

class ResetEmailThrottle(SimpleRateThrottle):
    """A few reset mails per address per hour: nobody can flood someone's inbox."""
    scope = 'password_reset'

    def get_cache_key(self, request, view):
        email = str(request.data.get('email', '')).strip().lower()[:254]
        return self.cache_format % {'scope': self.scope, 'ident': email} if email else None


class ResetGlobalThrottle(SimpleRateThrottle):
    """Caps the total number of reset mails per hour so the mail quota cannot be drained."""
    scope = 'password_reset_all'

    def get_cache_key(self, request, view):
        return self.cache_format % {'scope': self.scope, 'ident': 'all'}


class ResetConfirmThrottle(SimpleRateThrottle):
    scope = 'password_reset_confirm'

    def get_cache_key(self, request, view):
        uid = str(request.data.get('uid', ''))[:40]
        return self.cache_format % {'scope': self.scope, 'ident': uid} if uid else None


def run_in_background(func, *args):
    """Mail delivery can take seconds. Doing it off-request keeps the response time the same
    whether or not the address exists, so accounts cannot be guessed by timing."""
    threading.Thread(target=func, args=args, daemon=True).start()


def send_reset_mail(user_id):
    try:
        user = User.objects.get(pk=user_id)
        uid = urlsafe_base64_encode(force_bytes(user.pk))
        token = default_token_generator.make_token(user)
        link = f"{settings.FRONTEND_URL}/reset-password/{uid}/{token}"
        context = {'username': user.get_username(), 'link': link}
        message = EmailMultiAlternatives(
            subject='SmartFinance şifre sıfırlama',
            body=render_to_string('finance/email/password_reset.txt', context),
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=[user.email],
        )
        message.attach_alternative(render_to_string('finance/email/password_reset.html', context), 'text/html')
        message.send()
    except Exception:  # the caller must not learn anything; the log has the details
        logger.exception('Password reset mail could not be sent')


class PasswordResetView(APIView):
    """POST {"email": ...}. Always answers 204, whether or not an account matches."""
    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_classes = [ResetEmailThrottle, ResetGlobalThrottle]

    def post(self, request):
        if not settings.PASSWORD_RESET_ENABLED:
            return Response({'detail': 'Şifre sıfırlama şu an kullanılamıyor.'},
                            status=status.HTTP_503_SERVICE_UNAVAILABLE)
        try:
            email = serializers.EmailField().run_validation(request.data.get('email', ''))
        except serializers.ValidationError:
            return Response({'email': ['Geçerli bir e-posta adresi gir.']}, status=status.HTTP_400_BAD_REQUEST)
        for user in User.objects.filter(is_active=True, email__iexact=email):
            if user.has_usable_password():
                run_in_background(send_reset_mail, user.pk)
        return Response(status=status.HTTP_204_NO_CONTENT)


class PasswordResetConfirmView(APIView):
    """POST {"uid", "token", "new_password"}. Sets the password and signs out every device."""
    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_classes = [ResetConfirmThrottle]

    def post(self, request):
        invalid = Response({'token': ['Bağlantı geçersiz ya da süresi dolmuş. Yeni bir sıfırlama iste.']},
                           status=status.HTTP_400_BAD_REQUEST)
        try:
            pk = urlsafe_base64_decode(str(request.data.get('uid', ''))).decode()
            user = User.objects.get(pk=pk, is_active=True)
        except (User.DoesNotExist, ValueError, TypeError, OverflowError, UnicodeDecodeError):
            return invalid
        if not default_token_generator.check_token(user, str(request.data.get('token', ''))):
            return invalid

        new_password = request.data.get('new_password', '')
        if not isinstance(new_password, str) or not new_password:
            return Response({'new_password': ['Yeni şifre gerekli.']}, status=status.HTTP_400_BAD_REQUEST)
        try:
            validate_password(new_password, user)
        except DjangoValidationError as exc:
            return Response({'new_password': list(exc.messages)}, status=status.HTTP_400_BAD_REQUEST)

        user.set_password(new_password)
        user.save(update_fields=['password'])  # also invalidates the token that was just used
        for outstanding in OutstandingToken.objects.filter(user=user):
            BlacklistedToken.objects.get_or_create(token=outstanding)
        return Response(status=status.HTTP_204_NO_CONTENT)
