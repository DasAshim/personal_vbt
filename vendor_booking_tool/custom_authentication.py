import json
from datetime import datetime, timezone as dt_timezone

import jwt
import requests
from django.utils import timezone
from django.contrib.auth import get_user_model
from decouple import config
from drf_spectacular.extensions import OpenApiAuthenticationExtension
from rest_framework.authentication import BaseAuthentication
from rest_framework.exceptions import AuthenticationFailed

from user_management.models import TokenModule

UserModel = get_user_model()


# -------------------- Helpers --------------------

def check_expiration(decoded_token):
    """Check if JWT token is expired"""
    try:
        exp = decoded_token.get(    "exp")
        if not exp:
            return True
        exp_datetime = datetime.fromtimestamp(exp, dt_timezone.utc)
        return exp_datetime < datetime.now(dt_timezone.utc)
    except Exception as e:
        print(e)
        return True


def get_token_from_request(request):
    """Extract Bearer token from request header"""
    header = request.META.get('HTTP_AUTHORIZATION', None)
    if not header:
        return None
    parts = header.split()
    if len(parts) != 2 or parts[0].lower() != 'bearer':
        return None
    return parts[1]


# -------------------- Azure --------------------

def validate_azure_token(token):
    try:
        # Fetch Azure JWKS for signature verification
        azure_ad = json.loads(config("AZURE_AD_DATA").replace("'", "\""))
        tenant_id = azure_ad.get("tenant_id")
        jwks_url = f"https://login.microsoftonline.com/{tenant_id}/discovery/v2.0/keys"

        jwks = requests.get(jwks_url, timeout=10).json()
        unverified_header = jwt.get_unverified_header(token)

        public_key = None
        for key in jwks["keys"]:
            if key["kid"] == unverified_header.get("kid"):
                public_key = jwt.algorithms.RSAAlgorithm.from_jwk(json.dumps(key))
                break
        if not public_key:
            return None

        decoded_token = jwt.decode(
            token,
            public_key,
            algorithms=["RS256"],
            audience=config("AZURE_CLIENT_ID"),  # must match client_id
            issuer=f"https://sts.windows.net/{tenant_id}/"
        )

        if check_expiration(decoded_token):
            return None

        email = decoded_token.get("upn") or decoded_token.get("unique_name")
        if email:
            UserModel.objects.filter(email=email).update(last_login=timezone.now())
        return email

    except Exception as e:
        print(f"Azure token validation error: {e}")
        return None


# -------------------- Google --------------------

def validate_google_token(token):
    try:
        # Get Google's public keys
        keys_response = requests.get('https://www.googleapis.com/oauth2/v3/certs', timeout=10)
        if keys_response.status_code != 200:
            return None

        jwks = keys_response.json()
        unverified_header = jwt.get_unverified_header(token)
        key_id = unverified_header.get("kid")

        public_key = None
        for key in jwks["keys"]:
            if key["kid"] == key_id:
                public_key = jwt.algorithms.RSAAlgorithm.from_jwk(json.dumps(key))
                break
        if not public_key:
            return None

        decoded_token = jwt.decode(
            token,
            public_key,
            algorithms=["RS256"],
            audience=config("GOOGLE_OAUTH_CLIENT_ID"),
            issuer=["accounts.google.com", "https://accounts.google.com"]
        )

        if check_expiration(decoded_token):
            return None

        email = decoded_token.get("email")
        if email:
            UserModel.objects.filter(email=email).update(last_login=timezone.now())
        return email

    except Exception as e:
        print(f"Google token validation error: {e}")
        return None


