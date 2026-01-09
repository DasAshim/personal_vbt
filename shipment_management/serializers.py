from django.core.validators import MinValueValidator
from rest_framework import serializers
from master_data_management.serializers import CustomerFieldSerializer

from shipment_management.models import File, ShipmentOrder, ShipmentFieldValue
from .utility import ShipmentStatusEnum, TransportModeEnum, ServiceTypeEnum, CargoTypeEnum, IncotermEnum, PaymentTermsEnum

from master_data_management.models import Company, PortOfLoading, PortOfDestination, EquipmentType, ShipmentType, CustomerField, Carrier
from user_management.models import User
from acl.models import UserRole
from datetime import  datetime

import re


class FileInsertSerializer(serializers.ModelSerializer):
    file = serializers.FileField(required=True, write_only=True)

    class Meta:
        model = File
        fields = ("file",)
        read_only_fields = ("id", "created_on", "created_by", "original_file_name", "new_file_name", "file_size")

class InputFileListSerializer(serializers.ModelSerializer):
    file_id = serializers.CharField(allow_null=True, allow_blank=True, required= False)
    shipment = serializers.CharField(allow_null=True, allow_blank=True, required= False)
    customer = serializers.CharField(allow_null=True, allow_blank=True, required= False)
    supplier = serializers.CharField(allow_null=True, allow_blank=True, required= False)
    volume = serializers.CharField(allow_null=True, allow_blank=True, required= False)
    quantity = serializers.CharField(allow_null=True, allow_blank=True, required= False)
    pol = serializers.CharField(allow_null=True, allow_blank=True, required= False)
    pod = serializers.CharField(allow_null=True, allow_blank=True, required= False)
    date = serializers.CharField(allow_null=True, allow_blank=True, required= False)
    priority_index = serializers.CharField(allow_null=True, allow_blank=True, required= False)
    bucket = serializers.CharField(allow_null=True, allow_blank=True, required= False)
    container = serializers.CharField(allow_null=True, allow_blank=True, required= False)
    created_on_start_date = serializers.DateTimeField(allow_null=True, required=False)
    created_on_end_date = serializers.DateTimeField(allow_null=True, required=False)
    created_by = serializers.IntegerField(allow_null=True, required=False)
    created_by_name = serializers.CharField(allow_null=True, allow_blank=True, required=False)
    modified_on_start_date = serializers.DateTimeField(allow_null=True, required=False)
    modified_on_end_date = serializers.DateTimeField(allow_null=True, required=False)
    modified_by = serializers.IntegerField(allow_null=True, required=False)
    modified_by_name = serializers.CharField(allow_null=True, allow_blank=True, required=False)
    order_by = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    order_type = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    page = serializers.IntegerField(required=False, allow_null=True, validators=[MinValueValidator(1)])
    page_size = serializers.IntegerField(required=False, allow_null=True, validators=[MinValueValidator(1)])
    module_id = serializers.IntegerField(required=False, allow_null=True)
    export = serializers.BooleanField(required=False, allow_null=True, default=False)
    is_latest = serializers.BooleanField(required=False, allow_null=True, default=False)

class ShipmentFieldValueSerializer(serializers.ModelSerializer):
    field = serializers.PrimaryKeyRelatedField(
        queryset=CustomerField.objects.all(),
        required=True
    )
    class Meta:
        model = ShipmentFieldValue
        fields = ['field', 'value']

