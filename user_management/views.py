import base64
from nt import environ
import requests

from django.utils import timezone
from django.contrib.auth import get_user_model
import logging
from rest_framework.response import Response
from rest_framework import status
from rest_framework.generics import GenericAPIView
from decouple import config
import requests

User = get_user_model()

from django.conf import settings
from decouple import config

from rest_framework import status, serializers
from rest_framework.permissions import AllowAny
from rest_framework.generics import GenericAPIView
from rest_framework.response import Response

from django.core.paginator import Paginator
from django.db.models import Prefetch
from drf_spectacular.utils import extend_schema
from rest_framework.exceptions import ValidationError
from rest_framework.generics import (RetrieveAPIView, get_object_or_404, RetrieveUpdateDestroyAPIView,
                                     DestroyAPIView, CreateAPIView, UpdateAPIView, GenericAPIView)
# from .config import config
from rest_framework import status
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.permissions import AllowAny
from rest_framework.views import APIView
from rest_framework.response import Response

from acl.export_excel import export_query_to_excel
from acl.models import Role, RolePermission, UserRole
from vendor_booking_tool.utility import apply_date_time_range_filters

from .permissions import (permission_user_list_view,
                          permission_user_short_info, permission_user_detail_edit,
                          permission_user_detail_delete, permission_user_create)
from acl.privilege import CozentusPermission
from .serializers import (UserSerializers, UserReadSerializer, UserShortInfoSerializer,
                          UserEditSerializer, UserProfileReadSerializer, Auth0PasswordResetSerializer,
                          TokenSerializer, ResetTokenSerializer, TokenReadSerializer, UpdateSuperUserSerializer,
                          UserRoleSerializer, UserRegisterSerializer, Auth0PasswordResetConfirmSerializer)
from .models import User, TokenModule
from datetime import datetime, timedelta
from django.utils import timezone  # Only this
from .utility import return_user_id_by_name, apply_user_global_search
from decouple import config


