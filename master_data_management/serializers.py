from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers
from .models import PortOfLoading, PortOfDestination, CustomerField, Carrier, Company, UserCompany, Supplier,   CompanyCustomer, TransportMode, ShipmentType, EquipmentType, CompanyType, Incoterm
from shipment_management.utility import CompanyTypeEnum, TransportModeEnum
import re
import pytz
import logging
from django.db import transaction
from django.utils import timezone

from django.core.validators import validate_email
from django.core.exceptions import ValidationError as DjangoValidationError

from .utility import get_company_info, validate_decimal_coordinate


class PortOfLoadingSerializer(serializers.ModelSerializer):
    class Meta:
        model = PortOfLoading
        fields = ('id', 'name', 'code', 'country', 'unlocode', 'timezone', 'is_active', "latitude", "longitude",
                  'address', 'description', 'created_on', 'created_by', 'supplyx_code')
        read_only_fields = ['id']

    def validate(self, data):
        """
        validation for create/update operations.
        """
        name = data.get('name')
        code = data.get('code')
        country = data.get('country')
        unlocode = data.get('unlocode')
        latitude = data.get('latitude')
        longitude = data.get('longitude')
        address = data.get('address')
        description = data.get('description')

        # Validation for name
        if not name:
            raise serializers.ValidationError({"name": "Port name is required."})
        if not re.match(r"^[A-Za-z\s\-.,']+$", name):
            raise serializers.ValidationError({"name": "Port name must contain only alphabets and punctuation"})
        if len(name) > 50:
            raise serializers.ValidationError({"name": "Port name must be less than 50 characters."})

        # Validation for code
        if not code:
            raise serializers.ValidationError({"code": "Port code is required."})
        # if not re.match(r"^[A-Z0-9]{2,10}$", code):
        #     raise serializers.ValidationError({"code": "Code must be 2–10 uppercase letters or numbers."})

        # Validation for UN/LOCODE
        if unlocode:  # Only validate if it's provided
            if not re.match(r"^[A-Z]{2}[A-Z0-9]{3}$", unlocode):
                raise serializers.ValidationError({"unlocode": "UN/LOCODE must be 5 characters (e.g., 'INMAA')."})

        # Validation for country
        if not country:
            raise serializers.ValidationError({"country": "Country is required."})

        # Validation for latitude and longitude
        validate_decimal_coordinate(latitude, "latitude", -90, 90)
        validate_decimal_coordinate(longitude, "longitude", -180, 180)

        # Validation for address
        if address and len(address) > 255:
            raise serializers.ValidationError({"address": "Address cannot exceed 255 characters."})

        # Validation for description
        if description and len(description) > 500:
            raise serializers.ValidationError({"description": "Description cannot exceed 500 characters."})

        # Validation for unique record
        existing = PortOfLoading.objects.filter(code=code, unlocode=unlocode)
        if self.instance:
            existing = existing.exclude(pk=self.instance.pk)
        if existing.exists():
            raise serializers.ValidationError({"detail": "Port with this code and UN/LOCODE already exists."})

        return data


class PortOfDestinationSerializer(serializers.ModelSerializer):
    class Meta:
        model = PortOfDestination
        fields = ('id', 'name', 'code', 'country', 'unlocode', 'timezone', 'is_active', "latitude", "longitude",
                  'address', 'description', 'created_on', 'created_by', 'supplyx_code')
        read_only_fields = ['id']

    def validate(self, data):
        """
        validation for create/update operations.
        """
        name = data.get('name')
        code = data.get('code')
        country = data.get('country')
        unlocode = data.get('unlocode')
        timezone = data.get('timezone')
        latitude = data.get('latitude')
        longitude = data.get('longitude')
        address = data.get('address')
        description = data.get('description')

        # Validation for name
        if not name:
            raise serializers.ValidationError({"name": "Port name is required."})
        if not re.match(r"^[A-Za-z\s\-.,']+$", name):
            raise serializers.ValidationError({"name": "Port name must contain only alphabets and punctuation"})
        if len(name) > 50:
            raise serializers.ValidationError({"name": "Port name must be less than 50 characters."})

        # Validation for code
        if not code:
            raise serializers.ValidationError({"code": "Port code is required."})

        # Validation for UN/LOCODE
        if unlocode:
            if not re.match(r"^[A-Z]{2}[A-Z0-9]{3}$", unlocode):
                raise serializers.ValidationError({"unlocode": "UN/LOCODE must be 5 characters (e.g., 'INMAA')."})

        # Validation for country
        if not country:
            raise serializers.ValidationError({"country": "Country is required."})

        # Validation for latitude and longitude
        validate_decimal_coordinate(latitude, "latitude", -90, 90)
        validate_decimal_coordinate(longitude, "longitude", -180, 180)

        # Validation for address
        if address and len(address) > 255:
            raise serializers.ValidationError({"address": "Address cannot exceed 255 characters."})

        # Validation for description
        if description and len(description) > 500:
            raise serializers.ValidationError({"description": "Description cannot exceed 500 characters."})

        # Validation for unique record
        existing = PortOfDestination.objects.filter(code=code, unlocode=unlocode)
        if self.instance:
            existing = existing.exclude(pk=self.instance.pk)
        if existing.exists():
            raise serializers.ValidationError({"detail": "Port with this code and UN/LOCODE already exists."})

        return data


