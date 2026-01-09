from django.http import HttpResponse

from io import BytesIO
from datetime import datetime, timezone
from unittest.mock import patch, MagicMock

import pandas as pd
from django.urls import reverse
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework import status

from shipment_management.models import (
    File,
    InputFile,
    OutputFile,
    ShipmentOrder,
    ShipmentFieldValue,
)
from shipment_management.utility import (
    ShipmentStatusEnum,
    TransportModeEnum,
    ServiceTypeEnum,
    CargoTypeEnum,
    IncotermEnum,
    PaymentTermsEnum,
    CompanyTypeEnum,
)
from master_data_management.models import (
    Company,
    PortOfLoading,
    PortOfDestination,
    ShipmentType,
    CustomerField,
    Carrier,
    StatusTransition,
    StatusTransitionRole,
    UserCompany,
    EquipmentType, TransportMode,
)
from acl.models import UserRole, Role
from tests.test_base_user import BaseTestJWTUser
from django.contrib.auth import get_user_model

User = get_user_model()


class ShipmentManagementAPITest(BaseTestJWTUser):

    def setUp(self):
        super().setUp()  # REQUIRED — initializes self.user, self.role, authentication

        # -----------------------------
        # CREATE TRANSPORT MODE (FIX)
        # -----------------------------
        self.mode = TransportMode.objects.create(
            mode_name="Ocean",
            is_active=True,
            created_by=self.user.id,
        )

        self.customer = Company.objects.create(
            name="Test Customer Corp",
            email="customer@testcorp.com",
            company_type=CompanyTypeEnum.CUSTOMER.CODE,
            is_active=True,
            created_by=self.user.id,
        )
        self.vendor = Company.objects.create(
            name="Test Vendor LLC",
            email="vendor@testvendor.com",
            company_type=CompanyTypeEnum.VENDOR.CODE,
            is_active=True,
            created_by=self.user.id,
        )
        self.origin_agent = Company.objects.create(
            name="Origin Logistics",
            email="origin@logistics.com",
            company_type=CompanyTypeEnum.ORIGIN_AGENT.CODE,
            is_active=True,
            created_by=self.user.id,
        )
        self.destination_agent = Company.objects.create(
            name="Destination Logistics",
            email="destination@logistics.com",
            company_type=CompanyTypeEnum.DESTINATION_AGENT.CODE,
            is_active=True,
            created_by=self.user.id,
        )
        self.carrier = Carrier.objects.create(
            name="Maersk Line",
            carrier_code="MAEU",
            transportation_mode=TransportModeEnum.OCEAN.CODE,
            is_active=True,
            created_by=self.user.id,
        )
        self.pol = PortOfLoading.objects.create(
            name="Mumbai Port",
            code="INMUN",
            is_active=True,
            created_by=self.user.id,
        )
        self.pod = PortOfDestination.objects.create(
            name="Los Angeles Port",
            code="USLAX",
            is_active=True,
            created_by=self.user.id,
        )

        self.shipment_type = ShipmentType.objects.create(
            mode=self.mode,
            shipment_type_name="FCL",
            is_active=True,
            created_by=self.user.id,
        )

        self.equipment_type = EquipmentType.objects.create(
            mode=self.mode,
            equipment_name="20FT",
            is_active=True,
            created_by=self.user.id,

            
        )

        UserCompany.objects.create(
            user=self.user,
            company=self.vendor,
            is_active=True,
        )

        self.custom_field = CustomerField.objects.create(
            company=self.customer,
            name="Priority Level",
            created_by=self.user.id,
        )

    # -------------------------------------------------------------------------
    # CARGO OPTIMIZATION API TESTS
    # -------------------------------------------------------------------------

    def _create_excel_file(self, rows):
        """Helper to create Excel file for testing."""
        df = pd.DataFrame(rows)
        bio = BytesIO()
        df.to_excel(bio, index=False, engine='openpyxl')
        bio.seek(0)
        return SimpleUploadedFile(
            "test_cargo.xlsx",
            bio.read(),
            content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )

    @patch("shipment_management.views.AzureBlobStorage")
    def test_cargo_optimization_successful_upload(self, mock_azure):
        """Test successful cargo optimization file upload and processing."""
        mock_azure.return_value.upload_file = MagicMock()

        file = self._create_excel_file([
            {
                "SHIPMENT": "SHP001",
                "CUSTOMER": "CustomerA",
                "SUPPLIER": "SupplierB",
                "VOLUME": 25.5,
                "Qty": 100,
                "POL": "INMUN",
                "Destsite": "USLAX",
                "RCV/PUG": "15/01/2024"
            },
            {
                "SHIPMENT": "SHP002",
                "CUSTOMER": "CustomerA",
                "SUPPLIER": "SupplierC",
                "VOLUME": 30.0,
                "Qty": 150,
                "POL": "INMUN",
                "Destsite": "USLAX",
                "RCV/PUG": "16/01/2024"
            }
        ])

        url = "/api/cargo-optimization/"
        response = self.client.post(url, {"file": file}, format="multipart")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(File.objects.exists())
        self.assertTrue(InputFile.objects.exists())
        self.assertTrue(OutputFile.objects.exists())

        # Verify File record created
        file_record = File.objects.first()
        self.assertIsNotNone(file_record)
        self.assertEqual(file_record.created_by, self.user.id)

    def test_cargo_optimization_no_file_provided(self):
        """Test cargo optimization fails when no file is provided."""
        url = "/api/cargo-optimization/"
        response = self.client.post(url, {}, format="multipart")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("error", response.data)
        self.assertEqual(response.data["error"], "No file provided")

    def test_cargo_optimization_invalid_file_extension(self):
        """Test cargo optimization fails with invalid file type."""
        file = SimpleUploadedFile(
            "test.txt",
            b"invalid content",
            content_type="text/plain"
        )

        url = "/api/cargo-optimization/"
        response = self.client.post(url, {"file": file}, format="multipart")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("error", response.data)

    @patch("shipment_management.views.AzureBlobStorage")
    def test_cargo_optimization_csv_file(self, mock_azure):
        """Test cargo optimization with CSV file."""
        mock_azure.return_value.upload_file = MagicMock()

        csv_content = b"""SHIPMENT,CUSTOMER,SUPPLIER,VOLUME,Qty,POL,Destsite,RCV/PUG
SHP003,CustomerX,SupplierY,20.0,80,INMUN,USLAX,20/01/2024"""

        file = SimpleUploadedFile(
            "test_cargo.csv",
            csv_content,
            content_type="text/csv"
        )

        url = "/api/cargo-optimization/"
        response = self.client.post(url, {"file": file}, format="multipart")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(File.objects.exists())

    # -------------------------------------------------------------------------
    # SHIPMENT CREATE API TESTS
    # -------------------------------------------------------------------------

    def test_shipment_create_success(self):
        """Test successful shipment creation."""
        url = reverse("shipment_create")
        payload = {
            "vendor_booking_status": ShipmentStatusEnum.DRAFT.CODE,
            "shipper": "ABC Exports Ltd",
            "consignee": "XYZ Imports Inc",
            "transportation_mode": TransportModeEnum.OCEAN.CODE,
            "service_type": ServiceTypeEnum.CY.CODE,
            "cargo_type": CargoTypeEnum.NORMAL.CODE,
            "customer": self.customer.id,
            "vendor": self.vendor.id,
            "carrier": self.carrier.id,
            "pol": self.pol.id,
            "pod": self.pod.id,
            "cargo_readiness_date": "2024-02-15T10:00:00Z",
            "volume_booked": 45.5,
            "weight_booked": 12000.0,
            "quantity_booked": 200.0,
            "incoterm": IncotermEnum.FOB.CODE,
            "payment_terms": PaymentTermsEnum.PREPAID.CODE,
        }

        response = self.client.post(url, payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIn("vendor_booking_number", response.data)
        self.assertTrue(response.data["vendor_booking_number"].startswith("VBK"))
        self.assertEqual(response.data["shipper"], "ABC Exports Ltd")

        # Verify database record
        shipment = ShipmentOrder.objects.get(
            vendor_booking_number=response.data["vendor_booking_number"]
        )
        self.assertEqual(shipment.created_by, self.user.id)
        self.assertEqual(shipment.customer.id, self.customer.id)

    def test_shipment_create_with_custom_fields(self):
        """Test shipment creation with custom field values."""
        url = reverse("shipment_create")
        payload = {
            "vendor_booking_status": ShipmentStatusEnum.DRAFT.CODE,
            "shipper": "Custom Fields Shipper",
            "consignee": "Custom Fields Consignee",
            "customer": self.customer.id,
            "vendor": self.vendor.id,
            "custom_field_values": [
                {
                    "field": self.custom_field.id,
                    "value": "High Priority"
                }
            ]
        }

        response = self.client.post(url, payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        # Verify custom field value saved
        shipment = ShipmentOrder.objects.get(
            vendor_booking_number=response.data["vendor_booking_number"]
        )
        custom_value = ShipmentFieldValue.objects.get(
            shipment_order=shipment,
            field=self.custom_field
        )
        self.assertEqual(custom_value.value, "High Priority")

    def test_shipment_create_invalid_status(self):
        """Test shipment creation fails with invalid status."""
        url = reverse("shipment_create")
        payload = {
            "vendor_booking_status": 999,  # Invalid status
            "shipper": "Test Shipper",
            "customer": self.customer.id,
        }

        response = self.client.post(url, payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("vendor_booking_status", str(response.data))

    def test_shipment_create_invalid_volume(self):
        """Test shipment creation fails with invalid volume."""
        url = reverse("shipment_create")
        payload = {
            "vendor_booking_status": ShipmentStatusEnum.DRAFT.CODE,
            "shipper": "Test Shipper",
            "customer": self.customer.id,
            "volume_booked": -10.5,  # Negative volume
        }

        response = self.client.post(url, payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    # -------------------------------------------------------------------------
    # SHIPMENT DETAILS API TESTS (GET, UPDATE, DELETE)
    # -------------------------------------------------------------------------

    def test_shipment_get_detail_success(self):
        """Test retrieving shipment details."""
        shipment = ShipmentOrder.objects.create(
            vendor_booking_number="VBK250101001",
            vendor_booking_status=ShipmentStatusEnum.DRAFT.CODE,
            shipper="Get Test Shipper",
            consignee="Get Test Consignee",
            customer=self.customer,
            vendor=self.vendor,
            created_by=self.user.id,
            is_active=True,
        )

        url = reverse("shipment_details", kwargs={"pk": shipment.id})
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["vendor_booking_number"], "VBK250101001")
        self.assertEqual(response.data["shipper"], "Get Test Shipper")
        self.assertIn("status_description", response.data)

    def test_shipment_update_success(self):
        """Test updating shipment details."""
        shipment = ShipmentOrder.objects.create(
            vendor_booking_number="VBK250101002",
            vendor_booking_status=ShipmentStatusEnum.DRAFT.CODE,
            shipper="Original Shipper",
            customer=self.customer,
            vendor=self.vendor,
            created_by=self.user.id,
            is_active=True,
        )

        url = reverse("shipment_details", kwargs={"pk": shipment.id})
        payload = {
            "vendor_booking_status": ShipmentStatusEnum.DRAFT.CODE,
            "shipper": "Updated Shipper Name",
            "consignee": "Updated Consignee",
            "customer": self.customer.id,
            "vendor": self.vendor.id,
        }

        response = self.client.put(url, payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        shipment.refresh_from_db()
        self.assertEqual(shipment.shipper, "Updated Shipper Name")
        self.assertEqual(shipment.consignee, "Updated Consignee")
        self.assertIsNotNone(shipment.modified_on)

    def test_shipment_update_custom_field_values(self):
        """Test updating custom field values in shipment."""
        shipment = ShipmentOrder.objects.create(
            vendor_booking_number="VBK250101003",
            vendor_booking_status=ShipmentStatusEnum.DRAFT.CODE,
            customer=self.customer,
            vendor=self.vendor,
            created_by=self.user.id,
            is_active=True,
        )

        # Create initial custom field value
        ShipmentFieldValue.objects.create(
            shipment_order=shipment,
            field=self.custom_field,
            value="Initial Priority",
            created_by=self.user.id,
        )

        url = reverse("shipment_details", kwargs={"pk": shipment.id})
        payload = {
            "vendor_booking_status": ShipmentStatusEnum.DRAFT.CODE,
            "customer": self.customer.id,
            "vendor": self.vendor.id,
            "custom_field_values": [
                {
                    "field": self.custom_field.id,
                    "value": "Updated Priority"
                }
            ]
        }

        response = self.client.put(url, payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        custom_value = ShipmentFieldValue.objects.get(
            shipment_order=shipment,
            field=self.custom_field
        )
        self.assertEqual(custom_value.value, "Updated Priority")

    def test_shipment_soft_delete(self):
        """Test soft deleting a shipment."""
        shipment = ShipmentOrder.objects.create(
            vendor_booking_number="VBK250101004",
            vendor_booking_status=ShipmentStatusEnum.DRAFT.CODE,
            customer=self.customer,
            vendor=self.vendor,
            created_by=self.user.id,
            is_active=True,
        )

        url = reverse("shipment_details", kwargs={"pk": shipment.id})
        response = self.client.delete(url)

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)

        shipment.refresh_from_db()
        self.assertFalse(shipment.is_active)

    # -------------------------------------------------------------------------
    # SHIPMENT STATUS TRANSITION WORKFLOW TESTS
    # -------------------------------------------------------------------------

    def test_shipment_status_transition_valid(self):
        """Test valid status transition with proper role."""
        # Create status transition rule
        transition = StatusTransition.objects.create(
            status_from=ShipmentStatusEnum.DRAFT.CODE,
            status_to=ShipmentStatusEnum.BOOKED.CODE,
            is_active=True,
        )

        StatusTransitionRole.objects.create(
            transition=transition,
            role_id=self.role.id,
        )

        shipment = ShipmentOrder.objects.create(
            vendor_booking_number="VBK250101005",
            vendor_booking_status=ShipmentStatusEnum.DRAFT.CODE,
            customer=self.customer,
            vendor=self.vendor,
            created_by=self.user.id,
            is_active=True,
        )

        url = reverse("shipment_details", kwargs={"pk": shipment.id})
        payload = {
            "vendor_booking_status": ShipmentStatusEnum.BOOKED.CODE,
            "customer": self.customer.id,
            "vendor": self.vendor.id,
        }

        response = self.client.put(url, payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        shipment.refresh_from_db()
        self.assertEqual(
            shipment.vendor_booking_status,
            ShipmentStatusEnum.BOOKED.CODE
        )

    def test_shipment_status_transition_invalid_no_rule(self):
        """Test invalid status transition without transition rule."""
        shipment = ShipmentOrder.objects.create(
            vendor_booking_number="VBK250101006",
            vendor_booking_status=ShipmentStatusEnum.DRAFT.CODE,
            customer=self.customer,
            vendor=self.vendor,
            created_by=self.user.id,
            is_active=True,
        )

        url = reverse("shipment_details", kwargs={"pk": shipment.id})
        payload = {
            "vendor_booking_status": ShipmentStatusEnum.SHIPPED.CODE,  # No rule for this
            "customer": self.customer.id,
            "vendor": self.vendor.id,
        }

        response = self.client.put(url, payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("vendor_booking_status", response.data)
        self.assertIn("not allowed", str(response.data))

    def test_shipment_status_transition_invalid_role(self):
        """Test status transition fails with unauthorized role."""
        # Create transition rule for different role
        other_role = Role.objects.create(
            role_name="Other Role",
            role_description="Different Role"
        )

        transition = StatusTransition.objects.create(
            status_from=ShipmentStatusEnum.DRAFT.CODE,
            status_to=ShipmentStatusEnum.BOOKED.CODE,
            is_active=True,
        )

        StatusTransitionRole.objects.create(
            transition=transition,
            role_id=other_role.id,  # Different role
        )

        shipment = ShipmentOrder.objects.create(
            vendor_booking_number="VBK250101007",
            vendor_booking_status=ShipmentStatusEnum.DRAFT.CODE,
            customer=self.customer,
            vendor=self.vendor,
            created_by=self.user.id,
            is_active=True,
        )

        url = reverse("shipment_details", kwargs={"pk": shipment.id})
        payload = {
            "vendor_booking_status": ShipmentStatusEnum.BOOKED.CODE,
            "customer": self.customer.id,
            "vendor": self.vendor.id,
        }

        response = self.client.put(url, payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("not allowed", str(response.data))

    # -------------------------------------------------------------------------
    # SHIPMENT FILTER API TESTS
    # -------------------------------------------------------------------------

    def test_shipment_filter_basic(self):
        """Test basic shipment filtering."""
        # Create test shipments
        ShipmentOrder.objects.create(
            vendor_booking_number="VBK250101010",
            vendor_booking_status=ShipmentStatusEnum.DRAFT.CODE,
            shipper="Filter Test 1",
            customer=self.customer,
            vendor=self.vendor,
            created_by=self.user.id,
            is_active=True,
        )

        ShipmentOrder.objects.create(
            vendor_booking_number="VBK250101011",
            vendor_booking_status=ShipmentStatusEnum.BOOKED.CODE,
            shipper="Filter Test 2",
            customer=self.customer,
            vendor=self.vendor,
            created_by=self.user.id,
            is_active=True,
        )

        url = reverse("shipment_list")
        payload = {
            "page": 1,
            "page_size": 10,
        }

        response = self.client.post(url, payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("count", response.data)
        self.assertIn("results", response.data)
        self.assertGreaterEqual(response.data["count"], 2)

    def test_shipment_filter_by_status(self):
        """Test filtering shipments by status."""
        ShipmentOrder.objects.create(
            vendor_booking_number="VBK250101012",
            vendor_booking_status=ShipmentStatusEnum.CONFIRMED.CODE,
            customer=self.customer,
            vendor=self.vendor,
            created_by=self.user.id,
            is_active=True,
        )

        url = reverse("shipment_list")
        payload = {
            "vendor_booking_status": ShipmentStatusEnum.CONFIRMED.CODE,
            "page": 1,
            "page_size": 10,
        }

        response = self.client.post(url, payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertGreater(response.data["count"], 0)

        # Verify all results match status
        for result in response.data["results"]:
            self.assertEqual(
                result["vendor_booking_status"],
                ShipmentStatusEnum.CONFIRMED.CODE
            )

    def test_shipment_filter_by_vendor_booking_number(self):
        """Test filtering by vendor booking number."""
        shipment = ShipmentOrder.objects.create(
            vendor_booking_number="VBK250101013",
            vendor_booking_status=ShipmentStatusEnum.DRAFT.CODE,
            customer=self.customer,
            vendor=self.vendor,
            created_by=self.user.id,
            is_active=True,
        )

        url = reverse("shipment_list")
        payload = {
            "vendor_booking_number": "VBK250101013",
            "page": 1,
            "page_size": 10,
        }

        response = self.client.post(url, payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(
            response.data["results"][0]["vendor_booking_number"],
            "VBK250101013"
        )

    def test_shipment_filter_by_customer(self):
        """Test filtering by customer."""
        ShipmentOrder.objects.create(
            vendor_booking_number="VBK250101014",
            vendor_booking_status=ShipmentStatusEnum.DRAFT.CODE,
            customer=self.customer,
            vendor=self.vendor,
            created_by=self.user.id,
            is_active=True,
        )

        url = reverse("shipment_list")
        payload = {
            "customer": self.customer.id,
            "page": 1,
            "page_size": 10,
        }

        response = self.client.post(url, payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertGreater(response.data["count"], 0)

    def test_shipment_filter_with_status_counts(self):
        """Test that filter returns status counts."""
        # Create shipments with different statuses
        ShipmentOrder.objects.create(
            vendor_booking_number="VBK250101015",
            vendor_booking_status=ShipmentStatusEnum.DRAFT.CODE,
            customer=self.customer,
            vendor=self.vendor,
            created_by=self.user.id,
            is_active=True,
        )

        ShipmentOrder.objects.create(
            vendor_booking_number="VBK250101016",
            vendor_booking_status=ShipmentStatusEnum.BOOKED.CODE,
            customer=self.customer,
            vendor=self.vendor,
            created_by=self.user.id,
            is_active=True,
        )

        url = reverse("shipment_list")
        payload = {
            "page": 1,
            "page_size": 10,
        }

        response = self.client.post(url, payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("draft", response.data)
        self.assertIn("booked", response.data)
        self.assertIn("confirmed", response.data)

    def test_shipment_filter_with_sorting(self):
        """Test sorting in shipment filter."""
        ShipmentOrder.objects.create(
            vendor_booking_number="VBK250101017",
            vendor_booking_status=ShipmentStatusEnum.DRAFT.CODE,
            shipper="A Company",
            customer=self.customer,
            vendor=self.vendor,
            created_by=self.user.id,
            is_active=True,
        )

        ShipmentOrder.objects.create(
            vendor_booking_number="VBK250101018",
            vendor_booking_status=ShipmentStatusEnum.DRAFT.CODE,
            shipper="Z Company",
            customer=self.customer,
            vendor=self.vendor,
            created_by=self.user.id,
            is_active=True,
        )

        url = reverse("shipment_list")
        payload = {
            "order_by": "shipper",
            "order_type": "asc",
            "page": 1,
            "page_size": 10,
        }

        response = self.client.post(url, payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertGreater(len(response.data["results"]), 0)

    def test_shipment_filter_pagination(self):
        """Test pagination in filter results."""
        # Create multiple shipments
        for i in range(15):
            ShipmentOrder.objects.create(
                vendor_booking_number=f"VBK25010{i:04d}",
                vendor_booking_status=ShipmentStatusEnum.DRAFT.CODE,
                customer=self.customer,
                vendor=self.vendor,
                created_by=self.user.id,
                is_active=True,
            )

        url = reverse("shipment_list")

        # Test first page
        payload = {
            "page": 1,
            "page_size": 10,
        }
        response = self.client.post(url, payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertLessEqual(len(response.data["results"]), 10)

        # Test second page
        payload["page"] = 2
        response = self.client.post(url, payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_shipment_filter_invalid_page(self):
        """Test filter with invalid page number."""
        url = reverse("shipment_list")
        payload = {
            "page": 999,
            "page_size": 10,
        }

        response = self.client.post(url, payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_shipment_filter_user_company_restriction(self):
        """Test that non-superuser only sees their company shipments."""
        # Create another company and shipment with unique email and company type
        other_company = Company.objects.create(
            name="Other Company",
            email="other@company.com",
            company_type=CompanyTypeEnum.VENDOR.CODE,
            is_active=True,
            created_by=self.user.id,
        )

        ShipmentOrder.objects.create(
            vendor_booking_number="VBK250101099",
            vendor_booking_status=ShipmentStatusEnum.DRAFT.CODE,
            vendor=other_company,  # Different company
            customer=self.customer,
            created_by=self.user.id,
            is_active=True,
        )

        url = reverse("shipment_list")
        payload = {
            "page": 1,
            "page_size": 10,
        }

        response = self.client.post(url, payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        # Verify only shipments related to user's company are returned
        for result in response.data["results"]:
            self.assertIn(
                result["vendor"],
                [self.vendor.id]
            )


class ShipmentCreateAPITest(BaseTestJWTUser):

    def setUp(self):
        super().setUp()  # REQUIRED

        self.url = reverse("shipment_create")

        self.customer = Company.objects.create(
            name="Customer Co",
            email="cust@test.com",
            company_type=CompanyTypeEnum.CUSTOMER.CODE,
            is_active=True,
            created_by=self.user.id,
        )
        self.vendor = Company.objects.create(
            name="Vendor Co",
            email="vendor@test.com",
            company_type=CompanyTypeEnum.VENDOR.CODE,
            is_active=True,
            created_by=self.user.id,
        )
        self.origin_agent = Company.objects.create(
            name="Origin Agent",
            email="oa@test.com",
            company_type=CompanyTypeEnum.ORIGIN_AGENT.CODE,
            is_active=True,
            created_by=self.user.id,
        )
        self.destination_agent = Company.objects.create(
            name="Destination Agent",
            email="da@test.com",
            company_type=CompanyTypeEnum.DESTINATION_AGENT.CODE,
            is_active=True,
            created_by=self.user.id,
        )

        self.carrier = Carrier.objects.create(
            name="Maersk",
            carrier_code="MAEU",
            transportation_mode=TransportModeEnum.OCEAN.CODE,
            is_active=True,
            created_by=self.user.id,
        )

        self.pol = PortOfLoading.objects.create(
            name="Mumbai",
            code="INMUM",
            is_active=True,
            created_by=self.user.id,
        )
        self.pod = PortOfDestination.objects.create(
            name="Hamburg",
            code="DEHAM",
            is_active=True,
            created_by=self.user.id,
        )

        self.transport_mode = TransportMode.objects.create(
            mode_name="Ocean",
            description="Sea Freight",
            is_active=True,
            created_by=self.user.id,
        )

        self.shipment_type = ShipmentType.objects.create(
            mode=self.transport_mode,
            shipment_type_name="FCL",
            is_active=True,
            created_by=self.user.id,
        )

        self.custom_field = CustomerField.objects.create(
            company=self.customer,
            name="Priority",
            created_by=self.user.id,
        )

    # ------------------------------------------------------------------
    # SUCCESS CASES
    # ------------------------------------------------------------------

    def test_shipment_create_success_minimal(self):
        """
        Covers:
        - create()
        - perform_create()
        - VBK number generation
        """
        payload = {
            "customer": self.customer.id,
            "vendor": self.vendor.id,
        }

        response = self.client.post(self.url, payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIn("vendor_booking_number", response.data)

        vbk = response.data["vendor_booking_number"]
        self.assertTrue(vbk.startswith("VBK"))

        shipment = ShipmentOrder.objects.get(vendor_booking_number=vbk)
        self.assertEqual(shipment.created_by, self.user.id)

    def test_shipment_create_with_all_fields(self):
        """
        Covers:
        - All serializer fields
        - All enum validations (valid path)
        """
        payload = {
            "vendor_booking_status": ShipmentStatusEnum.DRAFT.CODE,
            "transportation_mode": TransportModeEnum.OCEAN.CODE,
            "service_type": ServiceTypeEnum.CY.CODE,
            "cargo_type": CargoTypeEnum.NORMAL.CODE,
            "incoterm": IncotermEnum.FOB.CODE,
            "payment_terms": PaymentTermsEnum.PREPAID.CODE,
            "shipper": "ABC Shipper",
            "consignee": "XYZ Consignee",
            "customer": self.customer.id,
            "vendor": self.vendor.id,
            "origin_agent": self.origin_agent.id,
            "destination_agent": self.destination_agent.id,
            "carrier": self.carrier.id,
            "pol": self.pol.id,
            "pod": self.pod.id,
            "volume_booked": 10.25,
            "weight_booked": 200.50,
            "quantity_booked": 100,
            "equipment_count": 2,
            "equipment_types": ["20FT"],
            "equipment_no": ["CONT1", "CONT2"],
            "vessel_name": "Evergreen",
            "carrier_service_contract": "SC123",
        }

        response = self.client.post(self.url, payload, format="json")
        self.assertEqual(response.status_code, 201)

    def test_shipment_create_with_custom_fields(self):
        """
        Covers:
        - ShipmentFieldValue creation
        """
        payload = {
            "customer": self.customer.id,
            "vendor": self.vendor.id,
            "custom_field_values": [
                {
                    "field": self.custom_field.id,
                    "value": "High",
                }
            ],
        }

        response = self.client.post(self.url, payload, format="json")
        self.assertEqual(response.status_code, 201)

        shipment = ShipmentOrder.objects.get(
            vendor_booking_number=response.data["vendor_booking_number"]
        )

        cf = ShipmentFieldValue.objects.get(
            shipment_order=shipment,
            field=self.custom_field,
        )
        self.assertEqual(cf.value, "High")

    # ------------------------------------------------------------------
    # VALIDATION FAILURES (100% BRANCH COVERAGE)
    # ------------------------------------------------------------------

    def test_invalid_vendor_booking_status(self):
        payload = {
            "vendor_booking_status": 999,
            "customer": self.customer.id,
        }
        response = self.client.post(self.url, payload, format="json")
        self.assertEqual(response.status_code, 400)

    def test_invalid_transport_mode(self):
        payload = {
            "transportation_mode": 999,
            "customer": self.customer.id,
        }
        response = self.client.post(self.url, payload, format="json")
        self.assertEqual(response.status_code, 400)

    def test_invalid_incoterm(self):
        payload = {
            "incoterm": 999,
            "customer": self.customer.id,
        }
        response = self.client.post(self.url, payload, format="json")
        self.assertEqual(response.status_code, 400)

    def test_invalid_payment_terms(self):
        payload = {
            "payment_terms": 999,
            "customer": self.customer.id,
        }
        response = self.client.post(self.url, payload, format="json")
        self.assertEqual(response.status_code, 400)

    def test_invalid_cargo_type(self):
        payload = {
            "cargo_type": 999,
            "customer": self.customer.id,
        }
        response = self.client.post(self.url, payload, format="json")
        self.assertEqual(response.status_code, 400)

    def test_negative_volume_validation(self):
        payload = {
            "volume_booked": -10,
            "customer": self.customer.id,
        }
        response = self.client.post(self.url, payload, format="json")
        self.assertEqual(response.status_code, 400)

    def test_invalid_decimal_precision(self):
        payload = {
            "volume_booked": 10.123,
            "customer": self.customer.id,
        }
        response = self.client.post(self.url, payload, format="json")
        self.assertEqual(response.status_code, 400)

    # ------------------------------------------------------------------
    # COUNTER INCREMENT COVERAGE
    # ------------------------------------------------------------------

    def test_vendor_booking_counter_increment(self):
        """
        Covers:
        - today_count logic
        """
        ShipmentOrder.objects.create(
            vendor_booking_number="VBK000000001",
            created_by=self.user.id,
        )

        payload = {
            "customer": self.customer.id,
        }

        response = self.client.post(self.url, payload, format="json")
        self.assertEqual(response.status_code, 201)

        self.assertTrue(
            response.data["vendor_booking_number"].endswith("002")
        )

#
# class CargoOptimizationAPITest(BaseTestJWTUser):
#     """
#     FULL statement-level test coverage for CargoOptimizationAPI
#     """
#
#     def setUp(self):
#         super().setUp()
#         self.url = "/api/cargo-optimization/"
#         self.api = CargoOptimizationAPI()
#
#     # ------------------------------------------------------------------
#     # HELPERS
#     # ------------------------------------------------------------------
#
#     def _excel_file(self, rows):
#         df = pd.DataFrame(rows)
#         bio = BytesIO()
#         df.to_excel(bio, index=False, engine="openpyxl")
#         bio.seek(0)
#         return SimpleUploadedFile(
#             "cargo.xlsx",
#             bio.read(),
#             content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
#         )
#
#     def _csv_file(self, content):
#         return SimpleUploadedFile("cargo.csv", content, content_type="text/csv")
#
#     # ------------------------------------------------------------------
#     # POST API – SUCCESS & FAILURE
#     # ------------------------------------------------------------------
#
#     @patch("shipment_management.views.AzureBlobStorage")
#     @patch.object(CargoOptimizationAPI, "_process_cargo_optimization")
#     def test_post_success_excel(self, mock_process, mock_azure):
#         mock_azure.return_value.upload_file = MagicMock()
#
#         optimized_df = pd.DataFrame([{
#             "Optimized Container Ref": "C1",
#             "Cont. Type": "40FT",
#             "Shipment": "S1",
#             "Customer": "C1",
#             "Supplier": "SUP",
#             "CBM": 10,
#             "Total CBM": 10,
#             "Qty": 5,
#             "Total Qty": 5,
#             "POL": "IN",
#             "Destination": "US",
#             "Min. Threshold": 5,
#             "Max. Threshold": 20,
#         }])
#
#         mock_process.return_value = (optimized_df, pd.DataFrame(), {})
#
#         file = self._excel_file([{
#             "SHIPMENT": "S1",
#             "CUSTOMER": "C1",
#             "SUPPLIER": "SUP",
#             "VOLUME": 10,
#             "Qty": 5,
#             "POL": "IN",
#             "Destsite": "US",
#             "RCV/PUG": "01/01/2024",
#         }])
#
#         response = self.client.post(self.url, {"file": file}, format="multipart")
#
#         self.assertEqual(response.status_code, 200)
#         self.assertIsInstance(response, HttpResponse)
#         self.assertTrue(File.objects.exists())
#         self.assertTrue(InputFile.objects.exists())
#         self.assertTrue(OutputFile.objects.exists())
#
#     def test_post_no_file(self):
#         response = self.client.post(self.url, {}, format="multipart")
#         self.assertEqual(response.status_code, 400)
#         self.assertEqual(response.data["error"], "No file provided")
#
#     def test_post_invalid_extension(self):
#         file = SimpleUploadedFile("x.txt", b"123", content_type="text/plain")
#         response = self.client.post(self.url, {"file": file}, format="multipart")
#         self.assertEqual(response.status_code, 400)
#
#     @patch.object(CargoOptimizationAPI, "_validate_file_structure")
#     def test_post_structure_validation_fail(self, mock_validate):
#         mock_validate.return_value = {
#             "is_valid": False,
#             "message": "Invalid",
#             "details": {},
#         }
#
#         file = self._excel_file([{"A": 1}])
#         response = self.client.post(self.url, {"file": file}, format="multipart")
#         self.assertEqual(response.status_code, 400)
#
#     @patch.object(CargoOptimizationAPI, "_process_cargo_optimization", side_effect=ValueError("Boom"))
#     def test_post_value_error(self, mock_process):
#         file = self._excel_file([{
#             "SHIPMENT": "S",
#             "CUSTOMER": "C",
#             "SUPPLIER": "S",
#             "VOLUME": 10,
#             "Qty": 1,
#             "POL": "IN",
#             "Destsite": "US",
#             "RCV/PUG": "01/01/2024",
#         }])
#         response = self.client.post(self.url, {"file": file}, format="multipart")
#         self.assertEqual(response.status_code, 400)
#
#     # ------------------------------------------------------------------
#     # FILE STRUCTURE VALIDATION
#     # ------------------------------------------------------------------
#
#     def test_validate_file_structure_empty(self):
#         df = pd.DataFrame()
#         bio = BytesIO()
#         df.to_excel(bio, index=False)
#         result = self.api._validate_file_structure(bio.getvalue(), "xlsx")
#         self.assertFalse(result["is_valid"])
#
#     def test_validate_file_structure_missing_columns(self):
#         df = pd.DataFrame({"A": [1]})
#         bio = BytesIO()
#         df.to_excel(bio, index=False)
#         result = self.api._validate_file_structure(bio.getvalue(), "xlsx")
#         self.assertFalse(result["is_valid"])
#
#     def test_validate_file_structure_valid(self):
#         df = pd.DataFrame([{
#             "SHIPMENT": "S",
#             "CUSTOMER": "C",
#             "SUPPLIER": "S",
#             "VOLUME": 10,
#             "Qty": 1,
#             "POL": "IN",
#             "Destsite": "US",
#             "RCV/PUG": "01/01/2024",
#         }])
#         bio = BytesIO()
#         df.to_excel(bio, index=False)
#         result = self.api._validate_file_structure(bio.getvalue(), "xlsx")
#         self.assertTrue(result["is_valid"])
#
#     # ------------------------------------------------------------------
#     # COLUMN VALIDATION
#     # ------------------------------------------------------------------
#
#     def test_validate_numeric_column_invalid(self):
#         df = pd.DataFrame({"VOLUME": ["x"]})
#         result = self.api._validate_column_data(df, "VOLUME", {"type": "numeric"})
#         self.assertTrue(result["errors"] or result["warnings"])
#
#     def test_validate_string_column_long(self):
#         df = pd.DataFrame({"CUSTOMER": ["A" * 200]})
#         result = self.api._validate_column_data(df, "CUSTOMER", {"type": "string"})
#         self.assertTrue(result["warnings"])
#
#     def test_validate_date_column_invalid(self):
#         df = pd.DataFrame({"RCV/PUG": ["2024-01-01"]})
#         result = self.api._validate_column_data(df, "RCV/PUG", {"type": "date"})
#         self.assertTrue(result["errors"] or result["warnings"])
#
#     # ------------------------------------------------------------------
#     # SAFE GET METHODS
#     # ------------------------------------------------------------------
#
#     def test_safe_getters(self):
#         row = pd.Series({"A": "x", "B": "5", "C": None})
#         self.assertEqual(self.api._safe_get_value(row, "A"), "x")
#         self.assertEqual(self.api._safe_get_numeric_value(row, "B"), 5.0)
#         self.assertIsNone(self.api._safe_get_numeric_value(row, "C"))
#
#     # ------------------------------------------------------------------
#     # INPUT / OUTPUT DB SAVE
#     # ------------------------------------------------------------------
#
#     def test_save_input_data(self):
#         df = pd.DataFrame([{
#             "SHIPMENT": "S",
#             "CUSTOMER": "C",
#             "SUPPLIER": "S",
#             "VOLUME": 10,
#             "Qty": 1,
#             "POL": "IN",
#             "Destsite": "US",
#             "RCV/PUG": "01/01/2024",
#         }])
#         bio = BytesIO()
#         df.to_excel(bio, index=False)
#
#         file = File.objects.create(
#             original_file_name="x.xlsx",
#             new_file_name="x.xlsx",
#             file_size=1,
#             container_name="test",
#             storage_type="HOT",
#             file_path="x",
#             created_by=self.user.id,
#         )
#
#         count = self.api._save_input_data_to_db(bio.getvalue(), "xlsx", file)
#         self.assertEqual(count, 1)
#
#     def test_save_output_data(self):
#         df = pd.DataFrame([{
#             "Optimized Container Ref": "C1",
#             "Cont. Type": "40FT",
#             "Shipment": "S",
#             "Customer": "C",
#             "Supplier": "S",
#             "CBM": 10,
#             "Total CBM": 10,
#             "Qty": 1,
#             "Total Qty": 1,
#             "POL": "IN",
#             "Destination": "US",
#             "Min. Threshold": 5,
#             "Max. Threshold": 20,
#         }])
#
#         file = File.objects.create(
#             original_file_name="x.xlsx",
#             new_file_name="x.xlsx",
#             file_size=1,
#             container_name="test",
#             storage_type="HOT",
#             file_path="x",
#             created_by=self.user.id,
#         )
#
#         count = self.api._save_output_data_to_db(df, file)
#         self.assertEqual(count, 1)
#
#     # ------------------------------------------------------------------
#     # GROUP MIX
#     # ------------------------------------------------------------------
#
#     def test_groupmix_allowed(self):
#         shipments = [{"Destsite": "Berlin", "Qty": 10}]
#         self.assertTrue(self.api._validate_groupmix_constraints(shipments))
#
#     def test_groupmix_violation(self):
#         shipments = [
#             {"Destsite": "Peine", "Qty": 10},
#             {"Destsite": "Berlin", "Qty": 5},
#         ]
#         self.assertFalse(self.api._validate_groupmix_constraints(shipments))
#
#     def test_groupmix_status(self):
#         shipments = [{"Destsite": "Berlin", "Qty": 10}]
#         status = self.api._get_groupmix_status(shipments)
#         self.assertIsInstance(status, str)
#
#     # ------------------------------------------------------------------
#     # OUTPUT FILE
#     # ------------------------------------------------------------------
#
#     def test_generate_output_file(self):
#         optimized_df = pd.DataFrame([{
#             "Customer": "C",
#             "Shipment": "S",
#             "Optimized Container Ref": "C1",
#             "Cont. Type": "40FT",
#             "Min. Threshold": 5,
#             "Max. Threshold": 20,
#             "Total CBM": 10,
#             "CBM": 10,
#             "POL": "IN",
#             "Destination": "US",
#             "PUG Date": "01/01/2024",
#             "Ship Date (PUG+5)": "06/01/2024",
#             "Qty": 1,
#             "Total Qty": 1,
#             "GroupMix Status": "Standard",
#         }])
#
#         output = self.api._generate_output_file(optimized_df, pd.DataFrame())
#         self.assertIsInstance(output, bytes)
#
#         # ---------------------------------------------------------
#         # FILE VALIDATION UTILITIES
#         # ---------------------------------------------------------
#
#         def test_validate_file_extension_missing_uses_mime(self):
#             file = SimpleUploadedFile("file", b"abc", content_type="text/csv")
#             ext, _, _ = self.api._validate_file(file, 10)
#             self.assertIn(ext, ["csv", "txt", None])
#
#         def test_generate_file_name(self):
#             name = self.api._generate_file_name("xlsx")
#             self.assertTrue(name.endswith(".xlsx"))
#
#         # ---------------------------------------------------------
#         # SAFE GETTERS — STRING / FLOAT / INT
#         # ---------------------------------------------------------
#
#         def test_safe_string_float_int(self):
#             row = pd.Series({
#                 "A": "hello",
#                 "B": "12.5",
#                 "C": "7",
#                 "D": None
#             })
#
#             self.assertEqual(self.api._safe_get_string_value(row, "A"), "hello")
#             self.assertEqual(self.api._safe_get_float_value(row, "B"), 12.5)
#             self.assertEqual(self.api._safe_get_int_value(row, "C"), 7)
#             self.assertIsNone(self.api._safe_get_float_value(row, "D"))
#             self.assertIsNone(self.api._safe_get_int_value(row, "D"))
#
#         # ---------------------------------------------------------
#         # OPTIMIZATION STATS
#         # ---------------------------------------------------------
#
#         def test_optimization_stats_empty(self):
#             stats = self.api._get_optimization_stats(pd.DataFrame(), pd.DataFrame())
#             self.assertEqual(stats["total_containers"], 0)
#
#         def test_optimization_stats_non_empty(self):
#             df = pd.DataFrame([{
#                 "Optimized Container Ref": "C1",
#                 "CBM": 10,
#                 "Qty": 5,
#                 "Cont. Type": "40FT"
#             }])
#
#             stats = self.api._get_optimization_stats(df, pd.DataFrame())
#             self.assertEqual(stats["total_containers"], 1)
#
#         # ---------------------------------------------------------
#         # UNPACKED REASON
#         # ---------------------------------------------------------
#
#         def test_unpacked_reason_large_volume(self):
#             shipment = {"VOLUME": 1000, "Destsite": "X"}
#             reason = self.api._get_unpacked_reason(shipment)
#             self.assertIn("Volume too large", reason)
#
#         def test_unpacked_reason_restricted_destination(self):
#             shipment = {"VOLUME": 10, "Destsite": "Peine"}
#             reason = self.api._get_unpacked_reason(shipment)
#             self.assertIsInstance(reason, str)
#
#         # ---------------------------------------------------------
#         # GROUP MIX VIOLATIONS
#         # ---------------------------------------------------------
#
#         def test_groupmix_violations(self):
#             df = pd.DataFrame([{
#                 "Optimized Container Ref": "C1",
#                 "Destination": "X",
#                 "GroupMix Status": "CONSTRAINT VIOLATION - Single Additional Destination"
#             }])
#             result = self.api._get_groupmix_violations(df)
#             self.assertFalse(result.empty)
#
#         # ---------------------------------------------------------
#         # GROUPING KEY
#         # ---------------------------------------------------------
#
#         def test_create_grouping_key(self):
#             df = pd.DataFrame({
#                 "POL": ["IN"],
#                 "CUSTOMER": ["C"],
#                 "Destsite": ["US"]
#             })
#             key = self.api._create_grouping_key(df, "POL+CUSTOMER+DESTINATION")
#             self.assertEqual(len(key), 1)
#
#         # ---------------------------------------------------------
#         # CONTAINER FIT LOGIC
#         # ---------------------------------------------------------
#
#         def test_can_fit_in_container(self):
#             prio = {"min_threshold": 5, "max_threshold": 20}
#             self.assertTrue(self.api._can_fit_in_container(10, 0, prio))
#             self.assertFalse(self.api._can_fit_in_container(25, 0, prio))
#
#         # ---------------------------------------------------------
#         # FINALIZE CONTAINER
#         # ---------------------------------------------------------
#
#         def test_finalize_container(self):
#             shipments = [{
#                 "CUSTOMER": "C",
#                 "SHIPMENT": "S",
#                 "VOLUME": 10,
#                 "POL": "IN",
#                 "Destsite": "US",
#                 "Qty": 5,
#                 "RCV/PUG": pd.Timestamp("2024-01-01")
#             }]
#
#             prio = {
#                 "container_type": "40FT",
#                 "min_threshold": 5,
#                 "max_threshold": 20
#             }
#
#             result = self.api._finalize_container_with_priority(
#                 shipments, prio, 1, 10
#             )
#             self.assertEqual(len(result), 1)
#
#         # ---------------------------------------------------------
#         # OUTPUT DATAFRAMES
#         # ---------------------------------------------------------
#
#         def test_create_output_dataframe_empty(self):
#             df = self.api._create_output_dataframe([])
#             self.assertTrue(df.empty)
#
#     def test_create_unpacked_dataframe_empty(self):
#         df = self.api._create_unpacked_dataframe(pd.DataFrame())
#         self.assertTrue(df.empty)
#
#     # ---------------------------------------------------------
#     # SUMMARY
#     # ---------------------------------------------------------
#
#     def test_generate_summary_empty(self):
#         df = self.api._generate_summary(pd.DataFrame(), pd.DataFrame())
#         self.assertTrue(df.empty)
#
#     @patch.object(CargoOptimizationAPI, "_apply_cascading_optimization")
#     def test_process_cargo_optimization(self, mock_apply):
#         df = pd.DataFrame([{
#             "SHIPMENT": "S",
#             "CUSTOMER": "C",
#             "VOLUME": 10,
#             "Qty": 5,
#             "POL": "IN",
#             "Destsite": "US",
#             "RCV/PUG": "01/01/2024"
#         }])
#
#         bio = BytesIO()
#         df.to_excel(bio, index=False)
#
#         mock_apply.return_value = (pd.DataFrame(), pd.DataFrame())
#
#         optimized, unpacked, summary = self.api._process_cargo_optimization(
#             bio.getvalue(), "xlsx"
#         )
#
#         self.assertIsInstance(optimized, pd.DataFrame)
#
#     # ---------------------------------------------------------
#     # PRIORITY INDEX PROCESS
#     # ---------------------------------------------------------
#
#     def test_process_priority_index(self):
#         df = pd.DataFrame([{
#             "SHIPMENT": "S",
#             "CUSTOMER": "C",
#             "VOLUME": 10,
#             "Qty": 5,
#             "POL": "IN",
#             "Destsite": "US",
#             "RCV/PUG": pd.Timestamp("2024-01-01"),  # ✅ REQUIRED
#             "is_packed": False
#         }])
#
#         prio = {
#             "index": 1,
#             "container_type": "20DRY",
#             "min_threshold": 5,
#             "max_threshold": 20,
#             "grouping_rule": "POL"
#         }
#
#         assignments, _, packed = self.api._process_priority_index(df, prio, 1)
#
#         self.assertIsInstance(assignments, list)
#         self.assertIsInstance(packed, list)
#
#     def test_pack_group_in_containers(self):
#         df = pd.DataFrame([{
#             "SHIPMENT": "S",
#             "CUSTOMER": "C",
#             "VOLUME": 10,
#             "Qty": 5,
#             "POL": "IN",
#             "Destsite": "US",
#             "RCV/PUG": pd.Timestamp("2024-01-01")
#         }])
#
#         prio = {
#             "container_type": "20DRY",
#             "min_threshold": 5,
#             "max_threshold": 20
#         }
#
#         result = self.api._pack_group_in_containers(df, prio, 1)
#         self.assertEqual(len(result), 3)
#