class UserFilterApi(APIView):
    """
    This view class is used to return user details with filter and pagination
    """
    serializer_class = UserReadSerializer
    vendor_booking_tool_object_permissions = {
        'POST': (permission_user_list_view,)
    }

    permission_classes = (CozentusPermission,)

    @extend_schema(request=UserSerializers)
    def post(self, request):
        """
        This method takes body input and filter the data and return the data with pagination
        """
        serializer = UserSerializers(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.data
        try:
            page_size = data.get("page_size", 50) if data.get("page_size") is not None else 50
            page = data.get("page", 1) if data.get("page") is not None else 1
            if page < 1 or page_size < 1:
                return Response({"message": "page and page size should be positive integer"},
                                status=status.HTTP_400_BAD_REQUEST)
            order_by = request.data.get('order_by', None)
            order_type = request.data.get('order_type', None)
            application_id = request.data.get("application_id", None)

            user_status = data.get('status', None)
            filter_dict = {
                "is_superuser": "is_superuser",
                "email": "email__icontains",
                "first_name": "first_name__icontains",
                "last_name": "last_name__icontains",
                "organisation_name": "organisation_name__icontains",
                "phone_number": "phone_number__icontains",
                "status": "status",
                'country_code': 'country_code__icontains',
                "created_on": "created_on",
                "last_login": "last_login",
                "modified_by": "modified_by",
                "modified_on": "modified_on",
                "created_by": "created_by",
                "role_name": "role_user__role__role_name__icontains"
            }
            query_dict = {filter_dict.get(key, None): value for key, value in data.items() if
                          value or isinstance(value, (int, float))}
            query_dict = {key: value for key, value in query_dict.items() if key}
            # query_dict["is_deleted"] = False
            query_dict['is_application'] = False

            queryset = User.objects.filter(**query_dict).order_by("first_name")
            queryset = apply_date_time_range_filters(queryset, data)

            # Dynamic search
            search = data.get("search")
            queryset = apply_user_global_search(queryset, search)

            created_by_name = data.get("created_by_name")
            modified_by_name = data.get("modified_by_name")
            if created_by_name:
                user_ids = return_user_id_by_name(created_by_name)
                queryset = queryset.filter(created_by__in=user_ids)
            if modified_by_name:
                user_ids = return_user_id_by_name(modified_by_name)
                queryset = queryset.filter(modified_by__in=user_ids)
            if user_status == 0:
                queryset = queryset.filter(status=0)
            elif user_status == 1:
                queryset = queryset.filter(status=1)

            if application_id and not self.request.user.is_superuser:
                app_ids = UserRole.objects.filter(user=request.user).values_list("role__application_id", flat=True)
                if application_id in app_ids:
                    user_ids = UserRole.objects.filter(role__application_id=application_id).values_list("user_id",
                                                                                                        flat=True)
                    queryset = queryset.filter(id__in=user_ids)
                else:
                    queryset = queryset.filter(id=-1)
            if application_id and self.request.user.is_superuser:
                user_ids = UserRole.objects.filter(role__application_id=application_id).values_list("user_id",
                                                                                                    flat=True)
                queryset = queryset.filter(id__in=user_ids)

            total_is_active = User.objects.filter(status=True).count()
            total_inactive = User.objects.filter(is_deleted=True, status=False).count()

            order_by_dict = {
                "status": "status", "is_superuser": "is_superuser", "email": "email", "first_name": "first_name",
                "last_name": "last_name", "is_deleted": "is_deleted", "organisation_name": "organisation_name",
                "phone_number": "phone_number", 'country_code': 'country_code', "created_on": "created_on",
                "last_login": "last_login", "modified_by": "modified_by", "modified_on": "modified_on",
                "created_by": "created_by", "role_name": "role_user__role__role_name"
            }

            query_filter = order_by_dict.get(order_by, None)
            if order_type == "desc" and query_filter:
                query_filter = f"-{query_filter}"
            if query_filter:
                queryset = queryset.order_by(query_filter)

            if data.get("export"):
                serializer = self.serializer_class(queryset, many=True, context=self.request)
                return export_query_to_excel(data=serializer.data, module_name="USER_MANAGEMENT")

            # Create Paginator object with page_size objects per page
            paginator = Paginator(queryset, page_size)
            number_pages = paginator.num_pages
            if page > number_pages and page > 1:
                return Response({"message": "Page not found"}, status=status.HTTP_400_BAD_REQUEST)
            # Get the page object for the requested page number
            page_obj = paginator.get_page(page)
            serializer = self.serializer_class(page_obj, many=True, context=self.request)
            data = serializer.data

            return Response(
                {"count": queryset.count(), "total_is_active": total_is_active, "total_inactive": total_inactive,
                 "results": data}, status=status.HTTP_200_OK)
        except Exception as ee:
            return Response(str(ee), status=status.HTTP_400_BAD_REQUEST)


class UserDetailApi(RetrieveAPIView):
    """
    This view class is used to view an existing user
    """

    permission_classes = (CozentusPermission,)
    serializer_class = UserReadSerializer
    queryset = User.objects.all()


class UserShortInfoApi(RetrieveAPIView):
    """
    This view class is used to view an existing user for less info
    """
    vendor_booking_tool_object_permissions = {
        'GET': (permission_user_short_info,)
    }
    permission_classes = (CozentusPermission,)
    serializer_class = UserShortInfoSerializer
    queryset = User.objects.all()


class UserProfileApi(RetrieveAPIView):
    """
    This view class is used to view an existing user
    """

    permission_classes = (CozentusPermission,)
    serializer_class = UserProfileReadSerializer
    queryset = User.objects.all()

    def get_object(self):
        queryset = self.get_queryset()
        obj = get_object_or_404(queryset, email=self.request.user.email)
        return obj


class UserRegisterApi(CreateAPIView):
    serializer_class = UserRegisterSerializer
    queryset = User.objects.all()

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user.id)