class CustomerFieldSerializer(serializers.ModelSerializer):
    id = serializers.IntegerField(required=False)

    class Meta:
        model = CustomerField
        fields = ['id', 'name']


class PortOfLoadingFilterSerializer(serializers.Serializer):
    search = serializers.CharField(required=False, allow_blank=True, allow_null=True)

    name = serializers.CharField(max_length=50, required=False, allow_blank=True, allow_null=True)
    code = serializers.CharField(max_length=20, required=False, allow_blank=True, allow_null=True)
    country = serializers.CharField(max_length=20, required=False, allow_blank=True, allow_null=True)
    timezone = serializers.CharField(max_length=50, required=False, allow_blank=True, allow_null=True)
    unlocode = serializers.CharField(max_length=50, required=False, allow_null=True, allow_blank=True)
    latitude = serializers.DecimalField(max_digits=9, decimal_places=6, required=False, allow_null=True)
    longitude = serializers.DecimalField(max_digits=9, decimal_places=6, required=False, allow_null=True)
    address = serializers.CharField(required=False, max_length=250, allow_null=True, allow_blank=True)
    description = serializers.CharField(required=False, max_length=250, allow_null=True, allow_blank=True)
    is_active = serializers.BooleanField(required=False, allow_null=True)
    created_by = serializers.IntegerField(required=False, allow_null=True)
    modified_by = serializers.IntegerField(required=False, allow_null=True)

    order_by = serializers.CharField(max_length=100, required=False, allow_blank=True, allow_null=True, write_only=True)
    order_type = serializers.ChoiceField(choices=["asc", "desc"], required=False, allow_blank=True, allow_null=True)
    page = serializers.IntegerField(default=1, allow_null=True)
    page_size = serializers.IntegerField(default=50, allow_null=True)


class PortOfDestinationFilterSerializer(serializers.Serializer):
    search = serializers.CharField(required=False, allow_blank=True, allow_null=True)

    name = serializers.CharField(max_length=50, required=False, allow_blank=True, allow_null=True)
    code = serializers.CharField(max_length=20, required=False, allow_blank=True, allow_null=True)
    country = serializers.CharField(max_length=20, required=False, allow_blank=True, allow_null=True)
    unlocode = serializers.CharField(max_length=50, required=False, allow_null=True, allow_blank=True)
    timezone = serializers.CharField(max_length=50, required=False, allow_blank=True, allow_null=True)
    latitude = serializers.DecimalField(max_digits=9, decimal_places=6, required=False, allow_null=True)
    longitude = serializers.DecimalField(max_digits=9, decimal_places=6, required=False, allow_null=True)
    address = serializers.CharField(required=False, max_length=250, allow_null=True, allow_blank=True)
    description = serializers.CharField(required=False, max_length=250, allow_null=True, allow_blank=True)
    is_active = serializers.BooleanField(required=False, allow_null=True)
    created_by = serializers.IntegerField(required=False, allow_null=True)
    modified_by = serializers.IntegerField(required=False, allow_null=True)

    order_by = serializers.CharField(max_length=100, required=False, allow_blank=True, allow_null=True, write_only=True)
    order_type = serializers.ChoiceField(choices=["asc", "desc"], required=False, allow_blank=True, allow_null=True)
    page = serializers.IntegerField(default=1, allow_null=True)
    page_size = serializers.IntegerField(default=50, allow_null=True)


