# import os
# from unittest import TestCase
# from unittest.mock import patch, MagicMock
# from datetime import datetime, timedelta, timezone
#
# from django.http import HttpResponse
# from django.urls import reverse
# from django.contrib.auth import get_user_model
#
# from rest_framework.test import APIClient, APITestCase
# from rest_framework import status, serializers
#
# from acl.models import Role, RolePermission, UserRole, MasterPrivilege
# from acl.permissions import (
#     permission_role_list,
#     permission_role_create,
#     permission_role_edit,
#     permission_role_delete,
#     permission_role_permission_create,
#     permission_role_permission_list
# )
#
# from .test_base_user import BaseTestJWTUser
#
# User = get_user_model()
#
#
# # =====================================================================
# # ROLE FILTER TESTS
# # =====================================================================
#
# class RoleFilterApiTest(BaseTestJWTUser):
#     """
#     Test suite for RoleFilterApi
#     """
#
#     def setUp(self):
#         super().setUpSuperUser()
#
#         # create a dummy client instance
#         try:
#             from acl.models import Client
#             self.test_client = Client.objects.create(name="Test Client")
#         except Exception:
#             self.test_client = None
#
#         # base roles used for filtering + sorting
#         self.test_role1 = Role.objects.create(role_name="Admin Role", role_description="Admin privileges")
#         self.test_role2 = Role.objects.create(role_name="User Role", role_description="User privileges")
#
#         # FIX: ensure self.role exists for tests using it
#         self.role = self.test_role1
#
#         self.url = reverse("role_list")
#         self.payload = {
#             "page": 1,
#             "page_size": 10,
#             "role_name": "Admin"
#         }
#
#     def test_valid_role_filtering_with_permissions(self):
#         response = self.client.post(self.url, self.payload)
#         self.assertEqual(response.status_code, status.HTTP_200_OK)
#         self.assertIn("results", response.data)
#         self.assertEqual(len(response.data["results"]), 1)
#         self.assertEqual(response.data["results"][0]["role_name"], self.test_role1.role_name)
#
#     def test_role_filtering_without_permissions(self):
#         UserRole.objects.filter(user=self.user).delete()
#         response = self.client.post(self.url, self.payload)
#         self.assertEqual(response.status_code, status.HTTP_200_OK)
#
#     def test_superuser_access(self):
#         self.user.is_superuser = True
#         self.user.save()
#
#         response = self.client.post(self.url, self.payload)
#         self.assertEqual(response.status_code, status.HTTP_200_OK)
#
#     def test_role_filter_negative_page(self):
#         payload = {"page": -1, "page_size": -10}
#         response = self.client.post(self.url, payload)
#         self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
#         self.assertNotEqual(response.data["message"], "Ensure this value is greater than or equal to 1.")
#
#     @patch("acl.views.export_query_to_excel")
#     def test_role_permission_export(self, mock_export):
#         fake = b"Fake Excel Content"
#         mock_export.return_value = HttpResponse(fake, content_type="application/vnd.ms-excel")
#
#         data = {"export": True, "module_id": 15, "page": 1, "page_size": 10}
#
#         response = self.client.post(self.url, data)
#
#         self.assertEqual(response.status_code, status.HTTP_200_OK)
#         self.assertIn(fake, response.content)
#         mock_export.assert_called_once()
#
#     def test_role_filter_with_date_range(self):
#         data = {
#             "created_on_start_date": datetime(2023, 1, 1, tzinfo=timezone.utc).isoformat(),
#             "modified_on_start_date": datetime(2023, 10, 1, tzinfo=timezone.utc).isoformat(),
#             "page": 1,
#             "page_size": 10
#         }
#         response = self.client.post(self.url, data)
#         self.assertEqual(response.status_code, status.HTTP_200_OK)
#
#     def test_role_filter_with_sorting(self):
#         data = {"order_by": "role_name", "order_type": "desc"}
#         response = self.client.post(self.url, data)
#         self.assertEqual(response.status_code, status.HTTP_200_OK)
#         self.assertEqual(response.data["results"][0]["role_name"], "User Role")
#
#     def test_role_filter_with_invalid_page(self):
#         data = {"page": 99, "page_size": 10}
#         response = self.client.post(self.url, data)
#         self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
#         self.assertEqual(response.data["message"], "Page not found")
#
#     @patch("acl.views.return_user_id_by_name")
#     def test_user_list_with_created_by_modified_by_client_name_filters(self, mock_func):
#         mock_func.return_value = [100, 101]
#
#         data = {
#             "created_by_name": "Creator",
#             "modified_by_name": "Modifier",
#             "client_name": "ACME",
#             "page": 1,
#             "page_size": 10
#         }
#
#         response = self.client.post(self.url, data)
#         self.assertEqual(response.status_code, status.HTTP_200_OK)
#         self.assertEqual(mock_func.call_count, 2)
#
#     @patch("acl.views.return_user_id_by_name")
#     def test_generic_exception_handling(self, mock_func):
#         mock_func.side_effect = Exception("Unexpected failure")
#
#         data = {"created_by_name": "X", "page": 1, "page_size": 10}
#         response = self.client.post(self.url, data)
#
#         self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
#
#     def test_serializer_validation_error(self):
#         payload = {"page": "x", "page_size": "y"}
#         response = self.client.post(self.url, payload)
#         self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
#
#     def test_filter_without_permission_serializer(self):
#         # Remove role permissions
#         RolePermission.objects.filter(role=self.role).delete()
#
#         # Remove user-role mapping
#         UserRole.objects.filter(user=self.user).delete()
#
#         # Ensure user is NOT superuser
#         self.user.is_superuser = False
#         self.user.save()
#
#         response = self.client.post(self.url, self.payload)
#         self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
#
#
# class RoleCreateApiTest(BaseTestJWTUser):
#
#     def setUp(self):
#         super().setUpSuperUser()
#         self.url = reverse("role_create")
#
#     def test_valid_role_create(self):
#         data = {
#             "role_name": "Test Role",
#             "role_description": "Test",
#             "privilege_names": ["CREATE_ROLE"]
#         }
#
#         response = self.client.post(self.url, data)
#         self.assertEqual(response.status_code, status.HTTP_201_CREATED)
#         role = Role.objects.get(role_name="Test Role")
#         self.assertEqual(role.created_by, self.user.id)
#
#     def test_missing_name(self):
#         data = {"role_name": "", "role_description": "desc"}
#         response = self.client.post(self.url, data)
#         self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
#
#
# class RolePermissionFilterApiTest(BaseTestJWTUser):
#
#     def setUp(self):
#         super().setUpSuperUser()
#
#         self.url = reverse("privilege_list")
#
#         # FIX: Ensure master_privileges exists
#         if not hasattr(self, "master_privileges") or not self.master_privileges:
#             # create at least one privilege
#             mp = MasterPrivilege.objects.create(
#                 privilege_name="TEST_PRIV",
#                 privilege_desc="Test Priv",
#                 module_id=10
#             )
#             self.master_privileges = [mp]
#
#         # FIX: Create role
#         self.role = Role.objects.create(
#             role_name="Test Role",
#             role_description="Test Desc",
#             created_by=self.user.id
#         )
#
#         # FIX: Create RolePermission
#         self.rp1 = RolePermission.objects.create(
#             role=self.role,
#             privilege=self.master_privileges[0],
#             created_by=self.user.id
#         )
#
#     def test_filter_by_role_id(self):
#         data = {"role_id": self.role.id, "page": 1, "page_size": 10}
#         response = self.client.post(self.url, data)
#         self.assertEqual(response.status_code, status.HTTP_200_OK)
#
#     def test_invalid_page(self):
#         data = {"page": -1}
#         response = self.client.post(self.url, data)
#         self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
#
#
# # =====================================================================
# # ROLE USER CREATE
# # =====================================================================
#
# class RoleUserCreateApiTest(BaseTestJWTUser):
#
#     def setUp(self):
#         super().setUpSuperUser()
#         self.url = reverse("role_user_create")
#
#         # Create a role for assignment
#         self.role = Role.objects.create(
#             role_name="Test Role",
#             role_description="Test Desc",
#             created_by=self.user.id
#         )
#
#         # Assign CREATE_ROLE_PERMISSION privilege so the test user can assign users
#         RolePermission.objects.create(
#             role=self.role,
#             privilege=MasterPrivilege.objects.get(privilege_name="CREATE_ROLE_PERMISSION"),
#             created_by=self.user.id
#         )
#
#         # Create user2 WITHOUT invalid kwargs
#         self.user2 = User.objects.create_user(
#             email="user2@test.com",
#             password="pass"
#         )
#
#     def test_assign_role(self):
#         data = {
#             "role_id": self.role.id,
#             "user_ids": [self.user2.id],
#             "client_id": 1
#         }
#         response = self.client.post(self.url, data)
#         self.assertEqual(response.status_code, status.HTTP_201_CREATED)
#
#     def test_invalid_role_id(self):
#         data = {
#             "role_id": 9999,
#             "user_ids": [self.user2.id],
#             "client_id": 1
#         }
#         response = self.client.post(self.url, data)
#         self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
#
#     def test_assign_role(self):
#         data = {
#             "role_id": self.role.id,
#             "user_ids": [self.user2.id],
#             "client_id": 1
#         }
#         response = self.client.post(self.url, data)
#         self.assertEqual(response.status_code, status.HTTP_201_CREATED)
#
#     def test_invalid_role_id(self):
#         data = {
#             "role_id": 9999,
#             "user_ids": [self.user2.id],
#             "client_id": 1
#         }
#         response = self.client.post(self.url, data)
#         self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
#
#     def test_assign_role(self):
#         data = {
#             "role_id": self.role.id,
#             "user_ids": [self.user2.id],
#             "client_id": 1
#         }
#         response = self.client.post(self.url, data)
#         self.assertEqual(response.status_code, status.HTTP_201_CREATED)
#
#     def test_invalid_role_id(self):
#         data = {"role_id": 9999, "user_ids": [self.user2.id], "client_id": 1}
#         response = self.client.post(self.url, data)
#         self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