class UserCreatePrivilegeApi(CreateAPIView):
    permission_classes = (CozentusPermission,)
    serializer_class = UserRoleSerializer
    queryset = User.objects.all()

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        self.perform_create(serializer)

        return Response({
            'message': 'User created successfully!',
            'django_user_id': serializer.data['id'],
            'email': request.data['email'],
            'name': f"{request.data.get('first_name', '')} {request.data.get('last_name', '')}".strip()
        }, status=status.HTTP_201_CREATED)


# class UserCreatePrivilegeApi(CreateAPIView):
#     permission_classes = (CozentusPermission,)
#     vendor_booking_tool_object_permissions = {"SUPER_USER": "New User Added!"}
#     serializer_class = UserRoleSerializer
#     queryset = User.objects.all()
#
#     def perform_create(self, serializer):
#         serializer.save(created_by=self.request.user.id)


class UserUpdatePrivilegeApi(UpdateAPIView):
    permission_classes = (CozentusPermission,)
    vendor_booking_tool_object_permissions = {"SUPER_USER": "User Access Updated!"}
    serializer_class = UserRoleSerializer
    queryset = User.objects.all()

    def perform_update(self, serializer):
        serializer.save(modified_by=self.request.user.id, modified_on=datetime.now(timezone.utc))


class UserModifyApi(RetrieveUpdateDestroyAPIView):
    """
    User Modify api of specific user from super admin user by providing user id
    """
    vendor_booking_tool_object_permissions = {
        # 'GET': (permission_profile_details,),
        'PUT': (permission_user_detail_edit,),
        'PATCH': (permission_user_detail_edit,),
        'DELETE': (permission_user_detail_delete,)
    }
    permission_classes = (CozentusPermission,)
    serializer_class = UserEditSerializer
    queryset = User.objects.filter()

    def perform_update(self, serializer):
        serializer.save(modified_by=self.request.user.id,
                        modified_on=datetime.now(timezone.utc))

    def perform_destroy(self, instance):
        instance.status = False
        instance.is_deleted = True
        instance.save()


class Auth0PasswordResetApi(GenericAPIView):
    """
    POST /forgot-password/ - Sends Auth0 password reset email.
    Auth0 handles the reset page by default.
    """
    print('1')
    permission_classes = (AllowAny,)
    print('2')
    serializer_class = Auth0PasswordResetSerializer
    print('3')

    def post(self, request):
        print('4')
        serializer = self.serializer_class(data=request.data)
        serializer.is_valid(raise_exception=True)

        email = serializer.validated_data["email"]
        auth0_domain = config("AUTH0_DOMAIN")
        client_id = config("AUTH0_CLIENT_ID")  # ← REGULAR CLIENT ID, NOT M2M
        connection = config("AUTH0_DB_CONNECTION")

        url = f"https://{auth0_domain}/dbconnections/change_password"
        payload = {
            "client_id": client_id,  # ← Regular App client_id required
            "email": email,
            "connection": connection
        }
        print('5')
        headers = {"Content-Type": "application/json"}

        print(f"🔍 Request: {url}")
        print(f"🔍 Payload: {payload}")

        response = requests.post(url, json=payload, headers=headers, timeout=10)
        print(f"🔍 Response: {response.status_code} - {response.text}")

        if response.status_code == 200:
            print('6')
            return Response({"message": "Password reset email sent!"}, status=status.HTTP_200_OK)
        return Response({"message": "Failed", "error": response.text}, status=status.HTTP_400_BAD_REQUEST)

    # def post(self, request):
    #     serializer = self.serializer_class(data=request.data)
    #     serializer.is_valid(raise_exception=True)
    #
    #     email = serializer.validated_data["email"]
    #     auth0_domain = config("AUTH0_DOMAIN")
    #     client_id = config("AUTH0_CLIENT_ID")
    #     # client_id = config("AUTH0_M2M_CLIENT_ID")
    #     connection = config("AUTH0_DB_CONNECTION")
    #
    #     url = f"https://{auth0_domain}/dbconnections/change_password"
    #     payload = {
    #         "client_id": client_id,
    #         "email": email,
    #         "connection": connection
    #     }
    #     headers = {"Content-Type": "application/json"}
    #     print('paylodddddd    ', payload)
    #     try:
    #         print('1')
    #         response = requests.post(url, json=payload, headers=headers, timeout=10)
    #         print('2', response)
    #         if response.status_code == 200:
    #             print('3')
    #             return Response(
    #                 {"message": "Password reset email sent. Check your inbox (and spam)."},
    #                 status=status.HTTP_200_OK
    #             )
    #         print('4')
    #         return Response(
    #             {"message": "Failed to send email.", "error": response.text},
    #             status=status.HTTP_400_BAD_REQUEST
    #         )
    #
    #     except requests.exceptions.RequestException as e:
    #         return Response(
    #             {"message": "Service unavailable.", "error": str(e)},
    #             status=status.HTTP_503_SERVICE_UNAVAILABLE
    #         )