class CompanySerializer(serializers.ModelSerializer):
    custom_fields = CustomerFieldSerializer(many=True, required=False)

    name = serializers.CharField(required=True, max_length=255)
    short_name = serializers.CharField(required=False, max_length=50, allow_null=True, allow_blank=True)
    company_type = serializers.IntegerField(required=True)
    email = serializers.EmailField(required=False, allow_blank=True, allow_null=True)
    phone = serializers.CharField(required=False, max_length=50, allow_null=True, allow_blank=True)
    parent_company = serializers.IntegerField(required=False, allow_null=True)
    contact_person = serializers.CharField(required=False, max_length=100, allow_null=True, allow_blank=True)
    address = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    country = serializers.CharField(required=False, max_length=100, allow_null=True, allow_blank=True)
    supplyx_code = serializers.CharField(required=False, max_length=250, allow_null=True, allow_blank=True)
    optionals = serializers.JSONField(required=False)

    class Meta:
        model = Company
        fields = [
            'id',
            'name',
            'short_name',
            'company_type',
            'country',
            'email',
            'phone',
            'parent_company',
            'is_active',
            'supplyx_code',
            'contact_person',
            'address',
            'custom_fields',
            'optionals'
        ]

    # def validate_phone(self, value):
    #     pattern = re.compile(r'^\+?[1-9]\d{7,14}$')
    #
    #     if not pattern.match(value):
    #         raise serializers.ValidationError(
    #             "Invalid phone number. Use international format (e.g., +14155552671 or +919876543210)."
    #         )
    #     return value

    def validate_name(self, value):
        """Ensure no duplicate company name exists."""
        qs = Company.objects.filter(name__iexact=value)
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError("A company with this name already exists.")
        return value

    # def validate_email(self, value):
    #     """Ensure no duplicate email exists."""
    #     qs = Company.objects.filter(email__iexact=value)
    #     if self.instance:
    #         qs = qs.exclude(pk=self.instance.pk)
    #     if qs.exists():
    #         raise serializers.ValidationError("A company with this email already exists.")
    #     return value

    def create(self, validated_data):
        custom_fields_data = validated_data.pop("custom_fields", [])
        company = Company.objects.create(**validated_data)
        for custom_data in custom_fields_data:
            CustomerField.objects.create(company=company, **custom_data)
        return company

    def update(self, instance, validated_data):
        custom_fields_data = validated_data.pop("custom_fields", None)

        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()

        if custom_fields_data is not None:
            existing_fields = {f.id: f for f in instance.custom_fields.all()}
            incoming_ids = set()

            # Process each custom field
            for field_data in custom_fields_data:
                field_id = field_data.get("id")

                if field_id:
                    # Update existing field
                    if field_id in existing_fields:
                        field_obj = existing_fields[field_id]
                        for attr, val in field_data.items():
                            if attr != 'id':  # Don't update the id itself
                                setattr(field_obj, attr, val)
                        field_obj.save()
                        incoming_ids.add(field_id)
                    else:
                        raise serializers.ValidationError(
                            {"custom_fields": f"Field with id={field_id} does not exist for this company."}
                        )
                else:
                    # Create new field
                    new_field = CustomerField.objects.create(company=instance, **field_data)
                    incoming_ids.add(new_field.id)

            # Delete fields that are not in the incoming data
            for field_id, field_obj in existing_fields.items():
                if field_id not in incoming_ids:
                    field_obj.delete()

        return instance