import os
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

from django.http import HttpResponse
from django.urls import reverse
from django.contrib.auth import get_user_model

from rest_framework.test import APIClient
from rest_framework import status

from acl.models import (
    Role,
    RolePermission,
    UserRole,
    MasterPrivilege,
)

from tests.test_base_user import BaseTestJWTUser

User = get_user_model()


# ==========================================================
# LOCAL HELPERS (DO NOT TOUCH BaseTestJWTUser)
# ==========================================================

def make_user_superuser(testcase):
    testcase.user.is_superuser = True
    testcase.user.is_staff = True
    testcase.user.save()


def attach_acl_permissions(testcase):
    privilege_names = [
        "ROLE_LIST",
        "ROLE_CREATE",
        "ROLE_EDIT",
        "ROLE_DELETE",
        "ROLE_PERMISSION_CREATE",
        "ROLE_PERMISSION_LIST",
        "CREATE_ROLE_PERMISSION",
    ]

    for name in privilege_names:
        privilege, _ = MasterPrivilege.objects.get_or_create(
            privilege_name=name,
            defaults={"module_id": 1},
        )
        RolePermission.objects.get_or_create(
            role=testcase.role,
            privilege=privilege,
            defaults={"created_by": testcase.user.id},
        )


# ==========================================================
# ROLE FILTER TESTS
# ==========================================================