class Auth0PasswordResetConfirmApi(GenericAPIView):
    permission_classes = (AllowAny,)
    serializer_class = Auth0PasswordResetConfirmSerializer

    def post(self, request):
        serializer = self.serializer_class(data=request.data)
        serializer.is_valid(raise_exception=True)

        email = serializer.validated_data["email"]
        new_password = serializer.validated_data["new_password"]
        print(f"🔍 Resetting: {email}")

        # Get token with better error details
        mgmt_token = self._get_management_token()
        if not mgmt_token:
            return Response({
                "message": "M2M token failed",
                "fix": "Check Auth0 Dashboard: Scopes 'update:users', Audience '/api/v2/', Client Credentials enabled"
            }, status=status.HTTP_503_SERVICE_UNAVAILABLE)

        auth0_domain = config("AUTH0_DOMAIN")
        headers = {"Authorization": f"Bearer {mgmt_token}", "Content-Type": "application/json"}

        # Find user in Auth0
        user_url = f"https://{auth0_domain}/api/v2/users-by-email?email={email}"
        user_resp = requests.get(user_url, headers=headers)

        if user_resp.status_code != 200:
            return Response({
                "message": "User not found in Auth0",
                "debug": user_resp.text[:200]
            }, status=status.HTTP_404_NOT_FOUND)

        users = user_resp.json()
        if not users:
            return Response({"message": "No user found in Auth0"}, status=status.HTTP_404_NOT_FOUND)

        user_id = users[0]["user_id"]

        # Update Auth0 password
        connection = config("AUTH0_DB_CONNECTION")
        patch_url = f"https://{auth0_domain}/api/v2/users/{user_id}"
        patch_payload = {"password": new_password, "connection": connection}
        patch_resp = requests.patch(patch_url, json=patch_payload, headers=headers)

        if patch_resp.status_code != 200:
            return Response({
                "message": "Auth0 password update failed",
                "error": patch_resp.text[:200]
            }, status=status.HTTP_400_BAD_REQUEST)

        # ✅ SYNC LOCAL DJANGO PASSWORD
        try:
            django_user = User.objects.get(email=email)
            django_user.set_password(new_password)
            django_user.last_login = timezone.now()
            django_user.save(update_fields=['password', 'last_login'])
            logging.info(f"Local sync complete for {email}")
        except User.DoesNotExist:
            logging.warning(f"No local Django user found for {email}")

        return Response({
            "message": "✅ Password reset successfully! Synced with local database."
        }, status=status.HTTP_200_OK)

    def _get_management_token(self):
        auth0_domain = config("AUTH0_DOMAIN")
        m2m_client_id = config("AUTH0_M2M_CLIENT_ID")
        m2m_client_secret = config("AUTH0_M2M_CLIENT_SECRET")

        url = f"https://{auth0_domain}/oauth/token"
        payload = {
            "grant_type": "client_credentials",
            "client_id": m2m_client_id,
            "client_secret": m2m_client_secret,
            "audience": f"https://{auth0_domain}/api/v2/",
            "scope": "read:users update:users"
        }

        resp = requests.post(url, json=payload, timeout=10)
        print(f"🔍 TOKEN STATUS: {resp.status_code}")
        if resp.status_code == 200:
            token = resp.json()["access_token"]
            print("✅ TOKEN SUCCESS")
            return token
        print(f"🔍 TOKEN ERROR: {resp.text}")
        return None


