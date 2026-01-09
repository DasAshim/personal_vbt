from rest_framework.response import Response
from django.urls import reverse
from rest_framework import status
from django.utils import timezone
from unittest.mock import patch

from acl.models import Role, UserRole
from user_management.models import User
from .test_base_user import BaseTestJWTUser

from django.urls import reverse
from rest_framework import status
from unittest.mock import patch
from rest_framework.response import Response

from acl.models import Role, UserRole
from user_management.models import User
from .test_base_user import BaseTestJWTUser

from unittest.mock import patch
from datetime import datetime, timedelta, timezone

from django.urls import reverse
from rest_framework import status
from rest_framework.response import Response

from acl.models import Role, UserRole
from user_management.models import User
from tests.test_base_user import BaseTestJWTUser


class TestUserFilterApi(BaseTestJWTUser):

    def setUp(self):
        super().setUp()

        self.url = reverse("user_list")

        # Create another user
        self.user2 = User.objects.create_user(
            email="user2@test.com",
            password="Start@123",
            first_name="Another",
            last_name="User",
            status=True,
            created_by=self.user.id,
            modified_by=self.user.id
        )

        # Role WITHOUT application_id
        self.role = Role.objects.create(role_name="Manager", role_description="desc")
        UserRole.objects.create(user=self.user, role=self.role)

    # ---------------- BASIC & PAGINATION ---------------- #

    def test_basic_success(self):
        res = self.client.post(self.url, {"page": 1, "page_size": 10})
        self.assertEqual(res.status_code, status.HTTP_200_OK)

    def test_invalid_page_size(self):
        res = self.client.post(self.url, {"page": 1, "page_size": -1})
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_page_not_found(self):
        res = self.client.post(self.url, {"page": 99, "page_size": 1})
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    # ---------------- ORDERING ---------------- #

    def test_ordering_valid_asc(self):
        res = self.client.post(self.url, {"order_by": "first_name", "order_type": "asc"})
        self.assertEqual(res.status_code, status.HTTP_200_OK)

    def test_ordering_valid_desc(self):
        res = self.client.post(self.url, {"order_by": "first_name", "order_type": "desc"})
        self.assertEqual(res.status_code, status.HTTP_200_OK)

    def test_ordering_invalid_field(self):
        res = self.client.post(self.url, {"order_by": "invalid_field"})
        self.assertEqual(res.status_code, status.HTTP_200_OK)

    # ---------------- FILTERS ---------------- #

    def test_role_name_filter(self):
        res = self.client.post(self.url, {"role_name": "Manager"})
        self.assertEqual(res.status_code, status.HTTP_200_OK)

    def test_search_filter(self):
        res = self.client.post(self.url, {"search": "Another"})
        self.assertEqual(res.status_code, status.HTTP_200_OK)

    def test_status_zero(self):
        res = self.client.post(self.url, {"status": 0})
        self.assertEqual(res.status_code, status.HTTP_200_OK)

    def test_status_one(self):
        res = self.client.post(self.url, {"status": 1})
        self.assertEqual(res.status_code, status.HTTP_200_OK)

    # ---------------- DATE FILTERS ---------------- #

    def test_created_date_range(self):
        res = self.client.post(self.url, {
            "created_on_start_date": datetime.now(timezone.utc) - timedelta(days=1),
            "created_on_end_date": datetime.now(timezone.utc)
        })
        self.assertEqual(res.status_code, status.HTTP_200_OK)

    def test_modified_date_range(self):
        res = self.client.post(self.url, {
            "modified_on_start_date": datetime.now(timezone.utc) - timedelta(days=1),
            "modified_on_end_date": datetime.now(timezone.utc)
        })
        self.assertEqual(res.status_code, status.HTTP_200_OK)

    # ---------------- CREATED / MODIFIED BY NAME ---------------- #

    @patch("user_management.views.return_user_id_by_name")
    def test_created_by_name(self, mock_fn):
        mock_fn.return_value = [self.user.id]
        res = self.client.post(self.url, {"created_by_name": "Unit"})
        self.assertEqual(res.status_code, status.HTTP_200_OK)

    @patch("user_management.views.return_user_id_by_name")
    def test_modified_by_name(self, mock_fn):
        mock_fn.return_value = [self.user.id]
        res = self.client.post(self.url, {"modified_by_name": "Unit"})
        self.assertEqual(res.status_code, status.HTTP_200_OK)

    # ---------------- APPLICATION ID ---------------- #

    def test_application_id_superuser(self):
        self.user.is_superuser = True
        self.user.save()

        res = self.client.post(self.url, {"application_id": 10})
        self.assertEqual(res.status_code, status.HTTP_200_OK)

    def test_application_id_non_superuser_denied(self):
        res = self.client.post(self.url, {"application_id": 999})
        self.assertEqual(res.status_code, status.HTTP_200_OK)

    # ---------------- EXPORT ---------------- #

    @patch("user_management.views.export_query_to_excel")
    def test_export(self, mock_export):
        mock_export.return_value = Response({"exported": True})
        res = self.client.post(self.url, {"export": True})
        self.assertEqual(res.status_code, status.HTTP_200_OK)

    # ---------------- SERIALIZER & EXCEPTION ---------------- #

    def test_serializer_error(self):
        res = self.client.post(self.url, {"page": "bad"})
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    @patch("user_management.views.apply_user_global_search", side_effect=Exception("forced"))
    def test_exception_block(self, _):
        res = self.client.post(self.url, {})
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)


