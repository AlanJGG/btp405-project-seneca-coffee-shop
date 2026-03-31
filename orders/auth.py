"""
Clerk JWT verification for staff-only endpoints.

How it works:
  1. Frontend sends the Clerk session token in the Authorization header:
       Authorization: Bearer <clerk_session_token>
  2. This decorator fetches Clerk's public JWKS, verifies the token,
     extracts the `sub` (Clerk user id), and attaches it to `request.clerk_user_id`.
  3. If the token is missing or invalid → 401.
  4. If the user is not in STAFF_CLERK_USER_IDS → 403.

Setup:
  - Set CLERK_JWKS_URL in settings.py (or env var).
    Format: https://<your-clerk-frontend-api>/.well-known/jwks.json
  - Add allowed staff Clerk user IDs to STAFF_CLERK_USER_IDS in settings.py.
    Example: STAFF_CLERK_USER_IDS = ['user_2abc...', 'user_2xyz...']

Sprint 1 shortcut:
  During development you can set SKIP_CLERK_AUTH=True in settings.py
  to bypass auth entirely (local testing without Clerk).
"""

import functools

from django.conf import settings
from rest_framework.response import Response


def _verify_clerk_token(token: str):
    """
    Verify a Clerk JWT and return the Clerk user id (sub claim).
    Returns None if the token is invalid.

    Requires: pip install PyJWT cryptography requests
    (already included in requirements.txt)
    """
    try:
        import jwt
        import requests

        jwks_url = getattr(settings, 'CLERK_JWKS_URL', '')
        if not jwks_url:
            raise ValueError('CLERK_JWKS_URL is not set in settings.py')

        jwks_client = jwt.PyJWKClient(jwks_url)
        signing_key = jwks_client.get_signing_key_from_jwt(token)
        payload = jwt.decode(
            token,
            signing_key.key,
            algorithms=['RS256'],
            options={'verify_aud': False},  # Clerk doesn't use aud by default
        )
        return payload.get('sub')
    except Exception:
        return None


def staff_required(view_method):
    """
    Decorator for APIView methods that should only be accessible by staff.
    Usage:
        class MyView(APIView):
            @staff_required
            def get(self, request):
                ...
    """
    @functools.wraps(view_method)
    def wrapper(self, request, *args, **kwargs):
        # Allow bypassing auth in local dev
        if getattr(settings, 'SKIP_CLERK_AUTH', False):
            request.clerk_user_id = 'dev-staff'
            return view_method(self, request, *args, **kwargs)

        auth_header = request.headers.get('Authorization', '')
        if not auth_header.startswith('Bearer '):
            return Response({'detail': 'Authentication required.'}, status=401)

        token = auth_header.split(' ', 1)[1]
        clerk_user_id = _verify_clerk_token(token)

        if not clerk_user_id:
            return Response({'detail': 'Invalid or expired token.'}, status=401)

        allowed_ids = getattr(settings, 'STAFF_CLERK_USER_IDS', [])
        if allowed_ids and clerk_user_id not in allowed_ids:
            return Response({'detail': 'Access denied. Not a staff member.'}, status=403)

        request.clerk_user_id = clerk_user_id
        return view_method(self, request, *args, **kwargs)

    return wrapper