class CompanyFilterSerializer(serializers.Serializer):
    """
    This Serializer is for filter
    """
    search = serializers.CharField(required=False, allow_blank=True, allow_null=True)

    # Below is for pagination input
    page = serializers.IntegerField(required=False, allow_null=True)
    page_size = serializers.IntegerField(required=False, allow_null=True)

    # Below is for sorting purpose
    order_by = serializers.CharField(max_length=100, required=False, allow_blank=True, allow_null=True, write_only=True)
    order_type = serializers.CharField(max_length=100, required=False, allow_blank=True, allow_null=True,
                                       write_only=True)

    # Filterable fields
    name = serializers.CharField(required=False, max_length=255, allow_blank=True, allow_null=True)
    short_name = serializers.CharField(required=False, max_length=50, allow_null=True, allow_blank=True)
    company_type = serializers.IntegerField(required=False, allow_null=True)
    country = serializers.CharField(required=False, max_length=100, allow_blank=True, allow_null=True)
    email = serializers.CharField(max_length=100, required=False, allow_blank=True, allow_null=True)
    phone = serializers.CharField(required=False, max_length=50, allow_null=True, allow_blank=True)
    parent_company = serializers.IntegerField(required=False, allow_null=True)
    contact_person = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    address = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    optionals = serializers.JSONField(required=False, allow_null=True)
    supplyx_code = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    is_active = serializers.BooleanField(required=False, allow_null=True)

    created_by = serializers.IntegerField(required=False, allow_null=True)
    created_by_name = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    modified_by = serializers.IntegerField(required=False, allow_null=True)
    modified_by_name = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    created_on_start_date = serializers.DateTimeField(required=False, allow_null=True)
    created_on_end_date = serializers.DateTimeField(required=False, allow_null=True)
    modified_on_start_date = serializers.DateTimeField(required=False, allow_null=True)
    modified_on_end_date = serializers.DateTimeField(required=False, allow_null=True)


class CompanyReadSerializer(serializers.ModelSerializer):
    """
    This serializer is used on the time of responding data for company
    """
    company_type = serializers.SerializerMethodField(read_only=True)
    parent_company = serializers.SerializerMethodField()
    custom_fields = CustomerFieldSerializer(many=True, read_only=True)

    class Meta:
        model = Company
        fields = (
            "id", "name", "short_name", "country", "email",
            "phone", "parent_company", "contact_person", "is_active",
            "company_type", "created_by", "modified_by", "created_on",
            "supplyx_code", "optionals", "address", "custom_fields"
        )

    @extend_schema_field(OpenApiTypes.ANY)
    def get_company_type(self, obj):
        return CompanyTypeEnum.get_module_name_by_id(obj.company_type)

    @extend_schema_field(OpenApiTypes.ANY)
    def get_parent_company(self, obj):
        if obj.parent_company:
            parent = Company.objects.filter(id=obj.parent_company).first()
            if parent:
                return {
                    "id": parent.id,
                    "name": parent.name
                }
        return None


class CarrierSerializer(serializers.ModelSerializer):
    name = serializers.CharField(required=True, max_length=100)
    transportation_mode = serializers.IntegerField()
    carrier_code = serializers.CharField(required=True, max_length=50)

    class Meta:
        model = Carrier
        fields = [
            "id",
            "name",
            "transportation_mode",
            "carrier_code",
            "is_active"
        ]

    def validate_carrier_code(self, value):
        """Ensure no duplicate carrier_code exists."""
        queryset = Carrier.objects.filter(carrier_code__iexact=value)
        if self.instance:
            queryset = queryset.exclude(pk=self.instance.pk)
        if queryset.exists():
            raise serializers.ValidationError("A carrier with this code already exists.")
        return value


class CarrierFilterSerializer(serializers.Serializer):
    """
    This serializer is for filter
    """
    search = serializers.CharField(required=False, allow_blank=True, allow_null=True)

    # Below is for pagination input
    page = serializers.IntegerField(required=False, allow_null=True)
    page_size = serializers.IntegerField(required=False, allow_null=True)

    # Below is for sorting purpose
    order_by = serializers.CharField(max_length=100, required=False, allow_blank=True, allow_null=True, write_only=True)
    order_type = serializers.CharField(max_length=100, required=False, allow_blank=True, allow_null=True,
                                       write_only=True)

    # Filterable fields
    name = serializers.CharField(required=False, max_length=100, allow_blank=True, allow_null=True)
    transportation_mode = serializers.IntegerField(required=False, allow_null=True)
    carrier_code = serializers.CharField(required=False, max_length=50, allow_blank=True, allow_null=True)
    is_active = serializers.BooleanField(required=False, allow_null=True)
    supplyx_code = serializers.CharField(required=False, max_length=50, allow_blank=True,allow_null=True)

    created_by = serializers.IntegerField(required=False, allow_null=True)
    created_by_name = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    modified_by = serializers.IntegerField(required=False, allow_null=True)
    modified_by_name = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    created_on_start_date = serializers.DateTimeField(required=False, allow_null=True)
    created_on_end_date = serializers.DateTimeField(required=False, allow_null=True)
    modified_on_start_date = serializers.DateTimeField(required=False, allow_null=True)
    modified_on_end_date = serializers.DateTimeField(required=False, allow_null=True)