# class Auth0PasswordResetConfirmApi(GenericAPIView):
#     permission_classes = (AllowAny,)
#     serializer_class = Auth0PasswordResetConfirmSerializer
#
#     def post(self, request):
#         serializer = self.serializer_class(data=request.data)
#         serializer.is_valid(raise_exception=True)
#
#         email = serializer.validated_data["email"]
#         new_password = serializer.validated_data["new_password"]
#         print(f"🔍 Resetting: {email}")
#
#         # Get token with better error details
#         mgmt_token = self._get_management_token()
#         if not mgmt_token:
#             return Response({
#                 "message": "M2M token failed",
#                 "fix": "Check Auth0 Dashboard: Scopes 'update:users', Audience '/api/v2/', Client Credentials enabled"
#             }, status=status.HTTP_503_SERVICE_UNAVAILABLE)
#
#
#         auth0_domain = config("AUTH0_DOMAIN")
#         headers = {"Authorization": f"Bearer {mgmt_token}", "Content-Type": "application/json"}
#
#         user_url = f"https://{auth0_domain}/api/v2/users-by-email?email={email}"
#         user_resp = requests.get(user_url, headers=headers)
#
#         if user_resp.status_code != 200:
#             return Response({
#                 "message": "User not found",
#                 "debug": user_resp.text[:200]  # Truncate for security
#             }, status=status.HTTP_404_NOT_FOUND)
#
#         users = user_resp.json()
#         if not users:
#             return Response({"message": "No user found"}, status=status.HTTP_404_NOT_FOUND)
#
#         user_id = users[0]["user_id"]
#
#         connection = config("AUTH0_DB_CONNECTION")
#         patch_url = f"https://{auth0_domain}/api/v2/users/{user_id}"
#         patch_payload = {"password": new_password, "connection": connection}
#         patch_resp = requests.patch(patch_url, json=patch_payload, headers=headers)
#
#         if patch_resp.status_code == 200:
#             return Response({"message": "✅ Password reset successfully!"})
#         return Response({
#             "message": "Reset failed",
#             "error": patch_resp.text[:200]
#         }, status=status.HTTP_400_BAD_REQUEST)
#
#     def _get_management_token(self):
#         auth0_domain = config("AUTH0_DOMAIN")
#         m2m_client_id = config("AUTH0_M2M_CLIENT_ID")
#         m2m_client_secret = config("AUTH0_M2M_CLIENT_SECRET")
#
#         url = f"https://{auth0_domain}/oauth/token"
#         payload = {
#             "grant_type": "client_credentials",
#             "client_id": m2m_client_id,
#             "client_secret": m2m_client_secret,
#             "audience": f"https://{auth0_domain}/api/v2/",
#             "scope": "read:users update:users"  # ← THIS LINE FIXES 403
#         }
#
#         resp = requests.post(url, json=payload, timeout=10)
#         print(f"🔍 TOKEN STATUS: {resp.status_code}")
#         print(f"🔍 TOKEN ERROR: {resp.text}")
#
#         if resp.status_code == 200:
#             token = resp.json()["access_token"]
#             print("✅ TOKEN SUCCESS")
#             return token
#
#         return None