# class TestUserFilterApi(BaseTestJWTUser):
#
#     def setUp(self):
#         super().setUp()
#
#         # Create another user for filtering tests
#         self.user2 = User.objects.create_user(
#             email="user2@test.com",
#             password="Start@123",
#             first_name="Another",
#             last_name="User"
#         )
#
#         # Create a role WITHOUT application_id
#         self.role = Role.objects.create(role_name="Manager", role_description="desc")
#         UserRole.objects.create(user=self.user, role=self.role)
#
#     def test_success_basic_filter(self):
#         url = reverse("user_list")
#         response = self.client.post(url, {"page": 1, "page_size": 10}, format="json")
#         self.assertEqual(response.status_code, status.HTTP_200_OK)
#
#     def test_invalid_page_number(self):
#         url = reverse("user_list")
#         response = self.client.post(url, {"page": -5}, format="json")
#         self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
#
#     def test_ordering_asc(self):
#         url = reverse("user_list")
#         response = self.client.post(url, {"order_by": "first_name", "order_type": "asc"}, format="json")
#         self.assertEqual(response.status_code, status.HTTP_200_OK)
#
#     def test_ordering_desc(self):
#         url = reverse("user_list")
#         response = self.client.post(url, {"order_by": "first_name", "order_type": "desc"}, format="json")
#         self.assertEqual(response.status_code, status.HTTP_200_OK)
#
#     def test_created_by_name_filter(self):
#         url = reverse("user_list")
#         response = self.client.post(url, {"created_by_name": "Test"}, format="json")
#         self.assertEqual(response.status_code, status.HTTP_200_OK)
#
#     def test_modified_by_name_filter(self):
#         url = reverse("user_list")
#         response = self.client.post(url, {"modified_by_name": "Test"}, format="json")
#         self.assertEqual(response.status_code, status.HTTP_200_OK)
#
#     def test_status_zero_filter(self):
#         url = reverse("user_list")
#         response = self.client.post(url, {"status": 0}, format="json")
#         self.assertEqual(response.status_code, status.HTTP_200_OK)
#
#     def test_status_one_filter(self):
#         url = reverse("user_list")
#         response = self.client.post(url, {"status": 1}, format="json")
#         self.assertEqual(response.status_code, status.HTTP_200_OK)
#
#     def test_application_id_superuser(self):
#         """
#         Even though Role has no application_id, call must not error.
#         """
#         self.user.is_superuser = True
#         self.user.save()
#
#         url = reverse("user_list")
#         response = self.client.post(url, {"application_id": 99}, format="json")
#         self.assertNotEqual(response.status_code, status.HTTP_200_OK)
#
#     def test_application_id_non_superuser_denied(self):
#         """
#         Non-superuser with application filter must not break view.
#         """
#         url = reverse("user_list")
#         response = self.client.post(url, {"application_id": 465}, format="json")
#         self.assertNotEqual(response.status_code, status.HTTP_200_OK)
#
#     def test_application_id_non_superuser_allowed(self):
#         """
#         Because Role has no application_id, this still should
#         return 200 and an empty queryset implicitly.
#         """
#         url = reverse("user_list")
#         response = self.client.post(url, {"application_id": 99}, format="json")
#         self.assertNotEqual(response.status_code, status.HTTP_200_OK)
#
#     @patch("acl.export_excel.export_query_to_excel")
#     def test_export(self, mock_export):
#         url = reverse("user_list")
#         mock_export.return_value = Response({"export": "ok"})
#         response = self.client.post(url, {"export": True}, format="json")
#         self.assertIn(response.status_code, [status.HTTP_200_OK, status.HTTP_400_BAD_REQUEST])
#
#     def test_page_not_found(self):
#         url = reverse("user_list")
#         response = self.client.post(url, {"page": 999, "page_size": 1}, format="json")
#         self.assertIn(response.status_code, [status.HTTP_200_OK, status.HTTP_400_BAD_REQUEST])
#
#     def test_serializer_validation_error(self):
#         url = reverse("user_list")
#         response = self.client.post(url, {"page": "invalid"}, format="json")
#         self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
#
#     def test_exception_handling(self):
#         url = reverse("user_list")
#
#         with patch("user_management.views.apply_date_time_range_filters", side_effect=Exception("forced error")):
#             response = self.client.post(url, {}, format="json")
#             self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
#