class ShipmentReadSerializer(serializers.ModelSerializer):
    """
    This Serializer for reading ShipmentOrder details
    """
    custom_field_values = ShipmentFieldValueSerializer(many=True, required=False)
    customer_name = serializers.CharField(source= "customer.name", read_only=True)
    carrier_name = serializers.CharField(source= "carrier.name", read_only=True)
    pol_name = serializers.CharField(source= "pol.name", read_only=True)
    pod_name = serializers.CharField(source= "pod.name", read_only=True)
    vendor_name = serializers.CharField(source= "vendor.name", read_only=True)
    origin_agent_name = serializers.CharField(source= "origin_agent.name", read_only=True)
    destination_agent_name = serializers.CharField(source="destination_agent.name", read_only=True)

    status_description = serializers.SerializerMethodField()
    transportation_mode_description = serializers.SerializerMethodField()
    service_type_description = serializers.SerializerMethodField()
    cargo_type_description = serializers.SerializerMethodField()

    class Meta:
        model = ShipmentOrder
        # fields = (
        #     "id", "vendor_booking_number", "status_description",
        #     "shipper", "consignee", "service_type_description",
        #     "cargo_readiness_date", "notify_party_1", "notify_party_2", "hs_code",
        #     "cargo_description", "marks_and_numbers", "cargo_type_description",
        #     "dangerous_goods_notes", "place_of_receipt", "place_of_delivery",
        #     "carrier", "carrier_booking_number", "customer", "customer_name",
        #     "created_on", "modified_on", "created_by", "modified_by", "is_active", "custom_field_values", "transportation_mode_description"
        # )
        fields = (
            "id",
            "vendor_booking_number",
            "vendor_booking_status",
            "status_description",
            "shipper",
            "consignee",
            "transportation_mode",
            "transportation_mode_description",
            "cargo_readiness_date",
            "service_type",
            "service_type_description",
            "hs_code",
            "cargo_description",
            "marks_and_numbers",
            "cargo_type",
            "cargo_type_description",
            "dangerous_goods_notes",
            "place_of_receipt",
            "place_of_delivery",
            "carrier",
            "carrier_name",
            "carrier_booking_number",
            "customer",
            "customer_name",
            "notify_party_1",
            "notify_party_2",
            "volume_booked",
            "volume_actual",
            "weight_booked",
            "weight_actual",
            "quantity_booked",
            "quantity_actual",
            "incoterm",
            "payment_terms",
            "customer_reference",
            "vendor_reference",
            "agent_reference",
            "pol",
            "pol_name",
            "pod",
            "pod_name",
            "pickup_address",
            "equipment_types",
            "shipment_type",
            "equipment_count",
            "equipment_no",
            "vessel_name",
            "carrier_service_contract",
            "vendor",
            "vendor_name",
            "origin_agent",
            "origin_agent_name",
            "destination_agent",
            "destination_agent_name",
            "created_on",
            "modified_on",
            "created_by",
            "modified_by",
            "is_active",
            "custom_field_values",
        )
        read_only_fields = ("id", "vendor_booking_number", "created_on", "created_by")

    def get_status_description(self,obj):
        return ShipmentStatusEnum.get_module_name_by_id(obj.vendor_booking_status)
    def get_transportation_mode_description(self,obj):
        return TransportModeEnum.get_module_name_by_id(obj.transportation_mode)
    def get_service_type_description(self,obj):
        return ServiceTypeEnum.get_module_name_by_id(obj.service_type)
    def get_cargo_type_description(self,obj):
        return CargoTypeEnum.get_module_name_by_id(obj.cargo_type)

class ShipmentFilterSerializer(serializers.Serializer):
    """
    This serializer is for take input
    """
    # Below is for pagination input
    page = serializers.IntegerField(required=False, allow_null=True)
    page_size = serializers.IntegerField(required=False, allow_null=True)

    # Below is for sorting purpose
    order_by = serializers.CharField(max_length=100, required=False, allow_null=True, write_only=True)
    order_type = serializers.CharField(max_length=100, required=False, allow_null=True, write_only=True)

    # Filterable fields
    shipper = serializers.CharField(max_length=100, required=False, allow_blank=True, allow_null=True)
    consignee = serializers.CharField(max_length=100, required=False, allow_blank=True, allow_null=True)
    vendor_booking_number = serializers.CharField(max_length=14, required=False, allow_blank=True, allow_null=True)
    notify_party_1 = serializers.CharField(max_length=255, required=False, allow_blank=True, allow_null=True)
    notify_party_2 = serializers.CharField(max_length=255, required=False, allow_blank=True, allow_null=True)
    hs_code = serializers.CharField(required=False, max_length=100, allow_null=True, allow_blank=True)
    cargo_description = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    marks_and_numbers = serializers.CharField(required=False, max_length=255, allow_null=True, allow_blank=True)
    dangerous_goods_notes = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    place_of_receipt = serializers.CharField(required=False, max_length=255, allow_null=True, allow_blank=True)
    place_of_delivery = serializers.CharField(required=False, max_length=255, allow_null=True, allow_blank=True)
    carrier = serializers.CharField(required=False, max_length=255, allow_null=True, allow_blank=True)
    carrier_booking_number = serializers.CharField(required=False, max_length=255, allow_null=True, allow_blank=True)
    customer = serializers.IntegerField(required=False, allow_null=True)
    pol = serializers.IntegerField(required=False, allow_null=True)
    pod = serializers.IntegerField(required=False, allow_null=True)
    vessel_name = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    vendor = serializers.IntegerField(required=False, allow_null=True)
    origin_agent = serializers.IntegerField(required=False, allow_null=True)
    destination_agent = serializers.IntegerField(required=False, allow_null=True)
    created_by = serializers.IntegerField(required=False, allow_null=True)
    created_by_name = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    modified_by = serializers.IntegerField(required=False, allow_null=True)
    modified_by_name = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    created_on_start_date = serializers.DateTimeField(required=False, allow_null=True)
    created_on_end_date = serializers.DateTimeField(required=False, allow_null=True)
    modified_on_start_date = serializers.DateTimeField(required=False, allow_null=True)
    modified_on_end_date = serializers.DateTimeField(required=False, allow_null=True)

    # Choice Fields
    vendor_booking_status = serializers.IntegerField(required=False, allow_null=True)
    transportation_mode = serializers.IntegerField(required=False, allow_null=True)
    service_type = serializers.IntegerField(required=False, allow_null=True)
    cargo_type = serializers.IntegerField(required=False, allow_null=True)

    # class Meta:
    #     model = ShipmentOrder
    #     fields = (
    #         # Pagination
    #         "page", "page_size",
    #         # Sorting
    #         "order_by", "order_type",
    #         # Filters
    #         "shipper", "consignee", "vendor_booking_number",
    #         "notify_party_1", "notify_party_2", "hs_code", "cargo_description",
    #         "marks_and_numbers", "dangerous_goods_notes",
    #         "place_of_receipt", "place_of_delivery",
    #         "carrier", "carrier_booking_number",
    #         "customer", "created_by", "created_by_name",
    #         "modified_by", "modified_by_name",
    #         "created_on_start_date", "created_on_end_date",
    #         "modified_on_start_date", "modified_on_end_date",
    #         # Choice fields
    #         "vendor_booking_status", "transportation_mode",
    #         "service_type", "cargo_type",
    #     )

