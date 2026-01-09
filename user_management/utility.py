from django.contrib.auth import get_user_model
from django.db.models import Value
from django.db.models.functions import Concat

User = get_user_model()


def return_user_info():
    queryset = User.objects.values('id', 'first_name', 'last_name')
    user_dict = {user['id']: f"{user['first_name']} {user['last_name']}".strip() for user in queryset}
    return user_dict


def return_user_id_by_name(name):
    if name:
        # Annotate full name by concatenating first_name and last_name
        users = User.objects.annotate(
            full_name=Concat('first_name', Value(' '), 'last_name')
        ).filter(full_name__icontains=name).values_list("id", flat=True)

        if users:  # If the QuerySet is not empty
            return list(users)
        else:
            return []  # Explicitly return an empty list if the QuerySet is empty
    return []  # Return an empty list if no name is provided


from django.db.models import Q

from django.db.models import Q
from datetime import date
from django.utils.dateparse import parse_date


def apply_user_global_search(queryset, search_value):
    """
    Applies global search on User queryset.
    Supports text, boolean, integer, year/month/day, and full date search.
    """
    if not search_value:
        return queryset

    search_value = search_value.strip()
    search_lower = search_value.lower()
    q = Q()

    # ---------------- TEXT SEARCH ----------------
    q |= Q(email__icontains=search_value)
    q |= Q(first_name__icontains=search_value)
    q |= Q(last_name__icontains=search_value)
    q |= Q(organisation_name__icontains=search_value)
    q |= Q(phone_number__icontains=search_value)
    q |= Q(country__icontains=search_value)
    q |= Q(country_code__icontains=search_value)
    q |= Q(timezone__icontains=search_value)

    # ---------------- BOOLEAN SEARCH ----------------
    if search_lower in ("active", "true"):
        q |= Q(status=True)
    elif search_lower in ("inactive", "false"):
        q |= Q(status=False)

    if search_lower == "deleted":
        q |= Q(is_deleted=True)
    elif search_lower in ("not deleted", "undeleted"):
        q |= Q(is_deleted=False)

    # ---------------- INTEGER SEARCH ----------------
    if search_value.isdigit():
        int_value = int(search_value)

        q |= Q(id=int_value)
        q |= Q(announcement_read_flag=int_value)
        q |= Q(created_by=int_value)
        q |= Q(modified_by=int_value)

        # Year
        if len(search_value) == 4:
            q |= Q(created_on__year=int_value)

        # Month / Day
        if len(search_value) == 2:
            if 1 <= int_value <= 12:
                q |= Q(created_on__month=int_value)
            if 1 <= int_value <= 31:
                q |= Q(created_on__day=int_value)

    # ---------------- DATE SEARCH ----------------
    parsed_date = parse_date(search_value)
    if isinstance(parsed_date, date):
        q |= Q(created_on__date=parsed_date)

    return queryset.filter(q)


# ----------------------------------- Auth0 user register ------------------------
# # user_management/auth0_utils.py
# import requests
# from django.conf import settings
# import logging
#
#
# def create_user_in_auth0(email, password, first_name=None, last_name=None):
#     token_url = f"https://{settings.AUTH0_DOMAIN}/oauth/token"
#     token_payload = {
#         "grant_type": "client_credentials",
#         "client_id": settings.AUTH0_M2M_CLIENT_ID,
#         "client_secret": settings.AUTH0_M2M_CLIENT_SECRET,
#         "audience": f"https://{settings.AUTH0_DOMAIN}/api/v2/",
#         "scope": "create:users"
#     }
#     token_resp = requests.post(token_url, json=token_payload)
#     token_resp.raise_for_status()
#     access_token = token_resp.json()["access_token"]
#
#     user_url = f"https://{settings.AUTH0_DOMAIN}/api/v2/users"
#     user_payload = {
#         "connection": "Username-Password-Authentication",
#         "email": email,
#         "password": password,
#         "email_verified": False,
#         "given_name": first_name or "",
#         "family_name": last_name or "",
#     }
#
#     headers = {"Authorization": f"Bearer {access_token}", "Content-Type": "application/json"}
#     user_resp = requests.post(user_url, json=user_payload, headers=headers)
#     user_resp.raise_for_status()
#     logging.info("Auth0 user created: %s", user_resp.json().get("user_id"))
#     return user_resp.json().get("user_id")
import requests  # Fallback for token
from decouple import config
import logging
from auth0.management import Auth0

import requests
from decouple import config
import logging
from django.utils import timezone  # Only this

from auth0.management import Auth0