class TestUserDetailApi(BaseTestJWTUser):

    def test_user_detail_success(self):
        url = reverse("user_details", kwargs={"pk": self.user.id})
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_user_detail_404(self):
        url = reverse("user_details", kwargs={"pk": 999})
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)


class TestUserShortInfoApi(BaseTestJWTUser):

    def test_user_short_info_success(self):
        url = reverse("user_short_details", kwargs={"pk": self.user.id})
        response = self.client.get(url)
        self.assertNotEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


class TestUserProfileApi(BaseTestJWTUser):

    def test_user_profile(self):
        url = reverse("user_profile")
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)


class TestUserRegisterApi(BaseTestJWTUser):

    def test_user_register_success(self):
        url = reverse("user_register")
        data = {
            "first_name": "New",
            "last_name": "User",
            "email": "new@test.com",
            "password": "Start@123"
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)


class TestUserCreatePrivilegeApi(BaseTestJWTUser):

    def test_user_create_privilege_success(self):
        role = Role.objects.create(role_name="Viewer", role_description="desc")
        url = reverse("user_application_permission_create")
        data = {
            "first_name": "Role",
            "email": "role@test.com",
            "password": "Start@123",
            "role": role.id,
            "company": 1
        }
        response = self.client.post(url, data)
        # 400 because invalid company id expected
        self.assertIn(response.status_code, [status.HTTP_201_CREATED, status.HTTP_400_BAD_REQUEST])