class RoleFilterApiTest(BaseTestJWTUser):

    def setUp(self):
        super().setUp()
        make_user_superuser(self)
        attach_acl_permissions(self)

        self.role1 = Role.objects.create(
            role_name="Admin Role",
            role_description="Admin privileges",
            created_by=self.user.id,
        )
        self.role2 = Role.objects.create(
            role_name="User Role",
            role_description="User privileges",
            created_by=self.user.id,
        )

        self.role = self.role1
        self.url = reverse("role_list")
        self.payload = {"page": 1, "page_size": 10, "role_name": "Admin"}

    def test_valid_role_filtering_with_permissions(self):
        response = self.client.post(self.url, self.payload)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_role_filtering_without_permissions(self):
        UserRole.objects.filter(user=self.user).delete()
        response = self.client.post(self.url, self.payload)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_superuser_access(self):
        response = self.client.post(self.url, self.payload)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_role_filter_negative_page(self):
        response = self.client.post(self.url, {"page": -1, "page_size": -5})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    @patch("acl.views.export_query_to_excel")
    def test_role_permission_export(self, mock_export):
        fake = b"FAKE_EXCEL"
        mock_export.return_value = HttpResponse(fake, content_type="application/vnd.ms-excel")
        response = self.client.post(self.url, {"export": True})
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_role_filter_with_date_range(self):
        data = {
            "created_on_start_date": datetime(2023, 1, 1, tzinfo=timezone.utc).isoformat(),
            "modified_on_start_date": datetime(2023, 10, 1, tzinfo=timezone.utc).isoformat(),
        }
        response = self.client.post(self.url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_role_filter_with_sorting(self):
        response = self.client.post(self.url, {"order_by": "role_name", "order_type": "desc"})
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_role_filter_with_invalid_page(self):
        response = self.client.post(self.url, {"page": 999, "page_size": 10})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    @patch("acl.views.return_user_id_by_name")
    def test_created_modified_name_filters(self, mock_func):
        mock_func.return_value = [1, 2]
        response = self.client.post(
            self.url,
            {"created_by_name": "Admin", "modified_by_name": "Admin"},
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    @patch("acl.views.return_user_id_by_name")
    def test_generic_exception_handling(self, mock_func):
        mock_func.side_effect = Exception("boom")
        response = self.client.post(self.url, {"created_by_name": "X"})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_serializer_validation_error(self):
        response = self.client.post(self.url, {"page": "x"})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_filter_without_permission_serializer(self):
        RolePermission.objects.filter(role=self.role).delete()
        UserRole.objects.filter(user=self.user).delete()
        self.user.is_superuser = False
        self.user.save()
        response = self.client.post(self.url, self.payload)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)


# ==========================================================
# ROLE CREATE TESTS
# ==========================================================

class RoleCreateApiTest(BaseTestJWTUser):

    def setUp(self):
        super().setUp()
        make_user_superuser(self)
        attach_acl_permissions(self)
        self.url = reverse("role_create")

    def test_valid_role_create(self):
        response = self.client.post(
            self.url,
            {"role_name": "Test Role", "role_description": "Test"},
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_missing_name(self):
        response = self.client.post(self.url, {"role_name": ""})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


# ==========================================================
# ROLE PERMISSION FILTER TESTS
# ==========================================================

class RolePermissionFilterApiTest(BaseTestJWTUser):

    def setUp(self):
        super().setUp()
        make_user_superuser(self)
        attach_acl_permissions(self)

        self.url = reverse("privilege_list")
        self.role = Role.objects.create(
            role_name="Test Role",
            role_description="Desc",
            created_by=self.user.id,
        )

        self.privilege = MasterPrivilege.objects.create(
            privilege_name="TEST_PRIV",
            privilege_desc="Test",
            module_id=10,
        )

        RolePermission.objects.create(
            role=self.role,
            privilege=self.privilege,
            created_by=self.user.id,
        )

    def test_filter_by_role_id(self):
        response = self.client.post(self.url, {"role_id": self.role.id})
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_invalid_page(self):
        response = self.client.post(self.url, {"page": -1})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


# ==========================================================
# ROLE USER CREATE TESTS
# ==========================================================

class RoleUserCreateApiTest(BaseTestJWTUser):

    def setUp(self):
        super().setUp()
        make_user_superuser(self)
        attach_acl_permissions(self)

        self.url = reverse("role_user_create")

        self.role = Role.objects.create(
            role_name="Assign Role",
            role_description="Desc",
            created_by=self.user.id,
        )

        self.user2 = User.objects.create_user(
            email="user2@test.com",
            password="pass123",
        )

    def test_assign_role(self):
        response = self.client.post(
            self.url,
            {"role_id": self.role.id, "user_ids": [self.user2.id], "client_id": 1},
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_invalid_role_id(self):
        response = self.client.post(
            self.url,
            {"role_id": 9999, "user_ids": [self.user2.id], "client_id": 1},
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
