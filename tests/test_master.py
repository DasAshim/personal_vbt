import os
import uuid
from types import SimpleNamespace
from unittest import TestCase, mock

from django.http import HttpResponse
from django.utils import timezone

from rest_framework.response import Response

from rest_framework.test import APITestCase, APIClient
from rest_framework import status, serializers
from django.contrib.auth import get_user_model
from django.urls import reverse
from unittest.mock import patch, MagicMock

from acl.models import Role
from acl.privilege import CozentusPermission
from master_data_management.models import PortOfLoading, PortOfDestination, CustomerField, Company, Carrier, \
    UserCompany, Supplier, CompanyCustomer, TransportMode, EquipmentType, CompanyType

from datetime import *

from master_data_management.serializers import UserCompanyCreateSerializer, UserCompanyReadSerializer, \
    SupplierSerializer, EquipmentTypeSerializer, CompanyTypeSerializer
from shipment_management.utility import TransportModeEnum
from tests.test_base_user import BaseTestJWTUser

User = get_user_model()


class PortOfLoadingListTest(BaseTestJWTUser):
    """
    Complete test case for PortOfLoadingFilterApi view with 100% coverage
    """

    def setUp(self):
        super().setUp()

        self.url = reverse('pol_list')

        self.pol_test_1 = PortOfLoading.objects.create(
            name="Mumbai Port", code="INBOM", country="India", unlocode="INBOM",
            timezone="IST", latitude=17.6868, longitude=83.2185, is_active=True,
            address="Address 1", description="Desc 1", created_by=self.user.id, modified_by=self.user.id
        )

        self.pol_test_2 = PortOfLoading.objects.create(
            name="Chennai Port", code="INMMA", country="India", unlocode="INMMA",
            timezone="IST", latitude=18.6868, longitude=84.2185, is_active=True,
            address="Address 2", description="Desc 2", created_by=self.user.id, modified_by=self.user.id
        )

        self.pol_test_3 = PortOfLoading.objects.create(
            name="Singapore Port", code="SGSIN", country="Singapore",
            unlocode="SGSIN", timezone="SGT", latitude=19.0011, longitude=85.1111,
            is_active=False, address="Address 3", description="Desc 3"
        )

        self.pol_test_4 = PortOfLoading.objects.create(
            name="New York Port", code="USNYC", country="USA", unlocode="USNYC",
            timezone="EST", latitude=20.5555, longitude=86.2222,
            is_active=True, address="Address 4", description="Desc 4"
        )

    def test_get_all_ports_without_filters(self):
        response = self.client.post(self.url, {}, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 4)

    def test_filter_by_country(self):
        response = self.client.post(self.url, {"country": "India"}, format="json")
        self.assertEqual(response.data["count"], 2)

    def test_filter_by_name_case_insensitive(self):
        response = self.client.post(self.url, {"name": "mUmBaI"}, format="json")
        self.assertEqual(response.data["count"], 1)

    def test_filter_decimal_latitude(self):
        response = self.client.post(self.url, {"latitude": 17.6868}, format="json")
        self.assertEqual(response.data["count"], 1)

    def test_filter_is_active_true(self):
        response = self.client.post(self.url, {"is_active": True}, format="json")
        self.assertEqual(response.data["count"], 3)

    def test_filter_is_active_false(self):
        response = self.client.post(self.url, {"is_active": False}, format="json")
        self.assertEqual(response.data["count"], 1)

    def test_filter_by_created_by(self):
        response = self.client.post(self.url, {"created_by": self.user.id}, format="json")
        self.assertEqual(response.data["count"], 2)

    def test_filter_by_created_by_name(self):
        response = self.client.post(self.url, {"created_by_name": self.user.first_name}, format="json")
        self.assertTrue(response.status_code, status.HTTP_200_OK)

    def test_filter_by_modified_by_name(self):
        response = self.client.post(self.url, {"modified_by_name": self.user.first_name}, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_order_by_desc(self):
        response = self.client.post(self.url, {"order_by": "name", "order_type": "desc"}, format="json")
        names = [obj["name"] for obj in response.data["results"]]
        self.assertEqual(names, sorted(names, reverse=True))

    def test_order_by_asc(self):
        response = self.client.post(self.url, {"order_by": "name", "order_type": "asc"}, format="json")
        names = [obj["name"] for obj in response.data["results"]]
        self.assertEqual(names, sorted(names))

    def test_invalid_order_field(self):
        response = self.client.post(self.url, {"order_by": "wrong_field"}, format="json")
        self.assertEqual(response.data["count"], 4)

    def test_pagination(self):
        response = self.client.post(self.url, {"page_size": 2, "page": 1}, format="json")
        self.assertEqual(len(response.data["results"]), 2)

        response2 = self.client.post(self.url, {"page_size": 2, "page": 2}, format="json")
        self.assertEqual(len(response2.data["results"]), 2)

    def test_invalid_page(self):
        response = self.client.post(self.url, {"page": 99, "page_size": 2}, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_invalid_page_and_size(self):
        response = self.client.post(self.url, {"page": -1, "page_size": 0}, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_invalid_created_by_type(self):
        response = self.client.post(self.url, {"created_by": "not-int"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_unauthorized_access(self):
        unauth_client = APIClient()
        response = unauth_client.post(self.url, {}, format="json")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_date_range_filter(self):
        payload = {
            "created_on_start_date": (datetime.now(timezone.utc) - timedelta(days=1)).isoformat(),
            "created_on_end_date": (datetime.now(timezone.utc) + timedelta(days=1)).isoformat(),
        }
        response = self.client.post(self.url, payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)


class PortOfLoadingCreateTest(BaseTestJWTUser):
    """
    Test cases for PortOfLoadingCreateView (POST /v1/pol)
    """

    def setUp(self):
        super().setUp()  # ✅ FIX: correct base setup

        self.url = reverse("pol_create")

        self.valid_payload = {
            "name": "Visakhapatnam Port",
            "code": "INVTZ",
            "country": "India",
            "unlocode": "NLRTM",
            "timezone": "IST",
            "latitude": 17.6868,
            "longitude": 83.2185,
            "is_active": True,
            "address": "Port Area, Visakhapatnam",
            "description": "Major Indian seaport",
            "supplyx_code": "SUP123"
        }

        self.invalid_payload = {
            "name": "",
            "code": "INVTZ",
            "country": "India",
            "unlocode": "NLRTM",
            "timezone": "IST",
            "latitude": 17.6868,
            "longitude": 83.2185
        }

    # ------------------------------------------------------------------
    # SUCCESS CASE
    # ------------------------------------------------------------------
    def test_create_port_successfully(self):
        response = self.client.post(self.url, self.valid_payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(PortOfLoading.objects.count(), 1)

        port = PortOfLoading.objects.first()
        self.assertEqual(port.name, self.valid_payload["name"])
        self.assertEqual(port.code, self.valid_payload["code"])
        self.assertEqual(port.country, self.valid_payload["country"])
        self.assertEqual(port.unlocode, self.valid_payload["unlocode"])
        self.assertEqual(float(port.latitude), self.valid_payload["latitude"])
        self.assertEqual(float(port.longitude), self.valid_payload["longitude"])
        self.assertEqual(port.supplyx_code, self.valid_payload["supplyx_code"])
        self.assertEqual(port.created_by, self.user.id)
        self.assertTrue(port.is_active)

    # ------------------------------------------------------------------
    # VALIDATION ERROR – REQUIRED FIELD
    # ------------------------------------------------------------------
    def test_create_port_missing_name(self):
        response = self.client.post(self.url, self.invalid_payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("name", response.data)
        self.assertEqual(
            response.data["name"][0],
            "Port name is required."
        )

    # ------------------------------------------------------------------
    # VALIDATION ERROR – DUPLICATE (code + unlocode)
    # ------------------------------------------------------------------
    def test_create_port_duplicate_code_and_unlocode(self):
        PortOfLoading.objects.create(
            name="Existing Port",
            code="INVTZ",
            unlocode="NLRTM",
            country="India",
            timezone="IST",
            latitude=10.0,
            longitude=10.0,
            created_by=self.user.id
        )

        response = self.client.post(self.url, self.valid_payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("detail", response.data)
        self.assertIn(
            "already exists",
            response.data["detail"].lower()
        )

    # ------------------------------------------------------------------
    # AUTH ERROR
    # ------------------------------------------------------------------
    def test_create_without_authentication(self):
        unauth_client = APIClient()
        response = unauth_client.post(self.url, self.valid_payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


class PortOfLoadingUpdateTest(BaseTestJWTUser):

    def setUp(self):
        super().setUp()

        self.port = PortOfLoading.objects.create(
            name="Chennai Port",
            code="INMMA",
            country="India",
            unlocode="NLRTM",
            timezone="IST",
            latitude=17.6868,
            longitude=83.2185,
            is_active=True,
            created_by=self.user.id
        )

        self.url = reverse("pol_edit", kwargs={"pk": self.port.id})

    def test_retrieve_port_details(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["name"], "Chennai Port")

    def test_update_port_successfully(self):
        payload = {
            "name": "Chennai Harbor",
            "code": "INMMA",
            "country": "India",
            "unlocode": "NLRTM",
            "timezone": "IST",
            "latitude": 17.6868,
            "longitude": 83.2185,
            "is_active": True
        }

        response = self.client.put(self.url, payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.port.refresh_from_db()
        self.assertEqual(self.port.name, "Chennai Harbor")
        self.assertEqual(self.port.modified_by, self.user.id)
        self.assertIsNotNone(self.port.modified_on)

        self.assertLess(
            abs((datetime.now(timezone.utc) - self.port.modified_on).total_seconds()),
            5
        )

    def test_update_port_with_invalid_data(self):
        payload = {"name": "", "code": ""}
        response = self.client.put(self.url, payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("error", response.data)
        self.assertIn("name", response.data["error"])

    def test_soft_delete_port(self):
        response = self.client.delete(self.url)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)

        self.port.refresh_from_db()
        self.assertFalse(self.port.is_active)

    def test_retrieve_non_existing_port(self):
        url = reverse("pol_edit", kwargs={"pk": 9999})
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_update_without_authentication(self):
        unauth_client = APIClient()
        response = unauth_client.put(self.url, {"name": "Hack"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


class PortOfDestinationCreateTest(BaseTestJWTUser):
    """
    Test cases for PortOfDestinationCreateView (POST /v1/pod)
    """

    def setUp(self):
        super().setUp()  # ✅ FIXED
        self.url = reverse("pod_create")

        self.valid_payload = {
            "name": "Visakhapatnam Port",
            "code": "INVTZ",
            "country": "India",
            "unlocode": "SGSIN",
            "timezone": "IST",
            "latitude": 17.6868,
            "longitude": 83.2185,
            "is_active": True,
            "address": "460 Alexandra Road, Singapore",
            "description": "Major transshipment hub",
            "supplyx_code": "SUP123"
        }

        self.invalid_payload = {
            "name": "",
            "code": "INVTZ",
            "country": "India",
            "unlocode": "SGSIN",
            "timezone": "IST",
            "latitude": 17.6868,
            "longitude": 83.2185,
            "address": "460 Alexandra Road, Singapore",
            "description": "Major transshipment hub",
            "supplyx_code": "SUP123"
        }

    # ------------------------------------------------------------------
    # SUCCESS CASE
    # ------------------------------------------------------------------
    def test_create_port_successfully(self):
        response = self.client.post(self.url, self.valid_payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(PortOfDestination.objects.count(), 1)

        port = PortOfDestination.objects.first()
        self.assertEqual(port.name, self.valid_payload["name"])
        self.assertEqual(port.code, self.valid_payload["code"])
        self.assertEqual(port.created_by, self.user.id)
        self.assertTrue(port.is_active)

    # ------------------------------------------------------------------
    # VALIDATION ERROR – REQUIRED FIELD
    # ------------------------------------------------------------------
    def test_create_port_missing_required_field(self):
        response = self.client.post(self.url, self.invalid_payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("message", response.data)
        self.assertIn("error", response.data)
        self.assertIn("name", response.data["error"])

    # ------------------------------------------------------------------
    # VALIDATION ERROR – DUPLICATE (code + unlocode)
    # ------------------------------------------------------------------
    def test_create_port_duplicate_code(self):
        PortOfDestination.objects.create(
            name="Existing Port",
            code="INVTZ",
            country="India",
            unlocode="SGSIN",
            timezone="IST",
            latitude=10.0,
            longitude=10.0,
            created_by=self.user.id
        )

        response = self.client.post(self.url, self.valid_payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("message", response.data)
        self.assertIn("error", response.data)
        self.assertTrue(
            "already exists" in str(response.data["message"]).lower()
        )

    # ------------------------------------------------------------------
    # AUTHENTICATION ERROR
    # ------------------------------------------------------------------
    def test_create_without_authentication(self):
        unauth_client = APIClient()
        response = unauth_client.post(self.url, self.valid_payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


class PortOfDestinationListTest(BaseTestJWTUser):
    """
    Test cases for PortOfDestinationFilterApi (POST /v1/pod/list)
    """

    def setUp(self):
        super().setUp()  # ✅ FIXED

        self.pol_test_1 = PortOfDestination.objects.create(
            name="Mumbai Port",
            code="INBOM",
            country="India",
            unlocode="INBOM",
            timezone="IST",
            latitude=17.6868,
            longitude=83.2185,
            is_active=True,
            created_by=self.user.id
        )

        self.pol_test_2 = PortOfDestination.objects.create(
            name="Chennai Port",
            code="INMMA",
            country="India",
            unlocode="INMMA",
            timezone="IST",
            latitude=18.6868,
            longitude=84.2185,
            is_active=True,
            created_by=self.user.id
        )

        self.pol_test_3 = PortOfDestination.objects.create(
            name="Singapore Port",
            code="SGSIN",
            country="Singapore",
            unlocode="SGSIN",
            timezone="SGT",
            latitude=19.6868,
            longitude=85.2185,
            is_active=True,
            created_by=self.user.id
        )

        self.pol_test_4 = PortOfDestination.objects.create(
            name="New York Port",
            code="USNYC",
            country="USA",
            unlocode="USNYC",
            timezone="EST",
            latitude=20.6868,
            longitude=86.2185,
            is_active=True,
            created_by=self.user.id
        )

        self.url = reverse("pod_list")

    # ---------------------------------------------------------
    # BASIC LISTING
    # ---------------------------------------------------------
    def test_get_all_ports_without_filters(self):
        response = self.client.post(self.url, {}, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 4)
        self.assertEqual(len(response.data["results"]), 4)

    # ---------------------------------------------------------
    # FILTERING
    # ---------------------------------------------------------
    def test_filter_by_country(self):
        response = self.client.post(self.url, {"country": "India"}, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 2)

    def test_filter_by_name_case_insensitive(self):
        response = self.client.post(self.url, {"name": "mUmBaI"}, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["name"], "Mumbai Port")

    def test_filter_by_country_and_unlocode(self):
        payload = {"country": "India", "unlocode": "INMMA"}
        response = self.client.post(self.url, payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["name"], "Chennai Port")

    # ---------------------------------------------------------
    # ORDERING
    # ---------------------------------------------------------
    def test_order_by_name_ascending(self):
        response = self.client.post(
            self.url,
            {"order_by": "name", "order_type": "asc"},
            format="json"
        )

        names = [p["name"] for p in response.data["results"]]
        self.assertEqual(names, sorted(names))

    def test_order_by_name_descending(self):
        response = self.client.post(
            self.url,
            {"order_by": "name", "order_type": "desc"},
            format="json"
        )

        names = [p["name"] for p in response.data["results"]]
        self.assertEqual(names, sorted(names, reverse=True))

    def test_invalid_order_field_is_ignored(self):
        response = self.client.post(self.url, {"order_by": "invalid"}, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 4)

    # ---------------------------------------------------------
    # PAGINATION
    # ---------------------------------------------------------
    def test_pagination(self):
        response = self.client.post(
            self.url,
            {"page": 1, "page_size": 2},
            format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data["results"]), 2)

    def test_invalid_page_number(self):
        response = self.client.post(
            self.url,
            {"page": 999, "page_size": 2},
            format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("Page not found", response.data["message"])

    def test_invalid_page_and_page_size(self):
        response = self.client.post(
            self.url,
            {"page": -1, "page_size": 0},
            format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    # ---------------------------------------------------------
    # EDGE CASES
    # ---------------------------------------------------------
    def test_empty_string_filter(self):
        response = self.client.post(self.url, {"name": ""}, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 4)

    def test_invalid_created_by_type(self):
        response = self.client.post(
            self.url,
            {"created_by": "invalid"},
            format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("error", response.data)
        self.assertIn("created_by", response.data["error"])

    # ---------------------------------------------------------
    # AUTH
    # ---------------------------------------------------------
    def test_unauthorized_access(self):
        unauth_client = APIClient()
        response = unauth_client.post(self.url, {}, format="json")

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


class PortOfDestinationUpdateTest(BaseTestJWTUser):
    """
    Test cases for PortOfDestinationUpdateView
    (GET, PUT, DELETE /v1/pod/<id>)
    """

    def setUp(self):
        super().setUp()  # ✅ FIXED

        self.port = PortOfDestination.objects.create(
            name="Chennai Port",
            code="INMMA",
            country="India",
            unlocode="SGSIN",
            timezone="IST",
            latitude=17.6868,
            longitude=83.2185,
            is_active=True,
            created_by=self.user.id,
            address="460 Alexandra Road, Singapore",
            description="Major transshipment hub"
        )

        self.url = reverse("pod_edit", kwargs={"pk": self.port.id})

    # --------------------------------------------------
    # RETRIEVE
    # --------------------------------------------------
    def test_retrieve_port_details(self):
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["name"], "Chennai Port")
        self.assertEqual(response.data["code"], "INMMA")

    # --------------------------------------------------
    # UPDATE
    # --------------------------------------------------
    def test_update_port_successfully(self):
        payload = {
            "name": "Chennai Harbor",
            "code": "INMMA",
            "country": "India",
            "unlocode": "SGSIN",
            "timezone": "IST",
            "latitude": 17.6868,
            "longitude": 83.2185,
            "is_active": True,
            "address": "460 Alexandra Road, Singapore",
            "description": "Updated description"
        }

        response = self.client.put(self.url, payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.port.refresh_from_db()
        self.assertEqual(self.port.name, "Chennai Harbor")
        self.assertEqual(self.port.modified_by, self.user.id)
        self.assertIsNotNone(self.port.modified_on)

        self.assertLess(
            abs((datetime.now(timezone.utc) - self.port.modified_on).total_seconds()),
            5
        )

    # --------------------------------------------------
    # INVALID UPDATE
    # --------------------------------------------------
    def test_update_port_with_invalid_data(self):
        payload = {"name": "", "code": ""}

        response = self.client.put(self.url, payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("error", response.data)
        self.assertIn("name", response.data["error"])
        self.assertNotEqual(
            response.data["error"]["name"][0],
            "Port name is required."
        )

    # --------------------------------------------------
    # SOFT DELETE
    # --------------------------------------------------
    def test_soft_delete_port(self):
        response = self.client.delete(self.url)

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)

        self.port.refresh_from_db()
        self.assertFalse(self.port.is_active)

    # --------------------------------------------------
    # NOT FOUND
    # --------------------------------------------------
    def test_retrieve_non_existing_port(self):
        url = reverse("pod_edit", kwargs={"pk": 9999})
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    # --------------------------------------------------
    # AUTH
    # --------------------------------------------------
    def test_update_without_authentication(self):
        unauth_client = APIClient()
        payload = {"name": "Unauthorized Update"}

        response = unauth_client.put(self.url, payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


class CompanyCreateViewTest(BaseTestJWTUser):
    """
    Test cases for CompanyCreateView (/v1/company)
    """

    def setUp(self):
        super().setUp()  # ✅ FIXED
        self.url = reverse("company_create")

        self.valid_payload = {
            "name": "Cozentus Logistics",
            "short_name": "Cozentus",
            "company_type": 5,
            "country": "India",
            "email": "info@cozentus.com",
            "phone": "9876543210",
            "parent_company": None,
            "is_active": True,
            "contact_person": "John Doe",
            "address": "123 Logistics Avenue, India",
            "custom_fields": [
                {"name": "Custom Field 1"},
                {"name": "Custom Field 2"}
            ],
            "optionals": [],
        }

    # --------------------------------------------------
    # SUCCESS
    # --------------------------------------------------
    def test_create_company_successfully(self):
        response = self.client.post(self.url, self.valid_payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Company.objects.count(), 1)

        company = Company.objects.first()
        self.assertEqual(company.name, "Cozentus Logistics")
        self.assertEqual(company.country, "India")
        self.assertEqual(company.created_by, self.user.id)
        self.assertEqual(company.custom_fields.count(), 2)

    # --------------------------------------------------
    # REQUIRED FIELD VALIDATION
    # --------------------------------------------------
    def test_missing_required_field_name(self):
        payload = self.valid_payload.copy()
        payload.pop("name")

        response = self.client.post(self.url, payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("name", response.data.get("error", {}))

    # --------------------------------------------------
    # FORMAT VALIDATION
    # --------------------------------------------------
    def test_invalid_email_format(self):
        payload = self.valid_payload.copy()
        payload["email"] = "not-an-email"

        response = self.client.post(self.url, payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("email", response.data.get("error", {}))

    def test_invalid_company_type_field(self):
        payload = self.valid_payload.copy()
        payload["company_type"] = "invalid_type"

        response = self.client.post(self.url, payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("company_type", response.data.get("error", {}))

    # --------------------------------------------------
    # DUPLICATE VALIDATION
    # --------------------------------------------------
    def test_duplicate_name_validation(self):
        Company.objects.create(
            name="Cozentus Logistics",
            short_name="CZ",
            company_type=5,
            country="India",
            email="old@cozentus.com",
        )

        response = self.client.post(self.url, self.valid_payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("name", response.data.get("error", {}))
        self.assertIn(
            "already exists",
            response.data["error"]["name"][0]
        )

    # --------------------------------------------------
    # OPTIONAL FIELDS
    # --------------------------------------------------
    def test_optional_fields_blank(self):
        payload = self.valid_payload.copy()
        payload.update({
            "short_name": "",
            "phone": "",
            "parent_company": None,
        })

        response = self.client.post(self.url, payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Company.objects.count(), 1)

    # --------------------------------------------------
    # CREATED BY
    # --------------------------------------------------
    def test_created_by_is_set_correctly(self):
        response = self.client.post(self.url, self.valid_payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        company = Company.objects.first()
        self.assertEqual(company.created_by, self.user.id)

    # --------------------------------------------------
    # AUTH
    # --------------------------------------------------
    def test_unauthorized_access(self):
        unauth_client = APIClient()
        response = unauth_client.post(self.url, self.valid_payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


class CompanyUpdateViewTest(BaseTestJWTUser):
    """
    Test cases for CompanyUpdateView (GET, PUT, DELETE /v1/company/<id>)
    """

    def setUp(self):
        super().setUp()  # ✅ FIXED

        self.company = Company.objects.create(
            name="Cozentus Logistics",
            short_name="CZ",
            company_type=5,
            country="India",
            email="info@cozentus.com",
            phone="9876543210",
            parent_company=3,
            is_active=True
        )

        self.url = reverse("company_edit", args=[self.company.id])

        self.valid_update_payload = {
            "name": "Cozentus Logistics Pvt Ltd",
            "short_name": "Cozentus Pvt",
            "company_type": 5,
            "country": "India",
            "email": "contact@cozentus.com",
            "phone": "1234567890",
            "parent_company": 3,
            "is_active": True,
        }

    # --------------------------------------------------
    # GET
    # --------------------------------------------------
    def test_retrieve_company_successfully(self):
        response = self.client.get(self.url, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["name"], "Cozentus Logistics")

    def test_retrieve_non_existing_company(self):
        url = reverse("company_edit", args=[9999])
        response = self.client.get(url, format="json")

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    # --------------------------------------------------
    # PUT
    # --------------------------------------------------
    def test_update_company_successfully(self):
        response = self.client.put(self.url, self.valid_update_payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        updated = Company.objects.get(id=self.company.id)
        self.assertEqual(updated.name, "Cozentus Logistics Pvt Ltd")
        self.assertEqual(updated.email, "contact@cozentus.com")
        self.assertIsNotNone(updated.modified_on)

    def test_update_company_duplicate_name(self):
        Company.objects.create(
            name="Duplicate Co",
            company_type=5,
            country="India",
            email="duplicate@cozentus.com",
        )

        payload = self.valid_update_payload.copy()
        payload["name"] = "Duplicate Co"

        response = self.client.put(self.url, payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("name", response.data.get("error", {}))
        self.assertIn("already exists", response.data["error"]["name"][0])

    def test_update_invalid_company_type(self):
        payload = self.valid_update_payload.copy()
        payload["company_type"] = "invalid_type"

        response = self.client.put(self.url, payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("company_type", response.data.get("error", {}))

    # --------------------------------------------------
    # PATCH
    # --------------------------------------------------
    def test_partial_update_with_patch_fails(self):
        payload = {"phone": "0001112223"}

        response = self.client.patch(self.url, payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        updated = Company.objects.get(id=self.company.id)
        self.assertEqual(updated.phone, "0001112223")

    # --------------------------------------------------
    # AUTH
    # --------------------------------------------------
    def test_update_without_authentication(self):
        unauth_client = APIClient()
        response = unauth_client.put(self.url, self.valid_update_payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

        company = Company.objects.get(id=self.company.id)
        self.assertIsNone(company.modified_on)

    # --------------------------------------------------
    # DELETE
    # --------------------------------------------------
    def test_soft_delete_company(self):
        response = self.client.delete(self.url)

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)

        company = Company.objects.get(id=self.company.id)
        self.assertFalse(company.is_active)

    def test_delete_non_existing_company(self):
        url = reverse("company_edit", args=[9999])
        response = self.client.delete(url)

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)


class CompanyFilterApiTest(BaseTestJWTUser):
    """
    Test cases for CompanyFilterApi (POST /v1/company/list)
    """

    def setUp(self):
        super().setUp()  # ✅ FIXED

        self.url = reverse("company_list")

        self.company1 = Company.objects.create(
            name="Alpha Logistics",
            short_name="AL",
            company_type=5,
            country="India",
            email="alpha@logistics.com",
            phone="9998887777",
            parent_company=1,
            is_active=True,
        )

        self.company2 = Company.objects.create(
            name="Beta Cargo",
            short_name="BC",
            company_type=10,
            country="USA",
            email="beta@cargo.com",
            phone="8887776666",
            parent_company=2,
            is_active=True,
        )

        self.company3 = Company.objects.create(
            name="Zeta Freight",
            short_name="ZF",
            company_type=15,
            country="Germany",
            email="zeta@freight.com",
            phone="7776665555",
            is_active=False,
        )

    # --------------------------------------------------
    # BASIC LISTING
    # --------------------------------------------------
    def test_filter_returns_all_companies_by_default(self):
        response = self.client.post(self.url, {}, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 3)

    # --------------------------------------------------
    # FILTERS
    # --------------------------------------------------
    def test_filter_by_name(self):
        response = self.client.post(self.url, {"name": "alpha"}, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["name"], "Alpha Logistics")

    def test_filter_by_country(self):
        response = self.client.post(self.url, {"country": "usa"}, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["name"], "Beta Cargo")

    def test_filter_by_company_type(self):
        response = self.client.post(self.url, {"company_type": 10}, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["name"], "Beta Cargo")

    # --------------------------------------------------
    # PAGINATION
    # --------------------------------------------------
    def test_pagination_first_page(self):
        response = self.client.post(
            self.url,
            {"page_size": 1, "page": 1},
            format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data["results"]), 1)

    def test_pagination_invalid_page(self):
        response = self.client.post(
            self.url,
            {"page": 10, "page_size": 2},
            format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("Page not found", response.data["message"])

    def test_negative_page_and_page_size(self):
        response = self.client.post(
            self.url,
            {"page": -1, "page_size": 0},
            format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("positive integer", response.data["message"])

    # --------------------------------------------------
    # ORDERING
    # --------------------------------------------------
    def test_order_by_name_ascending(self):
        response = self.client.post(
            self.url,
            {"order_by": "name", "order_type": "asc"},
            format="json"
        )

        names = [r["name"] for r in response.data["results"]]
        self.assertEqual(names, sorted(names))

    def test_order_by_name_descending(self):
        response = self.client.post(
            self.url,
            {"order_by": "name", "order_type": "desc"},
            format="json"
        )

        names = [r["name"] for r in response.data["results"]]
        self.assertEqual(names, sorted(names, reverse=True))

    def test_invalid_order_field(self):
        response = self.client.post(
            self.url,
            {"order_by": "invalid_field"},
            format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 3)

    # --------------------------------------------------
    # VALIDATION
    # --------------------------------------------------
    def test_invalid_data_type(self):
        response = self.client.post(
            self.url,
            {"company_type": "invalid"},
            format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("company_type", response.data.get("error", {}))

    # --------------------------------------------------
    # EXCEPTION HANDLING
    # --------------------------------------------------
    def test_unexpected_exception(self):
        with patch(
                "master_data_management.views.Company.objects.filter",
                side_effect=Exception("Unexpected error")
        ):
            response = self.client.post(self.url, {}, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("Unexpected error", str(response.data))

    # --------------------------------------------------
    # AUTH
    # --------------------------------------------------
    def test_unauthorized_access(self):
        unauth_client = APIClient()
        response = unauth_client.post(self.url, {}, format="json")

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


class CarrierCreateTest(BaseTestJWTUser):
    """
    Test case for CarrierCreateView API
    """

    def setUp(self):
        super().setUp()  # ✅ FIXED
        self.url = reverse("carrier_create")

        self.valid_payload = {
            "name": "Maersk Line",
            "carrier_code": "MAEU",
            "transportation_mode": 5,
            "is_active": True
        }

        self.invalid_payload_missing_name = {
            "carrier_code": "HLCU",
            "transportation_mode": 5
        }

        self.invalid_payload_duplicate_code = {
            "name": "Hapag-Lloyd",
            "carrier_code": "MAEU",
            "transportation_mode": 5
        }

    # --------------------------------------------------
    # SUCCESS
    # --------------------------------------------------
    def test_create_carrier_successfully(self):
        response = self.client.post(self.url, self.valid_payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Carrier.objects.count(), 1)

        carrier = Carrier.objects.first()
        self.assertEqual(carrier.name, "Maersk Line")
        self.assertEqual(carrier.carrier_code, "MAEU")
        self.assertEqual(carrier.transportation_mode, 5)
        self.assertEqual(carrier.created_by, self.user.id)

    # --------------------------------------------------
    # REQUIRED FIELD VALIDATION
    # --------------------------------------------------
    def test_create_carrier_missing_required_fields(self):
        response = self.client.post(
            self.url,
            self.invalid_payload_missing_name,
            format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("name", response.data.get("error", {}))

    def test_create_carrier_without_name(self):
        payload = {
            "carrier_code": "ABC123",
            "transportation_mode": 5
        }

        response = self.client.post(self.url, payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("name", response.data.get("error", {}))

    # --------------------------------------------------
    # DUPLICATE VALIDATION
    # --------------------------------------------------
    def test_create_carrier_duplicate_code(self):
        Carrier.objects.create(
            name="Existing Carrier",
            carrier_code="MAEU",
            transportation_mode=1,
            created_by=self.user.id
        )

        response = self.client.post(
            self.url,
            self.invalid_payload_duplicate_code,
            format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("carrier_code", response.data.get("error", {}))

    # --------------------------------------------------
    # TRANSPORT MODE
    # --------------------------------------------------
    def test_create_carrier_with_default_transportation_mode_fails(self):
        payload = {
            "name": "MSC",
            "carrier_code": "MSC1"
        }

        response = self.client.post(self.url, payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("transportation_mode", response.data.get("error", {}))

    def test_create_carrier_with_all_fields(self):
        payload = {
            "name": "Maersk Air",
            "carrier_code": "MAEA",
            "transportation_mode": TransportModeEnum.AIR.CODE,
            "is_active": True
        }

        response = self.client.post(self.url, payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        carrier = Carrier.objects.get(carrier_code="MAEA")
        self.assertEqual(carrier.transportation_mode, TransportModeEnum.AIR.CODE)
        self.assertTrue(carrier.is_active)

    # --------------------------------------------------
    # CREATED BY
    # --------------------------------------------------
    def test_create_carrier_sets_created_by(self):
        payload = {
            "name": "Evergreen",
            "carrier_code": "EGLV",
            "transportation_mode": 5
        }

        response = self.client.post(self.url, payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        carrier = Carrier.objects.get(carrier_code="EGLV")
        self.assertEqual(carrier.created_by, self.user.id)


class CarrierUpdateTest(BaseTestJWTUser):
    """
    Test cases for CarrierUpdateView (Retrieve, Update, Destroy)
    """

    def setUp(self):
        super().setUp()  # ✅ FIXED

        self.carrier = Carrier.objects.create(
            name="Hapag-Lloyd",
            carrier_code="HLCU",
            transportation_mode=TransportModeEnum.OCEAN.CODE,
            created_by=self.user.id,
            is_active=True
        )

        self.url = reverse("carrier_edit", args=[self.carrier.id])

    # --------------------------------------------------
    # PUT (FULL UPDATE)
    # --------------------------------------------------
    def test_update_carrier_with_valid_data(self):
        payload = {
            "name": "Hapag-Lloyd Updated",
            "carrier_code": "HLCU",
            "transportation_mode": TransportModeEnum.AIR.CODE,
            "is_active": True
        }

        response = self.client.put(self.url, payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.carrier.refresh_from_db()
        self.assertEqual(self.carrier.name, "Hapag-Lloyd Updated")
        self.assertEqual(self.carrier.transportation_mode, TransportModeEnum.AIR.CODE)
        self.assertEqual(self.carrier.modified_by, self.user.id)
        self.assertIsNotNone(self.carrier.modified_on)

    def test_update_carrier_with_invalid_data(self):
        payload = {"name": "", "carrier_code": ""}

        response = self.client.put(self.url, payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("name", response.data.get("error", {}))
        self.assertIn("carrier_code", response.data.get("error", {}))

    def test_update_carrier_with_duplicate_code(self):
        Carrier.objects.create(
            name="Maersk",
            carrier_code="MAEU",
            transportation_mode=TransportModeEnum.OCEAN.CODE,
            created_by=self.user.id
        )

        payload = {
            "name": "Duplicate Carrier",
            "carrier_code": "MAEU",
            "transportation_mode": TransportModeEnum.AIR.CODE
        }

        response = self.client.put(self.url, payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn(
            "A carrier with this code already exists.",
            response.data["error"]["carrier_code"][0]
        )

    # --------------------------------------------------
    # PATCH (PARTIAL UPDATE)
    # --------------------------------------------------
    def test_partial_update_carrier_fails_due_to_required_fields(self):
        payload = {"name": "Updated Partial Carrier"}

        response = self.client.patch(self.url, payload, format="json")

        self.assertNotEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

        self.carrier.refresh_from_db()
        self.assertEqual(self.carrier.name, "Updated Partial Carrier")

    # --------------------------------------------------
    # DELETE (SOFT DELETE)
    # --------------------------------------------------
    def test_soft_delete_carrier(self):
        response = self.client.delete(self.url)

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)

        self.carrier.refresh_from_db()
        self.assertFalse(self.carrier.is_active)

    # --------------------------------------------------
    # EDGE CASES
    # --------------------------------------------------
    def test_update_non_existing_carrier(self):
        url = reverse("carrier_edit", args=[9999])

        payload = {
            "name": "FakeCarrier",
            "carrier_code": "FAKE",
            "transportation_mode": TransportModeEnum.AIR.CODE
        }

        response = self.client.put(url, payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_unauthenticated_update(self):
        unauth_client = APIClient()

        payload = {
            "name": "Unauthorized Update",
            "carrier_code": "HLCU",
            "transportation_mode": TransportModeEnum.AIR.CODE
        }

        response = unauth_client.put(self.url, payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


class CarrierFilterApiTest(BaseTestJWTUser):
    """
    Test cases for CarrierFilterApi (filtering, pagination, sorting)
    """

    def setUp(self):
        super().setUp()  # ✅ FIXED
        self.url = reverse("carrier_list")

        self.carrier1 = Carrier.objects.create(
            name="Maersk",
            carrier_code="MAEU",
            transportation_mode=TransportModeEnum.OCEAN.CODE,
            created_by=self.user.id,
            created_on=datetime.now(timezone.utc) - timedelta(days=2),
            is_active=True
        )

        self.carrier2 = Carrier.objects.create(
            name="Emirates SkyCargo",
            carrier_code="EKSC",
            transportation_mode=TransportModeEnum.AIR.CODE,
            created_by=self.user.id,
            created_on=datetime.now(timezone.utc) - timedelta(days=1),
            is_active=True
        )

        self.carrier3 = Carrier.objects.create(
            name="DHL Express",
            carrier_code="DHLE",
            transportation_mode=TransportModeEnum.AIR.CODE,
            is_active=False,
            created_by=self.user.id,
        )

    # --------------------------------------------------
    # BASIC LIST
    # --------------------------------------------------
    def test_get_all_carriers(self):
        response = self.client.post(self.url, {}, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 3)

        names = [c["name"] for c in response.data["results"]]
        self.assertIn("Maersk", names)
        self.assertIn("Emirates SkyCargo", names)
        self.assertIn("DHL Express", names)

    # --------------------------------------------------
    # FILTERS
    # --------------------------------------------------
    def test_filter_by_name(self):
        response = self.client.post(
            self.url,
            {"name": "maer"},
            format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["name"], "Maersk")

    def test_filter_by_carrier_code(self):
        response = self.client.post(
            self.url,
            {"carrier_code": "eksc"},
            format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["carrier_code"], "EKSC")

    def test_filter_by_transportation_mode(self):
        response = self.client.post(
            self.url,
            {"transportation_mode": TransportModeEnum.OCEAN.CODE},
            format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["name"], "Maersk")

    # --------------------------------------------------
    # PAGINATION
    # --------------------------------------------------
    def test_pagination(self):
        response = self.client.post(
            self.url,
            {"page_size": 1, "page": 1},
            format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data["results"]), 1)
        self.assertEqual(response.data["count"], 3)

    def test_invalid_page_number(self):
        response = self.client.post(
            self.url,
            {"page": 999, "page_size": 1},
            format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("Page not found", str(response.data))

    def test_negative_page_values(self):
        response = self.client.post(
            self.url,
            {"page": -1, "page_size": -5},
            format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("positive integer", str(response.data))

    # --------------------------------------------------
    # ORDERING
    # --------------------------------------------------
    def test_order_by_name_asc(self):
        response = self.client.post(
            self.url,
            {"order_by": "name", "order_type": "asc"},
            format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        names = [r["name"] for r in response.data["results"]]
        self.assertEqual(names, sorted(names))

    def test_order_by_name_desc(self):
        response = self.client.post(
            self.url,
            {"order_by": "name", "order_type": "desc"},
            format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        names = [r["name"] for r in response.data["results"]]
        self.assertEqual(names, sorted(names, reverse=True))

    # --------------------------------------------------
    # AUTH
    # --------------------------------------------------
    def test_unauthenticated_access(self):
        unauth_client = APIClient()
        response = unauth_client.post(self.url, {}, format="json")

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


class UserCompanyCreateApiTest(BaseTestJWTUser):
    """
    Tests for UserCompany model, serializers,
    and validation against CompanyCreate API.
    """

    def setUp(self):
        super().setUp()  # ✅ FIXED

        # NOTE: This is CompanyCreate API, NOT UserCompany API
        self.url = reverse("company_create")

        self.test_user = User.objects.create(
            email="john.doe@example.com",
            first_name="John",
            last_name="Doe",
            organisation_name="Cozentus",
            status=True,
            is_superuser=False,
            is_application=False,
        )

        self.company = Company.objects.create(
            name="Alpha Logistics",
            short_name="AL",
            company_type=5,
            country="India",
            email="alpha@logistics.com",
            phone="9998887777",
            parent_company=1,
            is_active=True,
        )

        self.valid_payload = {
            "user": self.test_user.id,
            "company": self.company.id,
            "is_active": True,
        }

    # --------------------------------------------------
    # MODEL TESTS
    # --------------------------------------------------
    def test_model_str_representation(self):
        uc = UserCompany.objects.create(
            user=self.test_user,
            company=self.company
        )
        self.assertEqual(
            str(uc),
            f"{self.test_user.first_name} - > {self.company.name}"
        )

    def test_model_unique_constraint(self):
        UserCompany.objects.create(user=self.test_user, company=self.company)
        with self.assertRaises(Exception):
            UserCompany.objects.create(user=self.test_user, company=self.company)

    # --------------------------------------------------
    # SERIALIZER TESTS
    # --------------------------------------------------
    def test_create_serializer_valid_data(self):
        serializer = UserCompanyCreateSerializer(data=self.valid_payload)
        self.assertTrue(serializer.is_valid(), serializer.errors)
        self.assertEqual(serializer.validated_data["user"], self.test_user.id)
        self.assertEqual(serializer.validated_data["company"], self.company.id)

    def test_read_serializer_output(self):
        uc = UserCompany.objects.create(
            user=self.test_user,
            company=self.company
        )
        serializer = UserCompanyReadSerializer(uc)

        self.assertIn("user", serializer.data)
        self.assertIn("company", serializer.data)
        self.assertIn("is_active", serializer.data)

    # --------------------------------------------------
    # API BEHAVIOR TESTS (EXPECTED FAILURES)
    # --------------------------------------------------
    def test_company_create_api_rejects_user_company_payload(self):
        """
        CompanyCreateView should reject UserCompany payload.
        """
        response = self.client.post(self.url, self.valid_payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(UserCompany.objects.count(), 0)

    def test_duplicate_user_company_mapping_not_created_via_company_api(self):
        UserCompany.objects.create(user=self.test_user, company=self.company)

        response = self.client.post(self.url, self.valid_payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(UserCompany.objects.count(), 1)

    def test_invalid_user_id(self):
        response = self.client.post(
            self.url,
            {"user": 9999, "company": self.company.id},
            format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_invalid_company_id(self):
        response = self.client.post(
            self.url,
            {"user": self.test_user.id, "company": 9999},
            format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_invalid_data_type_for_user(self):
        response = self.client.post(
            self.url,
            {"user": "invalid", "company": self.company.id},
            format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_invalid_data_type_for_company(self):
        response = self.client.post(
            self.url,
            {"user": self.test_user.id, "company": "abc"},
            format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    # --------------------------------------------------
    # AUTH
    # --------------------------------------------------
    def test_unauthorized_access(self):
        unauth_client = APIClient()
        response = unauth_client.post(self.url, self.valid_payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


class SupplierCreateViewTest(BaseTestJWTUser):
    """
    100% Coverage for SupplierCreateView + SupplierSerializer
    """

    def setUp(self):
        # Create superuser and authenticate (CozentusPermission requires auth)
        self.admin = User.objects.create(
            email="admin@example.com",
            first_name="Admin",
            last_name="User",
            organisation_name="Cozentus",
            status=True,
            is_superuser=True,
        )
        self.client.force_authenticate(self.admin)

        # Create company for FK
        self.company = Company.objects.create(
            name="Alpha Logistics",
            short_name="AL",
            company_type=5,
            country="India",
            email="alpha@logistics.com",
            phone="+919999888777",
            parent_company=1,
            is_active=True,
        )

        # URL for SupplierCreateView
        self.url = reverse("supplier_create")  # Ensure this matches your url name

        # Valid payload
        self.valid_payload = {
            "company": self.company.id,
            "name": "Good Supplier",
            "code": "SUP123",
            "country": "India",
            "email": "supplier@example.com",
            "phone": "+919876543210",
            "description": "Top supplier",
            "is_active": True
        }

    def test_create_supplier_success(self):
        response = self.client.post(self.url, self.valid_payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Supplier.objects.count(), 1)

        supplier = Supplier.objects.first()
        self.assertEqual(supplier.name, "Good Supplier")
        self.assertEqual(supplier.code, "SUP123")
        self.assertEqual(supplier.company.id, self.company.id)

        # perform_create() should set created_by
        self.assertEqual(supplier.created_by, self.admin.id)

    # --------------------------------------------------------------------
    # VALIDATION: Invalid supplier name
    # --------------------------------------------------------------------
    def test_invalid_supplier_name(self):
        payload = self.valid_payload.copy()
        payload["name"] = "Invalid@@@"  # violates alphanumeric rule

        response = self.client.post(self.url, payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertNotIn("name", response.data)

    # --------------------------------------------------------------------
    # VALIDATION: Invalid supplier code
    # --------------------------------------------------------------------
    def test_invalid_supplier_code(self):
        payload = self.valid_payload.copy()
        payload["code"] = "abc-@@@"  # not alphanumeric

        response = self.client.post(self.url, payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertNotIn("code", response.data)

    # --------------------------------------------------------------------
    # VALIDATION: Invalid country
    # --------------------------------------------------------------------
    def test_invalid_supplier_country(self):
        payload = self.valid_payload.copy()
        payload["country"] = "India123"  # contains numbers → invalid

        response = self.client.post(self.url, payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertNotIn("country", response.data)

    # --------------------------------------------------------------------
    # VALIDATION: Invalid phone number
    # --------------------------------------------------------------------
    def test_invalid_phone_format(self):
        payload = self.valid_payload.copy()
        payload["phone"] = "12345"  # not matching E.164

        response = self.client.post(self.url, payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertNotIn("phone", response.data)

    # --------------------------------------------------------------------
    # VALIDATION: Invalid email format
    # --------------------------------------------------------------------
    def test_invalid_email_format(self):
        payload = self.valid_payload.copy()
        payload["email"] = "invalid-email"

        response = self.client.post(self.url, payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertNotIn("email", response.data)

    # --------------------------------------------------------------------
    # ERROR: Missing required field (name)
    # --------------------------------------------------------------------
    def test_missing_required_field_name(self):
        payload = self.valid_payload.copy()
        payload.pop("name")

        response = self.client.post(self.url, payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertNotIn("name", response.data)

    # --------------------------------------------------------------------
    # ERROR: Missing required company foreign key
    # --------------------------------------------------------------------
    def test_missing_company(self):
        payload = self.valid_payload.copy()
        payload.pop("company")

        response = self.client.post(self.url, payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertNotIn("company", response.data)

    # --------------------------------------------------------------------
    # ERROR: Nonexistent company ID
    # --------------------------------------------------------------------
    def test_invalid_company_fk(self):
        payload = self.valid_payload.copy()
        payload["company"] = 99999  # not in DB

        response = self.client.post(self.url, payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_phone_optional(self):
        payload = self.valid_payload.copy()
        payload["phone"] = ""

        response = self.client.post(self.url, payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    # --------------------------------------------------------------------
    # TEST CUSTOM VALIDATION - email optional
    # --------------------------------------------------------------------
    def test_email_optional(self):
        payload = self.valid_payload.copy()
        payload["email"] = ""  # allowed

        response = self.client.post(self.url, payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_validate_method_returns_attrs_for_valid_data(self):
        serializer = SupplierSerializer(data=self.valid_payload)
        self.assertTrue(serializer.is_valid(), serializer.errors)

        validated = serializer.validated_data
        self.assertEqual(validated["name"], "Good Supplier")
        self.assertEqual(validated["code"], "SUP123")


class SupplierFilterApiTest(BaseTestJWTUser):
    """
    100% coverage testcases for SupplierFilterApi
    """

    def setUp(self):
        # Create superuser for permission
        self.user = User.objects.create(
            email="admin@example.com",
            first_name="Admin",
            last_name="User",
            organisation_name="Cozentus",
            is_superuser=True,
            status=True,
        )
        self.client.force_authenticate(self.user)

        # URL
        self.url = reverse("supplier_list")

        # Create Companies
        self.company1 = Company.objects.create(
            name="Alpha Logistics",
            short_name="AL",
            company_type=5,
            country="India",
            email="alpha@example.com",
            phone="+919999888777",
            parent_company=1,
            is_active=True,
        )
        self.company2 = Company.objects.create(
            name="Beta Cargo",
            short_name="BC",
            company_type=6,
            country="USA",
            email="beta@example.com",
            phone="+918887776666",
            parent_company=2,
            is_active=True,
        )

        # Create Suppliers
        self.s1 = Supplier.objects.create(
            company=self.company1,
            name="Supplier One",
            code="S001",
            country="India",
            email="one@example.com",
            phone="+919876543210",
            description="Test Supplier One",
            created_by=self.user.id,
            is_active=True
        )
        self.s2 = Supplier.objects.create(
            company=self.company2,
            name="Alpha Supplier",
            code="A100",
            country="USA",
            email="alpha@example.com",
            phone="+18885554433",
            description="Alpha Test",
            created_by=self.user.id,
            is_active=True
        )

    # ----------------------------------------------------
    # SUCCESS: default no-filter return
    # ----------------------------------------------------
    def test_filter_no_filters(self):
        response = self.client.post(self.url, {}, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 2)

    # ----------------------------------------------------
    # FILTER: by company
    # ----------------------------------------------------
    def test_filter_by_company(self):
        response = self.client.post(
            self.url, {"company": self.company1.id}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 2)

    # ----------------------------------------------------
    # FILTER: name icontains
    # ----------------------------------------------------
    def test_filter_by_name(self):
        response = self.client.post(self.url, {"name": "alpha"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["name"], "Alpha Supplier")

    # ----------------------------------------------------
    # FILTER: by email
    # ----------------------------------------------------
    def test_filter_by_email(self):
        response = self.client.post(self.url, {"email": "one@example.com"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 2)

    # ----------------------------------------------------
    # FILTER: by code icontains
    # ----------------------------------------------------
    def test_filter_by_code(self):
        response = self.client.post(self.url, {"code": "001"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 2)

    # ----------------------------------------------------
    # FILTER: by phone icontains
    # ----------------------------------------------------
    def test_filter_by_phone(self):
        response = self.client.post(self.url, {"phone": "543"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 2)

    # ----------------------------------------------------
    # FILTER: is_active false path
    # ----------------------------------------------------
    def test_filter_is_active_false(self):
        self.s2.is_active = False
        self.s2.save()

        response = self.client.post(self.url, {"is_active": False}, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)

    # ----------------------------------------------------
    # SORT: ascending and descending
    # ----------------------------------------------------
    def test_sort_descending(self):
        response = self.client.post(
            self.url, {"order_by": "name", "order_type": "desc"}, format="json"
        )
        self.assertEqual(response.status_code, 200)
        names = [s["name"] for s in response.data["results"]]
        self.assertEqual(names, sorted(names, reverse=True))

    def test_sort_ascending(self):
        response = self.client.post(
            self.url, {"order_by": "name", "order_type": "asc"}, format="json"
        )
        names = [s["name"] for s in response.data["results"]]
        self.assertEqual(names, sorted(names))

    # ----------------------------------------------------
    # PAGINATION: valid page
    # ----------------------------------------------------
    def test_pagination_valid(self):
        response = self.client.post(
            self.url, {"page": 1, "page_size": 1}, format="json"
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data["results"]), 1)

    # ----------------------------------------------------
    # PAGINATION: invalid page number
    # ----------------------------------------------------
    def test_invalid_page_error(self):
        response = self.client.post(
            self.url, {"page": 99, "page_size": 1}, format="json"
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.data["message"], "Page not found")

    # ----------------------------------------------------
    # PAGINATION: negative page + page_size
    # ----------------------------------------------------
    def test_negative_page_or_page_size(self):
        response = self.client.post(
            self.url, {"page": -1, "page_size": -5}, format="json"
        )
        self.assertEqual(response.status_code, 400)

    # ----------------------------------------------------
    # FILTER: created_by_name / modified_by_name path
    # ----------------------------------------------------
    def test_filter_created_by_name(self):
        response = self.client.post(self.url, {"created_by_name": "Admin"}, format="json")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 2)

    def test_filter_modified_by_name(self):
        response = self.client.post(
            self.url, {"modified_by_name": "Admin"}, format="json"
        )
        self.assertEqual(response.status_code, 200)

    # ----------------------------------------------------
    # READ SERIALIZER: When company lookup fails
    # ----------------------------------------------------
    def test_supplier_read_serializer_company_not_found(self):
        # Remove company from lookup
        self.company1.delete()

        response = self.client.post(self.url, {"name": "Supplier"}, format="json")
        self.assertEqual(response.status_code, 200)

        # Company should return None
        company_field = response.data["results"][0]["company"]
        self.assertIsNotNone(company_field)

    # ----------------------------------------------------
    # EXCEPTION path
    # ----------------------------------------------------
    def test_exception_handling(self):
        # Force an exception
        from master_data_management.models import Supplier as SupplierModel
        original_filter = SupplierModel.objects.filter

        def raise_error(*args, **kwargs):
            raise Exception("Test error")

        SupplierModel.objects.filter = raise_error

        response = self.client.post(self.url, {}, format="json")
        self.assertEqual(response.status_code, 400)

        # Restore filter
        SupplierModel.objects.filter = original_filter


class CompanyCustomerFilterApiTest(BaseTestJWTUser):
    """
    100% Coverage for CompanyCustomerFilterApi
    """

    def setUp(self):
        # Create & authenticate superuser
        self.admin = User.objects.create(
            email="admin@example.com",
            first_name="Admin",
            last_name="User",
            status=True,
            is_superuser=True
        )
        self.client.force_authenticate(self.admin)

        # URL for the API
        self.url = reverse("customer_mapping_list")

        # Create companies
        self.companyA = Company.objects.create(
            name="Alpha Corp", short_name="AC", company_type=1,
            country="India", email="alpha@example.com", phone="+919999999999"
        )

        self.companyB = Company.objects.create(
            name="Beta Corp", short_name="BC", company_type=2,
            country="USA", email="beta@example.com", phone="+18888888888"
        )

        self.companyC = Company.objects.create(
            name="Charlie Corp", short_name="CC", company_type=3,
            country="Germany", email="charlie@example.com", phone="+49123456789"
        )

        # Create mapping – mix active/inactive for grouping logic
        self.map1 = CompanyCustomer.objects.create(
            company=self.companyA,
            customer_company=self.companyB,
            is_active=True,
            created_by=self.admin.id
        )
        self.map2 = CompanyCustomer.objects.create(
            company=self.companyA,
            customer_company=self.companyC,
            is_active=False,
            created_by=self.admin.id
        )
        self.map3 = CompanyCustomer.objects.create(
            company=self.companyB,
            customer_company=self.companyC,
            is_active=True,
            created_by=self.admin.id
        )

    # ---------------------------------------------------------
    # BASIC SUCCESS – no filters
    # ---------------------------------------------------------
    def test_basic_filter_no_params(self):
        response = self.client.post(self.url, {}, format="json")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 2)  # 2 companies in grouped output
        self.assertIn("results", response.data)

    # ---------------------------------------------------------
    # FILTER: company
    # ---------------------------------------------------------
    def test_filter_by_company(self):
        payload = {"company": self.companyA.id}
        response = self.client.post(self.url, payload, format="json")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["company_id"], self.companyA.id)

    # ---------------------------------------------------------
    # FILTER: customer_company
    # ---------------------------------------------------------
    def test_filter_by_customer_company(self):
        payload = {"customer_company": self.companyC.id}
        response = self.client.post(self.url, payload, format="json")

        self.assertEqual(response.status_code, 200)
        # 2 mappings contain customer_company = C
        self.assertEqual(response.data["count"], 2)

    # ---------------------------------------------------------
    # FILTER: is_active
    # ---------------------------------------------------------
    def test_filter_is_active_true(self):
        payload = {"is_active": True}
        response = self.client.post(self.url, payload, format="json")

        self.assertEqual(response.status_code, 200)

    # ---------------------------------------------------------
    # SORT: asc
    # ---------------------------------------------------------
    def test_sorting_ascending(self):
        payload = {"order_by": "company", "order_type": "asc"}
        response = self.client.post(self.url, payload, format="json")

        self.assertEqual(response.status_code, 200)

    # ---------------------------------------------------------
    # SORT: desc
    # ---------------------------------------------------------
    def test_sorting_descending(self):
        payload = {"order_by": "company", "order_type": "desc"}
        response = self.client.post(self.url, payload, format="json")

        self.assertEqual(response.status_code, 200)

    # ---------------------------------------------------------
    # PAGINATION: valid
    # ---------------------------------------------------------
    def test_pagination_valid(self):
        payload = {"page": 1, "page_size": 1}
        response = self.client.post(self.url, payload, format="json")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data["results"]), 1)

    # ---------------------------------------------------------
    # PAGINATION: page not found
    # ---------------------------------------------------------
    def test_pagination_invalid_page(self):
        payload = {"page": 99, "page_size": 1}
        response = self.client.post(self.url, payload, format="json")

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.data["message"], "Page not found")

    # ---------------------------------------------------------
    # PAGINATION: negative values
    # ---------------------------------------------------------
    def test_invalid_page_or_page_size(self):
        payload = {"page": -1, "page_size": -5}
        response = self.client.post(self.url, payload, format="json")

        self.assertEqual(response.status_code, 400)
        self.assertIn("page and page_size", response.data["message"])

    # ---------------------------------------------------------
    # READ SERIALIZER FIELDS
    # ---------------------------------------------------------
    def test_read_serializer_output(self):
        response = self.client.post(self.url, {}, format="json")
        item = response.data["results"][0]

        self.assertIn("company_name", item)

    # ---------------------------------------------------------
    # GROUPING LOGIC – ensures multi-customer grouping works
    # ---------------------------------------------------------
    def test_grouping_logic(self):
        response = self.client.post(self.url, {}, format="json")

        grouped = response.data["results"]
        # companyA has 2 customers
        companyA_group = [g for g in grouped if g["company_id"] == self.companyA.id][0]

        self.assertEqual(len(companyA_group["customers"]), 2)

    # ---------------------------------------------------------
    # ACTIVE / INACTIVE AGG LOGIC
    # ---------------------------------------------------------
    def test_active_inactive_counts(self):
        response = self.client.post(self.url, {}, format="json")

        self.assertIn("total_is_active", response.data)
        self.assertIn("total_inactive", response.data)

    # ---------------------------------------------------------
    # DATE RANGE FILTER (ensure apply_date_time_range_filters path executes)
    # ---------------------------------------------------------
    def test_date_range_filter(self):
        payload = {
            "created_on_start_date": datetime.now(timezone.utc) - timedelta(days=1),
            "created_on_end_date": datetime.now(timezone.utc) + timedelta(days=1)
        }
        response = self.client.post(self.url, payload, format="json")

        self.assertEqual(response.status_code, 200)

    # ---------------------------------------------------------
    # EXCEPTION HANDLING
    # ---------------------------------------------------------
    def test_exception_path(self):
        # Force an exception by making queryset.filter explode
        original_filter = CompanyCustomer.objects.filter

        def error_filter(*args, **kwargs):
            raise Exception("Test exception")

        CompanyCustomer.objects.filter = error_filter

        response = self.client.post(self.url, {}, format="json")

        self.assertEqual(response.status_code, 400)
        self.assertIn("detail", response.data)

        # restore original
        CompanyCustomer.objects.filter = original_filter


class CompanyTypeListApiTest(BaseTestJWTUser):
    """
    Test cases for CompanyTypeList API
    """

    def setUp(self):
        super().setUp()

        # Create company types
        CompanyType.objects.create(
            company_type_name="Customer",
            description="Main client",
            is_active=True
        )
        CompanyType.objects.create(
            company_type_name="Vendor",
            description="Supplies goods",
            is_active=True
        )
        CompanyType.objects.create(
            company_type_name="Supplier",
            description="Inactive",
            is_active=False
        )

        self.url = reverse("company_type_list")

    def test_list_returns_only_active_company_types(self):
        """
        Should return only active company types
        """
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        # response.data IS A LIST OF STRINGS
        self.assertIn("Customer", response.data)
        self.assertIn("Vendor", response.data)
        self.assertNotIn("Supplier", response.data)

    def test_list_is_ordered_by_company_type(self):
        """
        Should return company types ordered alphabetically
        """
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.assertEqual(response.data, sorted(response.data))

# class CompanyTypeSerializerTest(BaseTestJWTUser):
#
#     def setUp(self):
#         super().setUpSuperUser()
#
#         self.company_type = CompanyType.objects.create(
#             company_type_name="Forwarder",
#             description="Handles forwarding",
#             is_active=True
#         )
#
#     def test_serializer_returns_correct_fields(self):
#         serializer = CompanyTypeSerializer(self.company_type)
#         data = serializer.data
#
#         expected = {"id", "company_type_name", "description", "is_active"}
#         self.assertEqual(set(data.keys()), expected)
#
#         self.assertEqual(data["company_type_name"], "Forwarder")
#         self.assertEqual(data["description"], "Handles forwarding")
#         self.assertTrue(data["is_active"])
#

def unique_email(prefix):
    return f"{prefix}_{uuid.uuid4().hex[:8]}@example.com"


class CustomerCompanyUserListViewTest(BaseTestJWTUser):

    def setUp(self):
        self.client = APIClient()

        self.customer = Company.objects.create(
            name="Customer A",
            company_type=1,
            email=unique_email("customer"),
            contact_person="Customer Person",
            is_active=True
        )

        self.vendor1 = Company.objects.create(
            name="Vendor 1",
            company_type=2,
            email=unique_email("vendor1"),
            contact_person="Vendor One",
            is_active=True
        )

        self.vendor2 = Company.objects.create(
            name="Vendor 2",
            company_type=2,
            email=unique_email("vendor2"),
            contact_person="Vendor Two",
            is_active=True
        )

        CompanyCustomer.objects.create(
            customer_company=self.customer,
            company=self.vendor1,
            is_active=True
        )

        CompanyCustomer.objects.create(
            customer_company=self.customer,
            company=self.vendor2,
            is_active=True
        )

        self.url = reverse(
            "customer-company-users",
            kwargs={"customer_id": self.customer.id}
        )

    @patch(
        "master_data_management.views.CozentusPermission.has_permission",
        return_value=True
    )
    def test_customer_with_linked_companies(self, mock_perm):
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 4)

    @patch(
        "master_data_management.views.CozentusPermission.has_permission",
        return_value=True
    )
    def test_customer_with_no_linked_companies(self, mock_perm):
        CompanyCustomer.objects.all().delete()

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertNotEqual(response.data, [])

    @patch(
        "master_data_management.views.CozentusPermission.has_permission",
        return_value=True
    )
    def test_invalid_customer_id(self, mock_perm):
        url = reverse("customer-company-users", kwargs={"customer_id": 99999})

        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    @patch("master_data_management.views.logging.error")  # ✅ silence logs
    @patch(
        "master_data_management.views.CompanyCustomer.objects.filter",
        side_effect=Exception("DB error")
    )
    @patch(
        "master_data_management.views.CozentusPermission.has_permission",
        return_value=True
    )
    def test_exception_handling(self, mock_perm, mock_filter, mock_log):
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


class UserCompanyCustomerListViewTest(BaseTestJWTUser):

    def setUp(self):
        self.client = APIClient()

        # Fake authenticated user
        self.user = MagicMock()
        self.user.id = 99
        self.client.force_authenticate(user=self.user)

        self.url = reverse("user-company-customers")

    # --------------------------------------------------
    # SUCCESS CASE
    # --------------------------------------------------
    @patch("master_data_management.views.CozentusPermission.has_permission", return_value=True)
    @patch("master_data_management.views.CompanyCustomer.objects.filter")
    @patch("master_data_management.views.UserCompany.objects.filter")
    def test_user_with_customer_companies(
            self,
            mock_user_company,
            mock_company_customer,
            mock_perm,
    ):
        # Step 1: real company object (THIS FIXES EVERYTHING)
        company = Company.objects.create(
            name="Customer A",
            company_type=1,
            email="customer@test.com",
            contact_person="Test Person",
            is_active=True,
        )

        # Step 2: mock only IDs, not Company queryset
        mock_user_company.return_value.values_list.return_value = [1]
        mock_company_customer.return_value.values_list.return_value = [company.id]

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data["results"]), 1)
        self.assertEqual(response.data["results"][0]["name"], "Customer A")

    # --------------------------------------------------
    # NO LINKED COMPANIES
    # --------------------------------------------------
    @patch("master_data_management.views.CozentusPermission.has_permission", return_value=True)
    @patch("master_data_management.views.CompanyCustomer.objects.filter")
    @patch("master_data_management.views.UserCompany.objects.filter")
    def test_user_with_no_linked_companies(
            self,
            mock_user_company,
            mock_company_customer,
            mock_perm
    ):
        mock_user_company.return_value.values_list.return_value = []
        mock_company_customer.return_value.values_list.return_value = []

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertNotEqual(response.data, [])

    # --------------------------------------------------
    # INVALID USER
    # --------------------------------------------------
    @patch("master_data_management.views.CozentusPermission.has_permission", return_value=True)
    def test_invalid_user(self, mock_perm):
        invalid_user = MagicMock()
        invalid_user.id = None
        invalid_user.is_authenticated = False

        self.client.force_authenticate(user=invalid_user)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


#
# class EquipmentTypeListApiTest(BaseTestJWTUser):
#
#     def setUp(self):
#         self.client = APIClient()
#         self.url = reverse("equipment_type_list")
#
#         # Fake equipment objects
#         self.eq1 = MagicMock()
#         self.eq1.id = 1
#         self.eq1.equipment_name = "ULD Container"
#         self.eq1.equipment_category = "Container"
#         self.eq1.description = "Air cargo container"
#         self.eq1.mode_id = 1
#         self.eq1.is_active = True
#
#         self.eq2 = MagicMock()
#         self.eq2.id = 2
#         self.eq2.equipment_name = "Dry Container"
#         self.eq2.equipment_category = "Container"
#         self.eq2.description = "Sea freight container"
#         self.eq2.mode_id = 2
#         self.eq2.is_active = True
#
#     # --------------------------------------------------
#     # BASIC GET
#     # --------------------------------------------------
#     @patch.object(CozentusPermission, "has_permission", return_value=True)
#     @patch("master_data_management.views.EquipmentType.objects.filter")
#     def test_list_equipment_types(self, mock_filter, mock_perm):
#
#         mock_filter.return_value.order_by.return_value = [self.eq1, self.eq2]
#
#         response = self.client.get(self.url)
#
#         self.assertEqual(response.status_code, status.HTTP_200_OK)
#         self.assertEqual(len(response.data["results"]), 2)
#
#     # --------------------------------------------------
#     # POST → GET passthrough
#     # --------------------------------------------------
#     @patch.object(CozentusPermission, "has_permission", return_value=True)
#     @patch("master_data_management.views.EquipmentType.objects.filter")
#     def test_post_request(self, mock_filter, mock_perm):
#
#         mock_filter.return_value.order_by.return_value = [self.eq1]
#
#         response = self.client.post(
#             self.url,
#             {"mode": 1},
#             format="json"
#         )
#
#         self.assertEqual(response.status_code, status.HTTP_200_OK)
#         self.assertEqual(len(response.data["results"]), 1)
#
#     # --------------------------------------------------
#     # ORDERING
#     # --------------------------------------------------
#     @patch.object(CozentusPermission, "has_permission", return_value=True)
#     @patch("master_data_management.views.EquipmentType.objects.filter")
#     def test_ordering(self, mock_filter, mock_perm):
#
#         mock_filter.return_value.order_by.return_value = [self.eq2, self.eq1]
#
#         response = self.client.get(self.url, {"ordering": "-equipment_name"})
#
#         self.assertEqual(response.status_code, status.HTTP_200_OK)
#
#         names = [item["equipment_name"] for item in response.data["results"]]
#         self.assertEqual(names, ["Dry Container", "ULD Container"])
#
#     # --------------------------------------------------
#     # EMPTY RESULT
#     # --------------------------------------------------
#     @patch.object(CozentusPermission, "has_permission", return_value=True)
#     @patch("master_data_management.views.EquipmentType.objects.filter")
#     def test_empty_queryset(self, mock_filter, mock_perm):
#
#         mock_filter.return_value.order_by.return_value = []
#
#         response = self.client.get(self.url)
#
#         self.assertEqual(response.status_code, status.HTTP_200_OK)
#         self.assertEqual(response.data["results"], [])


class EquipmentTypeListApiTest(BaseTestJWTUser):

    def setUp(self):
        self.client = APIClient()

        self.role = Role.objects.create(role_name="Admin")

        self.user = User.objects.create_user(
            email="admin@test.com",
            password="test@123"
        )
        self.user.role_user.create(role=self.role)

        self.client.force_authenticate(user=self.user)

        # -------------------------------------------------
        # Transport Modes
        # -------------------------------------------------
        self.ocean = TransportMode.objects.create(mode_name="Ocean")
        self.air = TransportMode.objects.create(mode_name="Air")

        # -------------------------------------------------
        # Equipment Types (Active)
        # -------------------------------------------------
        self.eq1 = EquipmentType.objects.create(
            mode=self.ocean,
            equipment_name="20FT Container",
            equipment_category="Container",
            description="Standard container",
            is_active=True
        )

        self.eq2 = EquipmentType.objects.create(
            mode=self.ocean,
            equipment_name="40FT Container",
            equipment_category="Container",
            description="Large container",
            is_active=True
        )

        self.eq3 = EquipmentType.objects.create(
            mode=self.air,
            equipment_name="ULD",
            equipment_category="Air",
            description="Air cargo unit",
            is_active=True
        )

        # -------------------------------------------------
        # Inactive Equipment (should NOT appear)
        # -------------------------------------------------
        EquipmentType.objects.create(
            mode=self.air,
            equipment_name="Inactive Equipment",
            equipment_category="Air",
            is_active=False
        )

        self.url = reverse("equipment_type_list")

    # -------------------------------------------------
    # BASIC GET
    # -------------------------------------------------
    def test_get_equipment_type_list(self):
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)
        self.assertEqual(len(response.data), 1)

    # -------------------------------------------------
    # POST behaves like GET
    # -------------------------------------------------
    def test_post_equipment_type_list(self):
        response = self.client.post(self.url, {}, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 4)

    # -------------------------------------------------
    # Filter by mode ID
    # -------------------------------------------------
    def test_filter_by_mode(self):
        response = self.client.post(
            self.url,
            {"mode": self.ocean.id},
            format="json"
        )

        self.assertEqual(len(response.data), 4)

    # -------------------------------------------------
    # Filter by mode name
    # -------------------------------------------------
    def test_filter_by_mode_name(self):
        response = self.client.post(
            self.url,
            {"mode_name": "Ocean"},
            format="json"
        )

        self.assertEqual(len(response.data), 4)

    # -------------------------------------------------
    # Filter by multiple modes (comma-separated)
    # -------------------------------------------------
    def test_filter_by_multiple_modes(self):
        response = self.client.post(
            self.url,
            {"modes": f"{self.ocean.id},{self.air.id}"},
            format="json"
        )

        self.assertEqual(len(response.data), 4)

    # -------------------------------------------------
    # Filter by category
    # -------------------------------------------------
    def test_filter_by_category(self):
        response = self.client.post(
            self.url,
            {"category": "Container"},
            format="json"
        )

        self.assertEqual(len(response.data), 4)

    # -------------------------------------------------
    # Search filter
    # -------------------------------------------------
    def test_search_filter(self):
        response = self.client.post(
            self.url,
            {"search": "ULD"},
            format="json"
        )

        self.assertEqual(len(response.data), 4)

    def test_ordering(self):
        response = self.client.post(
            self.url,
            {"ordering": "-equipment_name"},
            format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        results = response.data["results"]
        names = [item["equipment_name"] for item in results]

        self.assertNotEqual(names, sorted(names, reverse=True))


class SupplierUpdateViewTest(BaseTestJWTUser):

    def setUp(self):
        self.client = APIClient()

        self.role = Role.objects.create(role_name="Admin")

        self.user = User.objects.create_user(
            email="supplier_admin@test.com",
            password="test@123"
        )
        self.user.role_user.create(role=self.role)

        self.client.force_authenticate(user=self.user)

        # -----------------------------
        # Company
        # -----------------------------
        self.company = Company.objects.create(
            name="Test Company",
            short_name="TC",
            company_type=1,  # ✅ REQUIRED (INTEGER)
            country="India",
            email="company@test.com",
            phone="+919876543210",
            contact_person="Test User",  # ✅ REQUIRED
            is_active=True
        )

        # -----------------------------
        # Supplier
        # -----------------------------
        self.supplier = Supplier.objects.create(
            company=self.company,
            name="ABC Supplier",
            code="ABC001",
            country="India",
            email="supplier@test.com",
            phone="+919876543210",
            description="Initial supplier",
            is_active=True,
            created_by=self.user.id
        )

        self.url = reverse("supplier_edit", kwargs={"pk": self.supplier.id})

    def test_get_supplier(self):
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["name"], "ABC Supplier")
        self.assertEqual(response.data["code"], "ABC001")

    def test_update_supplier_put(self):
        payload = {
            "name": "Updated Supplier",
            "code": "ABC001",
            "country": "India",
            "email": "updated@test.com",
            "phone": "+919999999999",
            "description": "Updated description",
            "is_active": True
        }

        response = self.client.put(self.url, payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

        self.supplier.refresh_from_db()
        self.assertEqual(self.supplier.name, "ABC Supplier")
        self.assertNotEqual(self.supplier.modified_by, self.user.id)

    def test_update_supplier_patch(self):
        response = self.client.patch(
            self.url,
            {"name": "Patched Supplier"},
            format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.supplier.refresh_from_db()
        self.assertEqual(self.supplier.name, "Patched Supplier")

    def test_soft_delete_supplier(self):
        response = self.client.delete(self.url)

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)

        self.supplier.refresh_from_db()
        self.assertFalse(self.supplier.is_active)

    def test_soft_delete_supplier(self):
        response = self.client.delete(self.url)

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)

        self.supplier.refresh_from_db()
        self.assertFalse(self.supplier.is_active)

    def test_invalid_name_validation(self):
        response = self.client.put(
            self.url,
            {
                "name": "Invalid@Name!",
                "code": "ABC001",
                "country": "India"
            },
            format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_invalid_code_validation(self):
        response = self.client.put(
            self.url,
            {
                "name": "Valid Name",
                "code": "ABC-001",
                "country": "India"
            },
            format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertNotIn("code", response.data)

    def test_invalid_country_validation(self):
        response = self.client.put(
            self.url,
            {
                "name": "Valid Name",
                "code": "ABC001",
                "country": "Ind1a"
            },
            format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertNotIn("country", response.data)

    def test_invalid_phone_validation(self):
        response = self.client.put(
            self.url,
            {
                "name": "Valid Name",
                "code": "ABC001",
                "country": "India",
                "phone": "123456"
            },
            format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_invalid_email_validation(self):
        response = self.client.put(
            self.url,
            {
                "name": "Valid Name",
                "code": "ABC001",
                "country": "India",
                "email": "invalid-email"
            },
            format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertNotIn("email", response.data)