# class Auth0PasswordResetConfirmApi(GenericAPIView):
#     permission_classes = (AllowAny,)
#     serializer_class = Auth0PasswordResetConfirmSerializer
#
#     def _get_management_token(self):
#         """Get M2M token for Management API"""
#         auth0_domain = config("AUTH0_DOMAIN")
#         url = f"https://{auth0_domain}/oauth/token"
#         payload = {
#             "grant_type": "client_credentials",
#             "client_id": config("AUTH0_M2M_CLIENT_ID"),  # MUST be M2M app
#             "client_secret": config("AUTH0_M2M_CLIENT_SECRET"),
#             "audience": f"https://{auth0_domain}/api/v2/"
#         }
#
#         print(f"🔍 M2M DEBUG - Domain: {auth0_domain}")
#         print(f"🔍 M2M DEBUG - Client ID: {config('AUTH0_M2M_CLIENT_ID')[:10]}...")
#         print(f"🔍 M2M DEBUG - Payload: {payload}")
#
#         resp = requests.post(url, json=payload, timeout=10)
#         print(f"🔍 M2M Response Status: {resp.status_code}")
#         print(f"🔍 M2M Response Body: {resp.text}")
#
#         if resp.status_code == 200:
#             return resp.json()["access_token"]
#         return None
#
#     def post(self, request):
#         serializer = self.serializer_class(data=request.data)
#         serializer.is_valid(raise_exception=True)
#
#         # ✅ FIXED: Use validated_data for BOTH
#         email = serializer.validated_data["email"]  # Not request.data.get()
#         new_password = serializer.validated_data["new_password"]
#
#         print(f"Resetting password for: {email}")
#
#         # Get Management API token
#         mgmt_token = self._get_management_token()
#         if not mgmt_token:
#             return Response({"message": "Auth0 service error."}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
#
#         # ✅ FIXED: Use config() everywhere
#         auth0_domain = config("AUTH0_DOMAIN")
#         headers = {"Authorization": f"Bearer {mgmt_token}", "Content-Type": "application/json"}
#
#         # Get user ID by email
#         user_url = f"https://{auth0_domain}/api/v2/users-by-email?email={email}"
#         user_resp = requests.get(user_url, headers=headers)
#         print(f"User search: {user_resp.status_code}")
#
#         if user_resp.status_code != 200 or not user_resp.json():
#             return Response({"message": "User not found in Auth0."}, status=status.HTTP_404_NOT_FOUND)
#
#         user_id = user_resp.json()[0]["user_id"]
#         connection = config("AUTH0_DB_CONNECTION")
#
#         # Update password
#         patch_url = f"https://{auth0_domain}/api/v2/users/{user_id}"
#         patch_payload = {"password": new_password, "connection": connection}
#         patch_resp = requests.patch(patch_url, json=patch_payload, headers=headers)
#
#         print(f"Patch response: {patch_resp.status_code} - {patch_resp.text}")
#
#         if patch_resp.status_code == 200:
#             return Response({"message": "Password reset successfully."}, status=status.HTTP_200_OK)
#         return Response({
#             "message": "Reset failed.",
#             "error": patch_resp.text
#         }, status=status.HTTP_400_BAD_REQUEST)
#
#     # def _get_management_token(self):
#     #     """Get M2M token for Management API"""
#     #     auth0_domain = config("AUTH0_DOMAIN")  # ✅ FIXED
#     #     url = f"https://{auth0_domain}/oauth/token"
#     #     payload = {
#     #         "grant_type": "client_credentials",
#     #         "client_id": config("AUTH0_CLIENT_ID"),  # ✅ FIXED: M2M client
#     #         "client_secret": config("AUTH0_M2M_CLIENT_SECRET"),
#     #         "audience": f"https://{auth0_domain}/api/v2/"
#     #     }
#     #     print('M2M payload:', payload)
#     #     resp = requests.post(url, json=payload, timeout=10)
#     #     print(f"M2M token status: {resp.status_code}")
#     #
#     #     if resp.status_code == 200:
#     #         return resp.json()["access_token"]
#     #     print(f"M2M failed: {resp.text}")
#     #     return None
#     def post(self, request):
#         serializer = self.serializer_class(data=request.data)
#         serializer.is_valid(raise_exception=True)
#
#         email = serializer.validated_data["email"]
#         new_password = serializer.validated_data["new_password"]
#
#         # TEMP: Skip M2M - just check if user exists
#         auth0_domain = config("AUTH0_DOMAIN")
#         print(f"✅ User: {email} | Domain: {auth0_domain}")
#         return Response({"message": "User found, M2M token needed next"}, status=200)
#