class CarrierReadSerializer(serializers.ModelSerializer):
    """
    This serializer is used on the time of responding data for carrier
    """
    transportation_mode = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model = Carrier
        fields = (
            "id", "name", "transportation_mode", "carrier_code", "is_active", 'created_on', 'created_by','supplyx_code'
        )

    @extend_schema_field(OpenApiTypes.ANY)
    def get_transportation_mode(self, obj):
        return TransportModeEnum.get_module_name_by_id(obj.transportation_mode)


class UserCompanyCreateSerializer(serializers.ModelSerializer):
    """
    Serializer for creating a UserCompany record.
    """
    user = serializers.IntegerField(required=True)
    company = serializers.IntegerField(required=True)

    class Meta:
        model = UserCompany
        fields = ['id', 'user', 'company', 'is_active', 'created_on']
        read_only_fields = ['id', 'created_on']


class UserCompanyReadSerializer(serializers.ModelSerializer):
    """
    For response only
    """

    class Meta:
        model = UserCompany
        fields = ['id', 'user', 'company', 'is_active', 'created_on']


class SupplierSerializer(serializers.ModelSerializer):
    """
    This serializer is used to take input and validate.
    """
    company = serializers.PrimaryKeyRelatedField(required=True, queryset=Company.objects.all(), )
    name = serializers.CharField(required=True, max_length=100)
    code = serializers.CharField(required=True, max_length=50)
    country = serializers.CharField(required=True, max_length=50)
    email = serializers.EmailField(required=False, max_length=30, allow_null=True, allow_blank=True)
    phone = serializers.CharField(required=False, max_length=20, allow_blank=True, allow_null=True)
    description = serializers.CharField(required=False, max_length=250, allow_null=True, allow_blank=True)
    is_active = serializers.BooleanField(default=True)

    class Meta:
        model = Supplier
        fields = ['company', 'name', 'code', 'country', 'email', 'phone', 'description', 'is_active']
        read_only_fields = ["company"]

    def validate(self, attrs):
        """
        Custom validation for Supplier fields.
        """
        name = attrs.get("name")
        if name and not re.match(r'^[A-Za-z0-9\s\-_]+$', name):
            raise serializers.ValidationError(
                {"name": "Name must be alphanumeric (letters, numbers, -, _ and spaces only)."})

        code = attrs.get("code")
        if code and not re.match(r'^[A-Za-z0-9]+$', code):
            raise serializers.ValidationError({"code": "Code must be alphanumeric (letters and numbers only)."})

        country = attrs.get("country")
        if country and not re.match(r'^[A-Za-z\s]+$', country):
            raise serializers.ValidationError({"country": "Country must contain only letters and spaces."})

        phone = attrs.get("phone")
        if phone:
            if not re.match(r'^\+[1-9]\d{9,14}$', phone):
                raise serializers.ValidationError({
                    "phone": "Phone number must be in valid E.164 format (e.g. +1234567890)."
                })

        email = attrs.get("email")
        if email:
            try:
                validate_email(email)
            except DjangoValidationError:
                raise serializers.ValidationError({"email": "Enter a valid email address."})
        return attrs


class SupplierReadSerializer(serializers.ModelSerializer):
    """
    Read-only serializer for Supplier.
    """
    company = serializers.SerializerMethodField()

    class Meta:
        model = Supplier
        fields = ['id', 'company', 'name', 'code', 'country', 'email', 'phone', 'description', 'is_active',
                  'created_by', 'modified_by']

    @extend_schema_field({
        'type': 'object',
        'properties': {
            'id': {'type': 'integer'},
            'name': {'type': 'string'},
        },
        'nullable': True,
    })
    def get_company(self, obj):
        """
        Return company name using the utility function.
        """
        company_dict = get_company_info()
        company_name = company_dict.get(obj.company_id)
        if company_name:
            return {
                "id": obj.company_id,
                "name": company_name
            }
        return None