class ShipmentOrderInputSerializer(serializers.ModelSerializer):
    """
    Serializer for creating or updating ShipmentOrder
    """

    # ForeignKey
    customer = serializers.PrimaryKeyRelatedField(
        queryset=Company.objects.all(),
        required=False,
        allow_null=True
    )
    pol = serializers.PrimaryKeyRelatedField(
        queryset=PortOfLoading.objects.all(),
        required=False,
        allow_null=True
    )
    pod = serializers.PrimaryKeyRelatedField(
        queryset=PortOfDestination.objects.all(),
        required=False,
        allow_null=True
    )
    equipment_types = serializers.JSONField(required=False, allow_null=True)
    shipment_type = serializers.PrimaryKeyRelatedField(
        queryset=ShipmentType.objects.all(),
        required=False,
        allow_null=True
    )
    carrier = serializers.PrimaryKeyRelatedField(
        queryset=Carrier.objects.all(),
        required=False,
        allow_null=True
    )
    vendor = serializers.PrimaryKeyRelatedField(
        queryset=Company.objects.all(),
        required=False,
        allow_null=True
    )
    origin_agent = serializers.PrimaryKeyRelatedField(
        queryset=Company.objects.all(),
        required=False,
        allow_null=True
    )
    destination_agent = serializers.PrimaryKeyRelatedField(
        queryset=Company.objects.all(),
        required=False,
        allow_null=True
    )

    # Choice fields with validation
    vendor_booking_status = serializers.IntegerField(required=False, allow_null=True)
    transportation_mode = serializers.IntegerField(required=False, allow_null=True)
    service_type = serializers.IntegerField(required=False, allow_null=True)
    cargo_type = serializers.IntegerField(required=False, allow_null=True)
    incoterm = serializers.IntegerField(required=False, allow_null=True)
    payment_terms = serializers.IntegerField(required=False, allow_null=True)

    # Optional text fields
    shipper = serializers.CharField(max_length=255, required=False, allow_blank=True, allow_null=True)
    consignee = serializers.CharField(max_length=255, required=False, allow_blank=True, allow_null=True)
    hs_code = serializers.CharField(max_length=50, required=False, allow_blank=True, allow_null=True)
    cargo_description = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    marks_and_numbers = serializers.CharField(max_length=255, required=False, allow_blank=True, allow_null=True)
    dangerous_goods_notes = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    place_of_receipt = serializers.CharField(max_length=255, required=False, allow_blank=True, allow_null=True)
    place_of_delivery = serializers.CharField(max_length=255, required=False, allow_blank=True, allow_null=True)
    carrier_booking_number = serializers.CharField(max_length=100, required=False, allow_blank=True, allow_null=True)
    notify_party_1 = serializers.CharField(max_length=255, required=False, allow_blank=True, allow_null=True)
    notify_party_2 = serializers.CharField(max_length=255, required=False, allow_blank=True, allow_null=True)
    pickup_address = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    customer_reference = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    vendor_reference = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    agent_reference = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    vessel_name = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    carrier_service_contract = serializers.CharField(required=False, allow_blank=True, allow_null=True)

    # Date field
    cargo_readiness_date = serializers.DateTimeField(required=False, allow_null=True)

    # Optional numeric fields
    volume_booked = serializers.FloatField(required=False, allow_null=True)
    volume_actual = serializers.FloatField(required=False, allow_null=True)
    weight_booked = serializers.FloatField(required=False, allow_null=True)
    weight_actual = serializers.FloatField(required=False, allow_null=True)
    quantity_booked = serializers.FloatField(required=False, allow_null=True)
    quantity_actual = serializers.FloatField(required=False, allow_null=True)
    equipment_count = serializers.IntegerField(required=False, allow_null=True)
    equipment_no = serializers.JSONField(required=False, allow_null=True)

    class Meta:
        model = ShipmentOrder
        fields = (
            "vendor_booking_number",
            "vendor_booking_status",
            "shipper",
            "consignee",
            "transportation_mode",
            "service_type",
            "cargo_readiness_date",
            "notify_party_1",
            "notify_party_2",
            "hs_code",
            "cargo_description",
            "marks_and_numbers",
            "cargo_type",
            "dangerous_goods_notes",
            "place_of_receipt",
            "place_of_delivery",
            "carrier",
            "carrier_booking_number",
            "customer",
            "pol",
            "pod",
            "pickup_address",
            "equipment_types",
            "shipment_type",
            "equipment_count",
            "equipment_no",
            "vessel_name",
            "carrier_service_contract",
            "incoterm",
            "payment_terms",
            "customer_reference",
            "vendor_reference",
            "agent_reference",
            "volume_booked",
            "volume_actual",
            "weight_booked",
            "weight_actual",
            "quantity_booked",
            "quantity_actual",
            "custom_field_values",
            "vendor",
            "origin_agent",
            "destination_agent"
        )
        read_only_fields = ("vendor_booking_number",)

    def validate(self, attrs):
        status = attrs.get("vendor_booking_status")
        transport_mode = attrs.get("transportation_mode")
        incoterm = attrs.get("incoterm")
        payment = attrs.get("payment_terms")
        cargo_type = attrs.get("cargo_type")
        cargo_date_str = attrs.get("cargo_readiness_date")
        vendor = attrs.get("vendor")
        origin_agent = attrs.get("origin_agent")
        destination_agent = attrs.get("destination_agent")

        # Validate vendor_booking_status
        if status is not None:
            allowed_status_values = [e.value[0] for e in ShipmentStatusEnum]
            if status not in allowed_status_values:
                raise serializers.ValidationError({
                    "vendor_booking_status": f"Invalid status. Allowed values are: {allowed_status_values}"
                })

        # Validate transportation_mode
        if transport_mode is not None:
            allowed_mode_value = [mode.value[0] for mode in TransportModeEnum]
            if transport_mode not in allowed_mode_value:
                raise serializers.ValidationError({
                    "transportation_mode": f"Invalid mode of transport. Allowed modes are: {allowed_mode_value}"
                })

        # Validate incoterms
        if incoterm is not None:
            allowed_incoterm = [incoterm.value[0] for incoterm in IncotermEnum]
            if incoterm not in allowed_incoterm:
                raise serializers.ValidationError({
                    "incoterm": f"Invalid Incoterm. Allowed incoterms are: {allowed_incoterm}"
                })

        # Validate payment_types
        if payment is not None:
            allowed_payment_terms = [payment.value[0] for payment in PaymentTermsEnum]
            if payment not in allowed_payment_terms:
                raise serializers.ValidationError({
                    "payment_terms": f"Invalid Payment terms. Allowed Payment Terms are: {allowed_payment_terms}"
                })

        # Validate cargo_types
        if cargo_type is not None:
            allowed_cargo_types = [cargo.value[0] for cargo in CargoTypeEnum]
            if cargo_type not in allowed_cargo_types:
                raise serializers.ValidationError({
                    "cargo_types": f"Invalid cargo types. Allowed cargo types are: {allowed_cargo_types}"
                })

        # Validate cargo readiness date
        # if cargo_date_str:
        #     try:
        #         cargo_date = datetime.strptime(cargo_date_str, "%d/%m/%Y").date()
        #     except ValueError:
        #         raise serializers.ValidationError({
        #             "cargo_readiness_date": "Invalid format. Use DD/MM/YYYY."
        #         })
        #     if cargo_date < now().date():
        #         raise serializers.ValidationError({
        #             "cargo_readiness_date": "Date cannot be in the past."
        #         })

        # Validate volume and weight
        for field in ["volume_booked", "volume_actual", "weight_booked", "weight_actual"]:
            value = attrs.get(field)
            if value is not None:
                if value <= 0:
                    raise serializers.ValidationError({field: "Must be greater than 0."})
                if not re.match(r"^\d+(\.\d{1,2})?$", str(value)):
                    raise serializers.ValidationError({
                        field: "Must be numeric; max 2 decimals allowed."
                    })

        # Validate roles according to id
        # required_roles = {
        #     "vendor": "Vendor",
        #     "origin_agent": "Origin Agent",
        #     "destination_agent": "Destination Agent",
        # }
        #
        # for field, role_name in required_roles.items():
        #     user = attrs.get(field)
        #     if user:
        #         try:
        #             role_id = Role.objects.get(role_name=role_name).id
        #         except Role.DoesNotExist:
        #             raise serializers.ValidationError(
        #                 {field: f"Role '{role_name}' not found in Role table"}
        #             )
        #
        #         user_role_ids = UserRole.objects.filter(user=user).values_list("role_id", flat=True)
        #
        #         if role_id not in user_role_ids:
        #             raise serializers.ValidationError({
        #                 field: f"Selected user does not have required role '{role_name}'"
        #             })

        # Conditional validation when vendor_booking_status = Booked
        if status == 10:
            mandatory_fields = ["vendor", "origin_agent", "destination_agent"]
            missing_fields = [
                field for field in mandatory_fields
                if attrs.get(field) in (None, "", [])
            ]
            if missing_fields:
                raise serializers.ValidationError({
                    field: "This field is required when vendor_booking_status is Booked"
                    for field in missing_fields
                })
            mandatory_size_fields = ["volume_booked", "weight_booked", "quantity_booked"]
            missing_size_fields = [
                field for field in mandatory_size_fields
                if attrs.get(field) in (None, "", [])
            ]
            if missing_size_fields:
                raise serializers.ValidationError({
                    field: "This field is required when vendor_booking_status is Booked"
                    for field in missing_size_fields
                })

        # Conditional validation when vendor_booking_status = Shipped
        if status == 25:
            mandatory_size_fields = ["volume_actual", "weight_actual", "quantity_actual"]
            missing_size_fields = [
                field for field in mandatory_size_fields
                if attrs.get(field) in (None, "", [])
            ]
            if missing_size_fields:
                raise serializers.ValidationError({
                    field: "This field is required when vendor_booking_status is Booked"
                    for field in missing_size_fields
                })

        return attrs

    custom_field_values = ShipmentFieldValueSerializer(many=True, required=False)

    def create(self, validated_data):
        custom_field_values = validated_data.pop('custom_field_values',[])
        shipment_order = ShipmentOrder.objects.create(**validated_data)

        for values in custom_field_values:
            ShipmentFieldValue.objects.create(
                shipment_order=shipment_order,
                **values
            )

        return shipment_order

    def update(self, instance, validated_data):
        custom_field_values_data = validated_data.pop("custom_field_values", None)

        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()

        if custom_field_values_data is not None:

            # existing values for this shipment
            existing_values = {
                val.field_id: val for val in instance.custom_field_values.all()
            }

            for field_data in custom_field_values_data:

                field_obj = field_data.get("field")
                field_id = field_obj.id if field_obj else None
                value = field_data.get("value")

                if not field_obj:
                    raise serializers.ValidationError({
                        "custom_field_values": f"Field with ID={field_id} does not exist in master field table."
                    })
                if field_id in existing_values:
                    field_value_obj = existing_values[field_id]

                    if field_value_obj.value != value:
                        field_value_obj.value = value
                        field_value_obj.modified_by = self.context["request"].user.id
                        field_value_obj.save(update_fields=["value", "modified_on", "modified_by"])
                else:
                    instance.custom_field_values.create(
                        field=field_obj,
                        value=value,
                        created_by=self.context["request"].user.id
                    )

        return instance