class UserJsonDataAPI(GenericAPIView):
    permission_classes = (CozentusPermission,)
    serializer_class = UserSerializers

    @staticmethod
    def get(request):
        queryset = User.objects.values('id', 'first_name', 'last_name')
        user_dict = {user['id']: f"{user['first_name']} {user['last_name']}".strip() for user in queryset}
        return Response({"count": len(user_dict), "results": user_dict}, status=status.HTTP_200_OK)


class UserUpdateIsSuperUserApi(UpdateAPIView):
    permission_classes = (CozentusPermission,)
    vendor_booking_tool_object_permissions = {"SUPER_USER": "Super User Status Updated!"}
    serializer_class = UpdateSuperUserSerializer
    queryset = User.objects.all()

    def perform_update(self, serializer):
        serializer.save(modified_by=self.request.user.id, modified_on=datetime.now(timezone.utc))


class UserProfileAccessApi(GenericAPIView):
    permission_classes = (CozentusPermission,)
    serializer_class = UserSerializers

    def get(self, request, user_id):
        try:
            # Fetch the user profile
            profile = User.objects.get(id=user_id)
            if not profile:
                return Response({"error": "User not found."}, status=status.HTTP_404_NOT_FOUND)

            # Fetch application and role ids
            user_roles = UserRole.objects.filter(user=profile)
            role_ids = user_roles.values_list("role__id", flat=True)

            # Prepare response data
            data = []

            return Response(data, status=status.HTTP_200_OK)

        except User.DoesNotExist:
            return Response({"error": "User not found."}, status=status.HTTP_404_NOT_FOUND)


# ---------------------------------------only for test view to views.py -------------------


# Add these imports at the top if not already present
from rest_framework.decorators import api_view
from rest_framework.response import Response
from .utility import create_user_in_auth0  # adjust path if needed

from rest_framework.decorators import api_view
from rest_framework.response import Response
from django.conf import settings
from decouple import config
from .utility import create_user_in_auth0
import logging


@api_view(['POST'])
def test_auth0(request):
    try:
        # Load directly from .env - bypasses Django settings
        AUTH0_DOMAIN = config('AUTH0_DOMAIN')
        AUTH0_M2M_CLIENT_ID = config('AUTH0_M2M_CLIENT_ID')
        AUTH0_M2M_CLIENT_SECRET = config('AUTH0_M2M_CLIENT_SECRET')

        logging.info(f"AUTH0 loaded: Domain={AUTH0_DOMAIN}, ClientID={AUTH0_M2M_CLIENT_ID[:10]}...")

    except Exception as e:
        return Response(
            {"debug_error": f"Cannot load .env: {str(e)}", "hint": "Check .env file exists with AUTH0_* vars"},
            status=500)

    try:
        user_id = create_user_in_auth0(
            email="test-auth0-456@example.com",
            password="TestPass123!",
            first_name="Test",
            last_name="User"
        )
        return Response({"success": True, "user_id": user_id})
    except Exception as e:
        return Response({"error": str(e)}, status=400)