class SupplierFilterSerializer(serializers.Serializer):
    """
    This serializer is for filter
    """
    search = serializers.CharField(required=False, allow_blank=True, allow_null=True)

    # Below is for pagination input
    page = serializers.IntegerField(required=False, allow_null=True)
    page_size = serializers.IntegerField(required=False, allow_null=True)

    # Below is for sorting purpose
    order_by = serializers.CharField(max_length=100, required=False, allow_blank=True, allow_null=True, write_only=True)
    order_type = serializers.CharField(max_length=100, required=False, allow_blank=True, allow_null=True,
                                       write_only=True)

    # filterable fields
    company = serializers.IntegerField(required=False, allow_null=True)
    name = serializers.CharField(required=False, max_length=100, allow_null=True, allow_blank=True)
    code = serializers.CharField(required=False, max_length=50, allow_null=True, allow_blank=True)
    country = serializers.CharField(required=False, max_length=50, allow_null=True, allow_blank=True)
    email = serializers.EmailField(required=False, max_length=30, allow_blank=True, allow_null=True)
    phone = serializers.CharField(required=False, max_length=20, allow_null=True, allow_blank=True)
    description = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    is_active = serializers.BooleanField(required=False, allow_null=True)

    created_by = serializers.IntegerField(required=False, allow_null=True)
    created_by_name = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    modified_by = serializers.IntegerField(required=False, allow_null=True)
    modified_by_name = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    created_on_start_date = serializers.DateTimeField(required=False, allow_null=True)
    created_on_end_date = serializers.DateTimeField(required=False, allow_null=True)
    modified_on_start_date = serializers.DateTimeField(required=False, allow_null=True)
    modified_on_end_date = serializers.DateTimeField(required=False, allow_null=True)


class CompanyCustomerSerializer(serializers.Serializer):
    company_id = serializers.IntegerField()
    customer_names = serializers.ListField(child=serializers.CharField())
    is_active = serializers.BooleanField(required=False, allow_null=True)

    def create(self, validated_data):
        try:
            company_id = validated_data.get("company_id")
            customer_names = validated_data.get("customer_names", [])
            created_by = validated_data.get("created_by")

            company = Company.objects.filter(id=company_id).first()
            if not company:
                raise serializers.ValidationError("Invalid company_id provided.")

            if Company.objects.filter(name__in=customer_names).count() != len(set(customer_names)):
                raise serializers.ValidationError("Please provide valid company names for customer mapping.")

            existing_relations = CompanyCustomer.objects.filter(
                company=company,
                customer_company__name__in=customer_names
            ).values_list("customer_company__name", flat=True)

            if existing_relations:
                raise serializers.ValidationError(
                    {"detail": f"Customer mappings already exist for: {list(existing_relations)}"}
                )

            with transaction.atomic():
                for cust_name in customer_names:
                    customer_company = Company.objects.filter(name=cust_name).first()

                    CompanyCustomer.objects.get_or_create(
                        company=company,
                        customer_company=customer_company,
                        defaults={"created_by": created_by},
                    )

            return company

        except serializers.ValidationError as ve:
            raise serializers.ValidationError(ve.detail)
        except Exception as e:
            logging.error(e)
            raise serializers.ValidationError("Error while creating company-customer mappings.")

    def update(self, instance, validated_data):
        try:
            customer_names = validated_data.get("customer_names", [])
            is_active = validated_data.get("is_active", None)
            modified_by = validated_data.get("modified_by")

            company = instance if isinstance(instance, Company) else None
            if company is None:
                company = Company.objects.filter(id=validated_data.get("company_id")).first()

            if not company:
                raise serializers.ValidationError("Invalid company instance provided.")

            if is_active is not None:
                CompanyCustomer.objects.filter(company=company).update(
                    is_active=is_active,
                    modified_by=modified_by,
                    modified_on=timezone.now()
                )
            if Company.objects.filter(name__in=customer_names).count() != len(set(customer_names)):
                raise serializers.ValidationError("Please provide valid company names.")

            existing_customer_names = list(
                CompanyCustomer.objects.filter(company=company)
                .values_list("customer_company__name", flat=True)
            )

            existing_customer_names.sort()
            new_customer_names = sorted(list(set(customer_names)))

            with transaction.atomic():
                if existing_customer_names != new_customer_names:
                    CompanyCustomer.objects.filter(company=company).delete()

                    for cust_name in new_customer_names:
                        customer_company = Company.objects.filter(name=cust_name).first()

                        CompanyCustomer.objects.create(
                            company=company,
                            customer_company=customer_company,
                            modified_by=modified_by,
                            modified_on=timezone.now()
                        )

            return company

        except serializers.ValidationError as ve:
            raise serializers.ValidationError(ve.detail)
        except Exception as e:
            logging.error(e)
            raise serializers.ValidationError("Please provide valid company and customer data.")

    def to_representation(self, instance):
        """Return API response."""
        return {
            "company_id": instance.id,
            "company_name": instance.name,
            "customer_names": list(
                instance.company_customers.values_list("customer_company__name", flat=True)
            )
        }