def validate_auth0_token(token):
    """
    Validate an Auth0-issued JWT access token using JWKS public keys
    """
    try:
        auth0_domain = config("AUTH0_DOMAIN")
        audience = config("AUTH0_API_AUDIENCE")

        # Fetch Auth0's JWKS keys (public)
        jwks_url = f"https://{auth0_domain}/.well-known/jwks.json"
        jwks = requests.get(jwks_url, timeout=10).json()

        # Get the key ID from token header
        unverified_header = jwt.get_unverified_header(token)

        public_key = None
        for key in jwks["keys"]:
            if key["kid"] == unverified_header.get("kid"):
                public_key = jwt.algorithms.RSAAlgorithm.from_jwk(json.dumps(key))
                break

        if not public_key:
            return None

        # Decode and verify with leeway for clock skew
        decoded_token = jwt.decode(
            token,
            public_key,
            algorithms=["RS256"],
            audience=audience,
            issuer=f"https://{auth0_domain}/",
            options={
                "verify_aud": False,
                "verify_signature": True,
                "verify_exp": True,
                "verify_iss": True
            },
            leeway=300  # Allow 5 minutes (300 seconds) clock skew
        )

        # Check expiry (you can remove this since jwt.decode already checks)
        # if check_expiration(decoded_token):
        #     return None

        # Extract user info
        email = decoded_token.get("email")

        if not email:
            email = decoded_token.get("sub")

        if email:
            UserModel.objects.filter(email__iexact=email).update(last_login=timezone.now())

        return email

    except jwt.InvalidAudienceError as e:
        print(f"Auth0 token validation error: Invalid audience - {e}")
        return None
    except jwt.ExpiredSignatureError:
        print("Auth0 token validation error: Token has expired")
        return None
    except jwt.InvalidIssuerError as e:
        print(f"Auth0 token validation error: Invalid issuer - {e}")
        return None
    except jwt.ImmatureSignatureError as e:
        print(f"Auth0 token validation error: Token not yet valid - {e}")
        return None
    except jwt.InvalidTokenError as e:
        print(f"Auth0 token validation error: Invalid token - {e}")
        return None
    except Exception as e:
        print(f"Auth0 token validation error: {e}")
        return None





# -------------------- Auth Backend --------------------
# This actually authenticate users (backend)
class MultiProviderJWTAuthenticationBackend(BaseAuthentication):
    def authenticate(self, request):
        # 1️⃣ API Key Auth
        x_api_key = request.headers.get("X-API-KEY")
        if x_api_key:
            try:
                token_object = TokenModule.objects.get(primary_token=x_api_key)
            except TokenModule.DoesNotExist:
                raise AuthenticationFailed("Invalid API key")

            if token_object.expiry_time < timezone.now():
                raise AuthenticationFailed("API key expired")

            return token_object.user_id, x_api_key

        # 2️⃣ JWT Auth
        token = get_token_from_request(request)
        if not token:
            return None

        user_email = None
        provider = None

        # Try Google first
        user_email = validate_google_token(token)
        if user_email:
            provider = "google"

        # Fallback to Azure
        if not user_email:
            user_email = validate_azure_token(token)
            if user_email:
                provider = "azure"

        if not user_email:
            user_email = validate_auth0_token(token)
            if user_email:
                provider = "auth0"

        if not user_email:
            return None

        try:
            user = UserModel.objects.get(email__iexact=user_email, status=True)
        except UserModel.DoesNotExist:
            return None
        except Exception as e:
            print(e)
            return None

        return user, {"token": token, "provider": provider}


class Auth0JWTAuthenticationBackend(BaseAuthentication):
    """
    Dedicated authentication backend for Auth0 JWT tokens
    """
    def authenticate(self, request):
        token = get_token_from_request(request)
        if not token:
            return None

        user_email = validate_auth0_token(token)
        if not user_email:
            return None

        try:
            user = UserModel.objects.get(email__iexact=user_email, status=True)
        except UserModel.DoesNotExist:
            # Better error message
            print(f"Auth0: User not found or inactive: {user_email}")
            raise AuthenticationFailed(f"User with email {user_email} not found or inactive")
        except Exception as e:
            print(f"Auth0 auth error: {e}")
            raise AuthenticationFailed("Authentication failed")

        return user, {"token": token, "provider": "auth0"}

    def authenticate_header(self, request):
        return 'Bearer realm="api"'


# -------------------- OpenAPI Integration --------------------
# This documents how that authentication works
class MultiProviderJWTAuthenticationExtension(OpenApiAuthenticationExtension):
    target_class = "vendor_booking_tool.custom_authentication.MultiProviderJWTAuthenticationBackend"
    name = "MultiProviderJWTAuth"

    def get_security_definition(self, *args, **kwargs):
        return {
            "type": "http",
            "scheme": "bearer",
            "bearerFormat": "JWT",
            "description": "Supports API Key, Google, Azure AD, and Auth0 JWT Authentication",
        }

    def get_security_requirement(self, *args, **kwargs):
        return {self.name: []}

class Auth0JWTAuthenticationExtension(OpenApiAuthenticationExtension):
    target_class = "vendor_booking_tool.custom_authentication.Auth0JWTAuthenticationBackend"
    name = "Auth0JWTAuth"

    def get_security_definition(self, *args, **kwargs):
        return {
            "type": "http",
            "scheme": "bearer",
            "bearerFormat": "JWT",
            "description": "Auth0 JWT Authentication",
        }