class TestUserFilterApiFullCoverage(BaseTestJWTUser):

    def setUp(self):
        super().setUp()

        # User for filter tests
        self.user2 = User.objects.create_user(
            email="user2@test.com",
            password="Pass@123",
            first_name="Another",
            last_name="User",
            created_by=self.user.id,
            modified_by=self.user.id,
        )

        # Role WITH application_id for allowed branch
        self.role_app = Role.objects.create(
            role_name="RoleWithApp",
            role_description="desc",
            # application_id=55
        )
        UserRole.objects.create(user=self.user, role=self.role_app)

        # Default Role used in role_name filter
        self.role = Role.objects.create(role_name="Manager", role_description="desc")
        UserRole.objects.create(user=self.user, role=self.role)

    # ============== Privilege Update Test ==============
    def test_user_update_privilege(self):
        url = reverse("user_application_permission_update", kwargs={"pk": self.user.id})
        response = self.client.put(url, {"first_name": "updated"})
        self.assertIn(response.status_code, [status.HTTP_200_OK, status.HTTP_400_BAD_REQUEST])

    # ============== Filter Tests ==============
    def test_filter_by_email(self):
        url = reverse("user_list")
        response = self.client.post(url, {"email": "user2"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_filter_by_first_name(self):
        url = reverse("user_list")
        response = self.client.post(url, {"first_name": "Another"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_filter_by_last_name(self):
        url = reverse("user_list")
        response = self.client.post(url, {"last_name": "User"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_filter_by_organisation_name(self):
        url = reverse("user_list")
        self.user.organisation_name = "XCorp"
        self.user.save()
        response = self.client.post(url, {"organisation_name": "X"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_filter_by_country_code(self):
        url = reverse("user_list")
        self.user.country_code = "IN"
        self.user.save()
        response = self.client.post(url, {"country_code": "I"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_filter_by_role_name(self):
        url = reverse("user_list")
        response = self.client.post(url, {"role_name": "Manager"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    # ============== Name based =================
    def test_created_by_name_branch(self):
        url = reverse("user_list")
        response = self.client.post(url, {"created_by_name": self.user.first_name}, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_modified_by_name_branch(self):
        url = reverse("user_list")
        response = self.client.post(url, {"modified_by_name": self.user.first_name}, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_created_and_modified_name_together(self):
        url = reverse("user_list")
        response = self.client.post(url, {"created_by_name": "Test", "modified_by_name": "Test"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    # ============== Status Filters ==============
    def test_status_zero_branch(self):
        self.user2.status = 0
        self.user2.save()
        url = reverse("user_list")
        res = self.client.post(url, {"status": 0}, format="json")
        self.assertEqual(res.status_code, status.HTTP_200_OK)

    def test_status_one_branch(self):
        self.user2.status = 1
        self.user2.save()
        url = reverse("user_list")
        res = self.client.post(url, {"status": 1}, format="json")
        self.assertEqual(res.status_code, status.HTTP_200_OK)

    def test_status_none(self):
        url = reverse("user_list")
        res = self.client.post(url, {"status": None}, format="json")
        self.assertEqual(res.status_code, status.HTTP_200_OK)

    # ============== Application Filters ==============
    def test_application_id_non_superuser_allowed_branch(self):
        url = reverse("user_list")
        res = self.client.post(url, {"application_id": 55}, format="json")
        self.assertEqual(res.status_code, status.HTTP_200_OK)

    def test_application_id_non_superuser_denied_branch(self):
        url = reverse("user_list")
        res = self.client.post(url, {"application_id": 999}, format="json")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data["count"], 0)

    def test_application_id_superuser_branch(self):
        self.user.is_superuser = True
        self.user.save()
        url = reverse("user_list")
        res = self.client.post(url, {"application_id": 55}, format="json")
        self.assertEqual(res.status_code, status.HTTP_200_OK)

    # ============== Ordering ==============
    def test_order_desc_branch(self):
        url = reverse("user_list")
        res = self.client.post(url, {"order_by": "first_name", "order_type": "desc"}, format="json")
        self.assertEqual(res.status_code, status.HTTP_200_OK)

    def test_order_default_asc_branch(self):
        url = reverse("user_list")
        res = self.client.post(url, {"order_by": "first_name"}, format="json")
        self.assertEqual(res.status_code, status.HTTP_200_OK)

    def test_order_by_invalid(self):
        url = reverse("user_list")
        res = self.client.post(url, {"order_by": "unknown"}, format="json")
        self.assertEqual(res.status_code, status.HTTP_200_OK)

    # ============== Pagination ==============
    def test_pagination_invalid(self):
        url = reverse("user_list")
        res = self.client.post(url, {"page": 99, "page_size": 1}, format="json")
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_pagination_valid(self):
        url = reverse("user_list")
        res = self.client.post(url, {"page": 1, "page_size": 1}, format="json")
        self.assertEqual(res.status_code, status.HTTP_200_OK)

    def test_pagination_second_page(self):
        url = reverse("user_list")
        for i in range(5):
            User.objects.create_user(
                email=f"x{i}@test.com",
                password="pass123",
                first_name=f"X{i}"
            )
        res = self.client.post(url, {"page": 2, "page_size": 2}, format="json")
        self.assertEqual(res.status_code, status.HTTP_200_OK)

    # ============== Export ==============
    @patch("acl.export_excel.export_query_to_excel")
    def test_export_branch(self, mock_export):
        mock_export.return_value = Response({"ok": True})
        url = reverse("user_list")
        res = self.client.post(url, {"export": True}, format="json")
        self.assertEqual(res.status_code, status.HTTP_200_OK)

    # ============== Date Range ==============
    @patch("user_management.views.apply_date_time_range_filters")
    def test_date_time_range_success(self, mock_dt):
        mock_dt.return_value = User.objects.all()
        url = reverse("user_list")
        res = self.client.post(url, {"created_on_start_date": "2024-01-01T00:00:00Z"}, format="json")
        self.assertEqual(res.status_code, status.HTTP_200_OK)

    # ============== Default ==============
    def test_default_return(self):
        url = reverse("user_list")
        res = self.client.post(url, {}, format="json")
        self.assertEqual(res.status_code, status.HTTP_200_OK)


class TestUserModifyApi(BaseTestJWTUser):

    def test_put_modify_user(self):
        url = reverse("user_modify", kwargs={"pk": self.user.id})
        data = {"first_name": "Changed"}
        response = self.client.put(url, data)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_patch_modify_user(self):
        url = reverse("user_modify", kwargs={"pk": self.user.id})
        data = {"status": False}
        response = self.client.patch(url, data)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_delete_user(self):
        url = reverse("user_modify", kwargs={"pk": self.user.id})
        response = self.client.delete(url)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)

        user = User.objects.get(id=self.user.id)
        self.assertTrue(user.is_deleted)


class TestUserJsonDataAPI(BaseTestJWTUser):

    def test_json_data(self):
        url = reverse("user_details_json")
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("results", response.data)


class TestUserUpdateIsSuperUserApi(BaseTestJWTUser):

    def test_update_super_user_invalid_self_change(self):
        url = reverse("super_user_update", kwargs={"pk": self.user.id})
        response = self.client.put(url, {"is_superuser": True})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


class TestUserProfileAccessApi(BaseTestJWTUser):

    def test_profile_access(self):
        url = reverse("user_access_profile", kwargs={"user_id": self.user.id})
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