class CompanyCustomerFilterSerializer(serializers.Serializer):
    search = serializers.CharField(required=False, allow_blank=True, allow_null=True)

    customer_company = serializers.IntegerField(required=False, allow_null=True)
    company = serializers.IntegerField(required=False, allow_null=True)
    company_name = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    customer_company_name = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    order_by = serializers.CharField(max_length=100, required=False, allow_blank=True, allow_null=True, write_only=True)
    order_type = serializers.CharField(max_length=100, required=False, allow_blank=True, allow_null=True,
                                       write_only=True)
    page = serializers.IntegerField(required=False, allow_null=True)
    page_size = serializers.IntegerField(required=False, allow_null=True)


class CompanyCustomerReadSerializer(serializers.ModelSerializer):
    company_name = serializers.CharField(source="company.name", read_only=True)
    customer_company_name = serializers.CharField(source="customer_company.name", read_only=True)

    class Meta:
        model = CompanyCustomer
        fields = ['id', 'company', 'company_name', 'customer_company', 'customer_company_name', 'is_active',
                  'created_on']


class TransportModeSerializer(serializers.ModelSerializer):
    class Meta:
        model = TransportMode
        fields = ["id", "mode_name", "description", "is_active"]


class ShipmentTypeSerializer(serializers.ModelSerializer):
    mode_name = serializers.CharField(source='mode.mode_name', read_only=True)

    class Meta:
        model = ShipmentType
        fields = ["id", "shipment_type_name", "description", "mode", "mode_name", "is_active"]


class EquipmentTypeSerializer(serializers.ModelSerializer):
    mode_name = serializers.CharField(source='mode.mode_name', read_only=True)

    class Meta:
        model = EquipmentType
        fields = ["id", "equipment_name", "equipment_category", "description", "mode", "mode_name", "is_active"]


class EquipmentFilterSerializer(serializers.Serializer):
    """
    This serializer is for filter
    """
    search = serializers.CharField(required=False, allow_blank=True, allow_null=True)

    # Below is for pagination input
    page = serializers.IntegerField(required=False, allow_null=True)
    page_size = serializers.IntegerField(required=False, allow_null=True)

    # Below is for sorting purpose
    order_by = serializers.CharField(max_length=100, required=False, allow_blank=True, allow_null=True, write_only=True)
    order_type = serializers.CharField(max_length=100, required=False, allow_blank=True, allow_null=True,
                                       write_only=True)

    # Filterable fields
    equipment_name = serializers.CharField(required=False, max_length=50, allow_blank=True, allow_null=True)
    equipment_category = serializers.CharField(required=False, max_length=50, allow_null=True)
    mode = serializers.IntegerField(required=False, allow_null=True)
    mode_name = serializers.CharField(required=False, max_length=50, allow_blank=True, allow_null=True)

    is_active = serializers.BooleanField(required=False, allow_null=True)
    created_by = serializers.IntegerField(required=False, allow_null=True)
    created_by_name = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    modified_by = serializers.IntegerField(required=False, allow_null=True)
    modified_by_name = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    created_on_start_date = serializers.DateTimeField(required=False, allow_null=True)
    created_on_end_date = serializers.DateTimeField(required=False, allow_null=True)
    modified_on_start_date = serializers.DateTimeField(required=False, allow_null=True)
    modified_on_end_date = serializers.DateTimeField(required=False, allow_null=True)


class CompanyTypeSerializer(serializers.ModelSerializer):
    class Meta:
        model = CompanyType
        fields = ["id", "company_type_name", "description", "is_active"]


class IncotermSerializer(serializers.ModelSerializer):
    class Meta:
        model = Incoterm
        fields = ['id', 'incoterm_name', 'description', 'is_active', 'created_on', 'modified_on']