def create_user_in_auth0(email, password, first_name=None, last_name=None):
    AUTH0_DOMAIN = config('AUTH0_DOMAIN', default='').strip()
    AUTH0_M2M_CLIENT_ID = config('AUTH0_M2M_CLIENT_ID', default='').strip()
    AUTH0_M2M_CLIENT_SECRET = config('AUTH0_M2M_CLIENT_SECRET', default='').strip()

    logging.info(f"Clean DOMAIN: '{repr(AUTH0_DOMAIN)}'")
    logging.info(f"Creating Auth0 user for {email}")

    if not all([AUTH0_DOMAIN, AUTH0_M2M_CLIENT_ID, AUTH0_M2M_CLIENT_SECRET]) or ' ' in AUTH0_DOMAIN:
        raise ValueError("Invalid Auth0 config")

    # Get token
    token_url = f"https://{AUTH0_DOMAIN}/oauth/token"
    token_payload = {
        "grant_type": "client_credentials",
        "client_id": AUTH0_M2M_CLIENT_ID,
        "client_secret": AUTH0_M2M_CLIENT_SECRET,
        "audience": f"https://{AUTH0_DOMAIN}/api/v2/",
        "scope": "create:users read:users"
    }
    token_resp = requests.post(token_url, json=token_payload)
    logging.info("Token status: %s", token_resp.status_code)
    token_resp.raise_for_status()
    access_token = token_resp.json()["access_token"]
    logging.info("Token acquired")

    headers = {"Authorization": f"Bearer {access_token}", "Content-Type": "application/json"}

    # Check existence via official endpoint (robust)
    users_by_email_url = f"https://{AUTH0_DOMAIN}/api/v2/users-by-email?email={email}"
    exist_resp = requests.get(users_by_email_url, headers=headers)
    logging.info("Exist check status: %s", exist_resp.status_code)
    if exist_resp.status_code == 200 and exist_resp.json():
        user_id = exist_resp.json()[0]["user_id"]
        logging.info(f"User exists in Auth0: {user_id}")
        return user_id

    # Create user
    auth0 = Auth0(domain=AUTH0_DOMAIN, token=access_token)
    user_payload = {
        "connection": "Username-Password-Authentication",
        "email": email,
        "username": email.split('@')[0],
        "password": password,
        "email_verified": False,
        "given_name": first_name or "",
        "name": f"{first_name or ''} {last_name or ''}".strip(),
        "family_name": last_name or "",
        "verify_email": True,
        "user_metadata": {"source": "django-registration"}
    }

    try:
        auth0_user = auth0.users.create(user_payload)
        logging.info("Auth0 user created: %s", auth0_user.get("user_id"))
        return auth0_user.get("user_id")
    except Exception as e:
        logging.exception(f"Auth0 create failed for {email}: {str(e)}")
        raise



def update_user_in_auth0(django_user_id, email=None,  current_email=None):
    """
    Update email/password in Auth0 for existing Django user
    """
    AUTH0_DOMAIN = config('AUTH0_DOMAIN', default='').strip()
    AUTH0_M2M_CLIENT_ID = config('AUTH0_M2M_CLIENT_ID', default='').strip()
    AUTH0_M2M_CLIENT_SECRET = config('AUTH0_M2M_CLIENT_SECRET', default='').strip()

    if not all([AUTH0_DOMAIN, AUTH0_M2M_CLIENT_ID, AUTH0_M2M_CLIENT_SECRET]) or ' ' in AUTH0_DOMAIN:
        logging.warning("Invalid Auth0 config - skipping Auth0 update")
        return

    # Get access token
    token_url = f"https://{AUTH0_DOMAIN}/oauth/token"
    token_payload = {
        "grant_type": "client_credentials",
        "client_id": AUTH0_M2M_CLIENT_ID,
        "client_secret": AUTH0_M2M_CLIENT_SECRET,
        "audience": f"https://{AUTH0_DOMAIN}/api/v2/",
        "scope": "update:users read:users"
    }

    try:
        token_resp = requests.post(token_url, json=token_payload)
        token_resp.raise_for_status()
        access_token = token_resp.json()["access_token"]
        logging.info(f"Auth0 token acquired for user update: {django_user_id}")

        headers = {"Authorization": f"Bearer {access_token}", "Content-Type": "application/json"}

        # Find Auth0 user by current email (most reliable)
        users_by_email_url = f"https://{AUTH0_DOMAIN}/api/v2/users-by-email?email={current_email}"
        exist_resp = requests.get(users_by_email_url, headers=headers)

        if exist_resp.status_code != 200 or not exist_resp.json():
            logging.warning(f"Auth0 user not found for email: {current_email}")
            return

        auth0_user_id = exist_resp.json()[0]["user_id"]
        logging.info(f"Found Auth0 user: {auth0_user_id} for Django user: {django_user_id}")

        # Prepare update payload
        update_payload = {}
        if email:
            update_payload["email"] = email
            update_payload["email_verified"] = False  # Will need re-verification


        if update_payload:
            # Method 1: Using Auth0 Management API directly (more reliable for email/password)
            update_url = f"https://{AUTH0_DOMAIN}/api/v2/users/{auth0_user_id}"

            if password and not email:
                change_password_url = f"https://{AUTH0_DOMAIN}/dbconnections/change_password"
                change_payload = {
                    "client_id": AUTH0_M2M_CLIENT_ID,
                    "email": current_email,
                    "connection": "Username-Password-Authentication",
                    "password": password
                }
                pw_resp = requests.post(change_password_url, json=change_payload)
                if pw_resp.status_code in [200, 201]:
                    logging.info(f"✅ Auth0 password updated for {current_email}")
                else:
                    logging.warning(f"Auth0 password update failed: {pw_resp.status_code}")
            elif email or (email and password):
                # Email change + optional password
                auth0 = Auth0(domain=AUTH0_DOMAIN, token=access_token)
                updated_user = auth0.users.update(auth0_user_id, update_payload)
                logging.info(f"✅ Auth0 user updated: {auth0_user_id} -> {updated_user.get('email')}")

    except Exception as e:
        logging.exception(f"Auth0 update failed for Django user {django_user_id}, email {current_email}: {str(e)}")
