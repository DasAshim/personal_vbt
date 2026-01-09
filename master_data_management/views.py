import logging

from rest_framework.response import Response
from rest_framework import status, serializers
from rest_framework.generics import CreateAPIView, RetrieveUpdateDestroyAPIView, GenericAPIView, ListAPIView

from vendor_booking_tool.utility import apply_date_time_range_filters
from user_management.utility import return_user_id_by_name
from user_management.models import User
from user_management.serializers import UserReadSerializer
from .models import PortOfLoading, PortOfDestination, Company, Carrier, UserCompany, Supplier, CompanyCustomer, \
    TransportMode, ShipmentType, EquipmentType, CompanyType, Incoterm
from shipment_management.models import ShipmentOrder
from .serializers import PortOfLoadingSerializer, PortOfLoadingFilterSerializer, PortOfDestinationSerializer, \
    PortOfDestinationFilterSerializer, CompanySerializer, \
    CompanyReadSerializer, CompanyFilterSerializer, CarrierSerializer, CarrierFilterSerializer, CarrierReadSerializer, \
    UserCompanyCreateSerializer, UserCompanyReadSerializer, SupplierSerializer, SupplierReadSerializer, \
    SupplierFilterSerializer, CompanyCustomerSerializer, CompanyCustomerFilterSerializer, \
    CompanyCustomerReadSerializer, TransportModeSerializer, ShipmentTypeSerializer, EquipmentTypeSerializer, \
    CompanyTypeSerializer, IncotermSerializer, EquipmentFilterSerializer

from django.core.paginator import Paginator
from drf_spectacular.utils import extend_schema
from acl.privilege import CozentusPermission
from django.utils import timezone
from datetime import datetime, timezone

from django.db import transaction
from django.db.models import Count, Q
from collections import defaultdict
from .utility import apply_port_of_loading_search, apply_port_of_destination_search,apply_supplier_search,apply_company_customer_search,apply_company_search



# Create your views here.


class PortOfLoadingCreateView(CreateAPIView):
    """
    This view class is used to create a new Port of Loading entry.
    """
    permission_classes = (CozentusPermission,)

    serializer_class = PortOfLoadingSerializer
    queryset = PortOfLoading.objects.all()

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user.id)


class PortOfLoadingFilterApi(GenericAPIView):
    """
    This view class is used to return Port of Loading entries with filtering and pagination using POST request.
    """
    serializer_class = PortOfLoadingFilterSerializer
    # vendor_booking_tool_object_permissions = {
    #     'POST': (permission_pol_list,)
    # }
    permission_classes = (CozentusPermission,)

    # @extend_schema(request=PortOfLoadingFilterSerializer)
    # def post(self, request):
    #     serializer = PortOfLoadingFilterSerializer(data=request.data)
    #     serializer.is_valid(raise_exception=True)
    #     data = serializer.validated_data
    #
    #     try:
    #         page_size = data.get("page_size", 50) if data.get("page_size") is not None else 50
    #         page = data.get("page", 1) if data.get("page") is not None else 1
    #         if page < 1 or page_size < 1:
    #             return Response({"message": "page and page_size should be positive integer"},
    #                             status=status.HTTP_400_BAD_REQUEST)
    #         order_by = request.data.get('order_by', None)
    #         order_type = request.data.get('order_type')
    #
    #         # Filter mapping
    #         filter_dict = {
    #             "name": "name__icontains",
    #             "code": "code__icontains",
    #             "country": "country__icontains",
    #             "created_by": "created_by",
    #             "modified_by": "modified_by",
    #             "timezone": "timezone__icontains",
    #             "latitude": "latitude",
    #             "longitude": "longitude",
    #             "unlocode": "unlocode",
    #             "address": "address",
    #             "description": "description",
    #             "is_active": "is_active"
    #         }
    #
    #         query_dict = {filter_dict.get(key, None): value for key, value in data.items() if
    #                       value or isinstance(value, (int, float))}
    #         query_dict = {key: value for key, value in query_dict.items() if key}
    #
    #         queryset = PortOfLoading.objects.filter(**query_dict).order_by("name")
    #         queryset = apply_date_time_range_filters(queryset, data)
    #
    #         queryset = PortOfLoading.objects.filter(**query_dict).order_by("name")
    #         queryset = apply_date_time_range_filters(queryset, data)
    #
    #
    #         search = request.data.get("search")
    #         queryset = apply_port_of_loading_search(queryset, search)
    #
    #         created_by_name = data.get("created_by_name")
    #         modified_by_name = data.get("modified_by_name")
    #
    #         if created_by_name:
    #             user_ids = return_user_id_by_name(created_by_name)
    #             queryset = queryset.filter(created_by__in=user_ids)
    #         if modified_by_name:
    #             user_ids = return_user_id_by_name(modified_by_name)
    #             queryset = queryset.filter(modified_by__in=user_ids)
    #
    #         total_count = PortOfLoading.objects.aggregate(
    #             total_active=Count('id', filter=Q(is_active=True)),
    #             total_inactive=Count('id', filter=Q(is_active=False))
    #         )
    #         total_is_active = total_count['total_active'] or 0
    #         total_inactive = total_count['total_inactive'] or 0
    #
    #         # Order mapping
    #         order_by_dict = {
    #             "name": "name",
    #             "code": "code",
    #             "country": "country",
    #             "created_on": "created_on",
    #             "modified_on": "modified_on",
    #             "created_by": "created_by",
    #             "modified_by": "modified_by",
    #             "is_active": "is_active",
    #             "latitude": "latitude",
    #             "longitude": "longitude",
    #             "unlocode": "unlocode",
    #             "address": "address",
    #             "description": "description"
    #         }
    #
    #         query_filter = order_by_dict.get(order_by, None)
    #         if order_type == "desc" and query_filter:
    #             query_filter = f"-{query_filter}"
    #         if query_filter:
    #             queryset = queryset.order_by(query_filter)
    #
    #         # Create Paginator object with page_size objects per page
    #         paginator = Paginator(queryset, page_size)
    #         number_pages = paginator.num_pages
    #         if page > number_pages and page > 1:
    #             return Response({"message": "Page not found"}, status=status.HTTP_400_BAD_REQUEST)
    #         # Get the page object for the requested page number
    #         page_obj = paginator.get_page(page)
    #         serializer = PortOfLoadingSerializer(page_obj, many=True, context=self.request)
    #         data = serializer.data
    #         return Response(
    #             {"count": queryset.count(), "total_is_active": total_is_active, "total_inactive": total_inactive,
    #              "results": data}, status=status.HTTP_200_OK)
    #     except Exception as e:
    #         return Response({"detail": str(e)}, status=status.HTTP_400_BAD_REQUEST)
    @extend_schema(request=PortOfLoadingFilterSerializer)
    def post(self, request):
        serializer = PortOfLoadingFilterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        try:
            page_size = data.get("page_size", 50) if data.get("page_size") is not None else 50
            page = data.get("page", 1) if data.get("page") is not None else 1
            if page < 1 or page_size < 1:
                return Response(
                    {"message": "page and page_size should be positive integer"},
                    status=status.HTTP_400_BAD_REQUEST
                )

            order_by = request.data.get("order_by", None)
            order_type = request.data.get("order_type")

            # Filter mapping
            filter_dict = {
                "name": "name__icontains",
                "code": "code__icontains",
                "country": "country__icontains",
                "created_by": "created_by",
                "modified_by": "modified_by",
                "timezone": "timezone__icontains",
                "latitude": "latitude",
                "longitude": "longitude",
                "unlocode": "unlocode",
                "address": "address",
                "description": "description",
                "is_active": "is_active"
            }

            query_dict = {
                filter_dict.get(key, None): value
                for key, value in data.items()
                if value or isinstance(value, (int, float))
            }
            query_dict = {key: value for key, value in query_dict.items() if key}

            # Base queryset (FIXED: defined only once)
            queryset = PortOfLoading.objects.filter(**query_dict).order_by("name")
            queryset = apply_date_time_range_filters(queryset, data)

            # Dynamic search
            search = data.get("search")
            queryset = apply_port_of_loading_search(queryset, search)

            created_by_name = data.get("created_by_name")
            modified_by_name = data.get("modified_by_name")

            if created_by_name:
                user_ids = return_user_id_by_name(created_by_name)
                queryset = queryset.filter(created_by__in=user_ids)

            if modified_by_name:
                user_ids = return_user_id_by_name(modified_by_name)
                queryset = queryset.filter(modified_by__in=user_ids)

            total_count = PortOfLoading.objects.aggregate(
                total_active=Count("id", filter=Q(is_active=True)),
                total_inactive=Count("id", filter=Q(is_active=False))
            )
            total_is_active = total_count["total_active"] or 0
            total_inactive = total_count["total_inactive"] or 0

            # Order mapping
            order_by_dict = {
                "name": "name",
                "code": "code",
                "country": "country",
                "created_on": "created_on",
                "modified_on": "modified_on",
                "created_by": "created_by",
                "modified_by": "modified_by",
                "is_active": "is_active",
                "latitude": "latitude",
                "longitude": "longitude",
                "unlocode": "unlocode",
                "address": "address",
                "description": "description"
            }

            query_filter = order_by_dict.get(order_by, None)
            if order_type == "desc" and query_filter:
                query_filter = f"-{query_filter}"
            if query_filter:
                queryset = queryset.order_by(query_filter)

            # Pagination
            paginator = Paginator(queryset, page_size)
            number_pages = paginator.num_pages
            if page > number_pages and page > 1:
                return Response(
                    {"message": "Page not found"},
                    status=status.HTTP_400_BAD_REQUEST
                )

            page_obj = paginator.get_page(page)
            serializer = PortOfLoadingSerializer(
                page_obj, many=True, context=self.request
            )

            return Response(
                {
                    "count": queryset.count(),
                    "total_is_active": total_is_active,
                    "total_inactive": total_inactive,
                    "results": serializer.data
                },
                status=status.HTTP_200_OK
            )

        except Exception as e:
            return Response({"detail": str(e)}, status=status.HTTP_400_BAD_REQUEST)


class PortOfLoadingUpdateView(RetrieveUpdateDestroyAPIView):
    """
    This view class is used to update an existing Port of Loading entry.
    The ID should be passed in the URL path.
    """
    permission_classes = (CozentusPermission,)
    serializer_class = PortOfLoadingSerializer
    queryset = PortOfLoading.objects.all()

    def perform_update(self, serializer):
        serializer.save(
            modified_by=self.request.user.id,
            modified_on=datetime.now(timezone.utc)
        )

    def perform_destroy(self, instance):
        if ShipmentOrder.objects.filter(pol_id=instance.id, is_active=True).exists():
            raise serializers.ValidationError({"detail": "Cannot delete. This record is referenced by ShipmentOrder."})
        instance.is_active = False
        instance.save()


class PortOfDestinationCreateView(CreateAPIView):
    """
    This view class is used to create a new port of Destination entry.
    """
    permission_classes = (CozentusPermission,)
    serializer_class = PortOfDestinationSerializer
    queryset = PortOfDestination.objects.all()

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user.id)


class PortOfDestinationFilterApi(GenericAPIView):
    """
    This view class is used to return Port of Destination entries with filtering and pagination using POST request.
    """
    serializer_class = PortOfDestinationFilterSerializer
    # vendor_booking_tool_object_permissions = {
    #     'POST': (permission_pol_list,)
    # }
    permission_classes = (CozentusPermission,)

    @extend_schema(request=PortOfDestinationFilterSerializer)
    def post(self, request):
        serializer = PortOfDestinationFilterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        try:
            page_size = data.get("page_size", 50) if data.get("page_size") is not None else 50
            page = data.get("page", 1) if data.get("page") is not None else 1
            if page < 1 or page_size < 1:
                return Response({"message": "page and page_size should be positive integer"},
                                status=status.HTTP_400_BAD_REQUEST)
            order_by = request.data.get('order_by', None)
            order_type = request.data.get('order_type')

            # Filter mapping
            filter_dict = {
                "name": "name__icontains",
                "code": "code__icontains",
                "country": "country__icontains",
                "timezone": "timezone__icontains",
                "latitude": "latitude",
                "longitude": "longitude",
                "created_by": "created_by",
                "modified_by": "modified_by",
                "unlocode": "unlocode",
                "address": "address",
                "description": "description",
                "is_active": "is_active"
            }
            query_dict = {filter_dict.get(key, None): value for key, value in data.items() if
                          value or isinstance(value, (int, float))}
            query_dict = {key: value for key, value in query_dict.items() if key}
            # query_dict["is_active"] = True

            queryset = PortOfDestination.objects.filter(**query_dict).order_by("name")
            queryset = apply_date_time_range_filters(queryset, data)

            # Dynamic search
            search = data.get("search")
            queryset = apply_port_of_destination_search(queryset, search)

            created_by_name = data.get("created_by_name")
            modified_by_name = data.get("modified_by_name")

            if created_by_name:
                user_ids = return_user_id_by_name(created_by_name)
                queryset = queryset.filter(created_by__in=user_ids)
            if modified_by_name:
                user_ids = return_user_id_by_name(modified_by_name)
                queryset = queryset.filter(modified_by__in=user_ids)

            total_count = PortOfDestination.objects.aggregate(
                total_active=Count('id', filter=Q(is_active=True)),
                total_inactive=Count('id', filter=Q(is_active=False))
            )
            total_is_active = total_count['total_active'] or 0
            total_inactive = total_count['total_inactive'] or 0

            # Order mapping
            order_by_dict = {
                "name": "name",
                "code": "code",
                "country": "country",
                "created_on": "created_on",
                "modified_on": "modified_on",
                "created_by": "created_by",
                "modified_by": "modified_by",
                "is_active": "is_active",
                "latitude": "latitude",
                "longitude": "longitude",
                "unlocode": "unlocode",
                "address": "address",
                "description": "description"
            }
            query_filter = order_by_dict.get(order_by, None)
            if order_type == "desc" and query_filter:
                query_filter = f"-{query_filter}"
            if query_filter:
                queryset = queryset.order_by(query_filter)

            # Create Paginator object with page_size objects per page
            paginator = Paginator(queryset, page_size)
            number_pages = paginator.num_pages
            if page > number_pages and page > 1:
                return Response({"message": "Page not found"}, status=status.HTTP_400_BAD_REQUEST)
            # Get the page object for the requested page number
            page_obj = paginator.get_page(page)
            serializer = PortOfDestinationSerializer(page_obj, many=True, context=self.request)
            data = serializer.data
            return Response(
                {"count": queryset.count(), "total_is_active": total_is_active, "total_inactive": total_inactive,
                 "results": data}, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({"detail": str(e)}, status=status.HTTP_400_BAD_REQUEST)


class PortOfDestinationUpdateView(RetrieveUpdateDestroyAPIView):
    """
    This view class is used to update an existing Port of Loading entry.
    The ID should be passed in the URL path.
    """
    permission_classes = (CozentusPermission,)
    serializer_class = PortOfDestinationSerializer
    queryset = PortOfDestination.objects.all()

    def perform_update(self, serializer):
        serializer.save(
            modified_by=self.request.user.id,
            modified_on=datetime.now(timezone.utc)
        )

    def perform_destroy(self, instance):
        if ShipmentOrder.objects.filter(pod_id=instance.id, is_active=True).exists():
            raise serializers.ValidationError({"detail": "Cannot delete. This record is referenced by ShipmentOrder."})
        instance.is_active = False
        instance.save()


class CompanyCreateView(CreateAPIView):
    """
    This view class is used to create a new Company.
    """
    permission_classes = (CozentusPermission,)

    serializer_class = CompanySerializer
    queryset = Company.objects.all()

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user.id)


class CompanyUpdateView(RetrieveUpdateDestroyAPIView):
    """
    This view class is used to get, update and destroy company.
    """
    permission_classes = (CozentusPermission,)

    serializer_class = CompanySerializer
    queryset = Company.objects.all()

    def perform_update(self, serializer):
        serializer.save(modified_by=self.request.user.id,
                        modified_on=datetime.now(timezone.utc))

    def perform_destroy(self, instance):
        if ShipmentOrder.objects.filter(
                Q(origin_agent_id=instance.id) |
                Q(destination_agent_id=instance.id) |
                Q(vendor_id=instance.id) |
                Q(customer_id=instance.id), is_active=True
        ).exists():
            raise serializers.ValidationError({"detail": "Cannot delete. This record is referenced by ShipmentOrder."})
        instance.is_active = False
        instance.save()


class CompanyFilterApi(GenericAPIView):
    """
    This view class is used to return company details with filter and pagination
    """
    serializer_class = CompanyReadSerializer
    # vendor_booking_tool_object_permissions = {
    #     'POST': (permission_company_list_view, )
    # }

    permission_classes = (CozentusPermission,)

    @extend_schema(request=CompanyFilterSerializer)
    def post(self, request):
        """
        This method takes body input and filter the data and return the data with pagination.
        """
        serializer = CompanyFilterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.data

        try:
            page_size = data.get("page_size", 50) if data.get("page_size") is not None else 50
            page = data.get("page", 1) if data.get("page") is not None else 1
            if page < 1 or page_size < 1:
                return Response({"message": "page and page_size should be positive integer"},
                                status=status.HTTP_400_BAD_REQUEST)
            order_by = request.data.get('order_by', None)
            order_type = request.data.get('order_type')

            filter_dict = {
                "name": "name__icontains",
                "short_name": "short_name__icontains",
                "country": "country__icontains",
                "email": "email__icontains",
                "phone": "phone__icontains",
                "parent_company": "parent_company__icontains",
                "contact_person": "contact_person__icontains",
                "company_type": "company_type",
                "address": "address__icontains",
                "optionals": "optionals",
                "supplyx_code": "supplyx_code",
                "is_active": "is_active"
            }
            query_dict = {filter_dict.get(key, None): value for key, value in data.items() if
                          value or isinstance(value, (int, float))}
            query_dict = {key: value for key, value in query_dict.items() if key}
            # query_dict["is_active"] = True

            queryset = Company.objects.filter(**query_dict).order_by("name")
            queryset = apply_date_time_range_filters(queryset, data)

            # Dynamic search
            search = data.get("search")
            queryset = apply_company_search(queryset, search)

            created_by_name = data.get("created_by_name")
            modified_by_name = data.get("modified_by_name")

            if created_by_name:
                user_ids = return_user_id_by_name(created_by_name)
                queryset = queryset.filter(created_by__in=user_ids)
            if modified_by_name:
                user_ids = return_user_id_by_name(modified_by_name)
                queryset = queryset.filter(modified_by__in=user_ids)

            total_count = Company.objects.aggregate(
                total_active=Count('id', filter=Q(is_active=True)),
                total_inactive=Count('id', filter=Q(is_active=False))
            )
            total_is_active = total_count['total_active'] or 0
            total_inactive = total_count['total_inactive'] or 0

            order_by_dict = {
                "name": "name", "short_name": "short_name", "country": "country",
                "email": "email", "phone": "phone", "parent_company": "parent_company",
                "contact_person": "contact_person", "company_type": "company_type", "is_active": "is_active",
                "created_on": "created_on", "supplyx_code": "supplyx_code"
            }

            query_filter = order_by_dict.get(order_by, None)
            if order_type == "desc" and query_filter:
                query_filter = f"-{query_filter}"
            if query_filter:
                queryset = queryset.order_by(query_filter)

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


class CarrierCreateView(CreateAPIView):
    """
    This view class is used to create a new carrier.
    """
    permission_classes = (CozentusPermission,)
    # vendor_booking_tool_object_permissions = {
    #     'POST': (permission_carrier_create_view, )
    # }

    serializer_class = CarrierSerializer
    queryset = Carrier.objects.all()

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user.id)


class CarrierUpdateView(RetrieveUpdateDestroyAPIView):
    """
    This view class is used to get, update and destroy carrier.
    """
    permission_classes = (CozentusPermission,)

    serializer_class = CarrierSerializer
    queryset = Carrier.objects.all()

    def perform_update(self, serializer):
        serializer.save(modified_by=self.request.user.id,
                        modified_on=datetime.now(timezone.utc))

    def perform_destroy(self, instance):
        # Check if this Port ID is used anywhere
        if ShipmentOrder.objects.filter(carrier_id=instance.id, is_active=True).exists():
            raise serializers.ValidationError({"detail": "Cannot delete. This record is referenced by ShipmentOrder."})
        instance.is_active = False
        instance.save()


class CarrierFilterApi(GenericAPIView):
    """
    This view class is used to return carrier details with filter and pagination
    """
    serializer_class = CarrierFilterSerializer
    # vendor_booking_tool_object_permissions = {
    #     'POST': (permission_carrier_list_view, )
    # }

    permission_classes = (CozentusPermission,)

    @extend_schema(request=CarrierFilterSerializer)
    def post(self, request):
        """
        This method takes body input and filter the data and return the data with pagination.
        """
        serializer = CarrierFilterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.data

        try:
            page_size = data.get("page_size", 50) if data.get("page_size") is not None else 50
            page = data.get("page", 1) if data.get("page") is not None else 1
            if page < 1 or page_size < 1:
                return Response({"message": "page and page_size should be positive integer"},
                                status=status.HTTP_400_BAD_REQUEST)
            order_by = request.data.get('order_by', None)
            order_type = request.data.get('order_type', None)

            filter_dict = {
                "name": "name__icontains",
                "carrier_code": "carrier_code__icontains",
                "transportation_mode": "transportation_mode",
                "is_active": "is_active"
            }
            query_dict = {filter_dict.get(key, None): value for key, value in data.items() if
                          value or isinstance(value, (int, float))}
            query_dict = {key: value for key, value in query_dict.items() if key}
            # query_dict["is_active"] = True

            queryset = Carrier.objects.filter(**query_dict).order_by("name")
            queryset = apply_date_time_range_filters(queryset, data)

            # Dynamic search
            search = data.get("search")
            queryset = apply_carrer_search(queryset, search)

            created_by_name = data.get("created_by_name")
            modified_by_name = data.get("modified_by_name")

            if created_by_name:
                user_ids = return_user_id_by_name(created_by_name)
                queryset = queryset.filter(created_by__in=user_ids)
            if modified_by_name:
                user_ids = return_user_id_by_name(modified_by_name)
                queryset = queryset.filter(modified_by__in=user_ids)

            total_count = Carrier.objects.aggregate(
                total_active=Count('id', filter=Q(is_active=True)),
                total_inactive=Count('id', filter=Q(is_active=False))
            )
            total_is_active = total_count['total_active'] or 0
            total_inactive = total_count['total_inactive'] or 0

            order_by_dict = {
                "name": "name", "transportation_mode": "transportation_mode", "carrier_code": "carrier_code",
                "is_active": "is_active", "created_on": "created_on"
            }

            query_filter = order_by_dict.get(order_by, None)
            if order_type == "desc" and query_filter:
                query_filter = f"-{query_filter}"
            if query_filter:
                queryset = queryset.order_by(query_filter)

            # Create Paginator object with page_size objects per page
            paginator = Paginator(queryset, page_size)
            number_pages = paginator.num_pages
            if page > number_pages and page > 1:
                return Response({"message": "Page not found"}, status=status.HTTP_400_BAD_REQUEST)
            # Get the page object for the requested page number
            page_obj = paginator.get_page(page)
            serializer = CarrierReadSerializer(page_obj, many=True, context=self.request)
            data = serializer.data
            return Response(
                {"count": queryset.count(), "total_is_active": total_is_active, "total_inactive": total_inactive,
                 "results": data}, status=status.HTTP_200_OK)
        except Exception as ee:
            return Response(str(ee), status=status.HTTP_400_BAD_REQUEST)


class UserCompanyCreateAPI(CreateAPIView):
    """
    This view class is used to assign user a company.
    """
    # vendor_booking_tool_object_permissions = {
    #     'POST': (permission_company_user_create)
    # }

    permission_classes = (CozentusPermission,)
    serializer_class = UserCompanyReadSerializer

    @extend_schema(request=UserCompanyCreateSerializer)
    def post(self, request):
        """
        This method is used for creating user and company mapping
        """
        serializer = UserCompanyCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user_id = serializer.validated_data.get("user")
        company_id = serializer.validated_data.get("company")
        is_active = serializer.validated_data.get("is_active", True)

        try:
            with transaction.atomic():
                user = User.objects.filter(id=user_id).first()
                company = Company.objects.filter(id=company_id).first()

                if not user or not company:
                    raise serializers.ValidationError(
                        {"message": f"Invalid user ({user_id}) or company ({company_id})"}
                    )

                if UserCompany.objects.filter(user=user, company=company).exists():
                    raise serializers.ValidationError(
                        {"message": "This user is already linked to the selected company."}
                    )

                if not user or not company:
                    raise serializers.ValidationError(
                        {"message": f"Invalid user ({user_id}) or company ({company_id})"}
                    )

                if UserCompany.objects.filter(user=user, company=company).exists():
                    raise serializers.ValidationError(
                        {"message": "This user is already linked to the selected company."}
                    )

                if UserCompany.objects.filter(user=user).exclude(company=company).exists():
                    raise serializers.ValidationError(
                        {"message": "This user is already linked to another company."}
                    )
                user_company = UserCompany.objects.create(
                    user=user, company=company, is_active=is_active
                )

                response_data = UserCompanyReadSerializer(user_company).data
            return Response(
                {
                    "message": "User–Company mapping created successfully.",
                    "data": response_data,
                },
                status=status.HTTP_201_CREATED,
            )
        except serializers.ValidationError as ve:
            return Response({"message": ve.detail}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            return Response({"message": "Please Provide valid user data or company data", "error": str(e)},
                            status=status.HTTP_400_BAD_REQUEST)


class SupplierCreateView(CreateAPIView):
    """
    This view is used to create a new Supplier.
    """
    permission_classes = (CozentusPermission,)

    serializer_class = SupplierSerializer
    queryset = Supplier.objects.all()

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user.id)


class SupplierUpdateView(RetrieveUpdateDestroyAPIView):
    """
    This view class is used to get, update and destroy supplier.
    """
    permission_classes = (CozentusPermission,)

    serializer_class = SupplierSerializer
    queryset = Supplier.objects.all()

    def perform_update(self, serializer):
        serializer.save(modified_by=self.request.user.id,
                        modified_on=datetime.now(timezone.utc))

    def perform_destroy(self, instance):
        instance.is_active = False
        instance.save()


class SupplierFilterApi(GenericAPIView):
    """
    This view class is used to return carrier details with filter and pagination
    """
    serializer_class = SupplierReadSerializer
    # vendor_booking_tool_object_permissions = {
    #     'POST': (permission_supplier_list_view, )
    # }

    permission_classes = (CozentusPermission,)

    @extend_schema(request=SupplierFilterSerializer)
    def post(self, request):
        """
        This method takes body input and filter the data and return the data with pagination.
        """
        serializer = CarrierFilterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.data

        try:
            page_size = data.get("page_size", 50) if data.get("page_size") is not None else 50
            page = data.get("page", 1) if data.get("page") is not None else 1
            if page < 1 or page_size < 1:
                return Response({"message": "page and page_size should be positive integer"},
                                status=status.HTTP_400_BAD_REQUEST)
            order_by = request.data.get('order_by', None)
            order_type = request.data.get('order_type')

            filter_dict = {
                "company": "company",
                "name": "name__icontains",
                "code": "code__icontains",
                "country": "country__icontains",
                "email": "email",
                "phone": "phone__icontains",
                "description": "description__icontains",
                "is_active": "is_active"
            }
            query_dict = {filter_dict.get(key, None): value for key, value in data.items() if
                          value or isinstance(value, (int, float))}
            query_dict = {key: value for key, value in query_dict.items() if key}
            # query_dict["is_active"] = True

            queryset = Supplier.objects.filter(**query_dict).order_by("name")
            queryset = apply_date_time_range_filters(queryset, data)

            # Dynamic search
            search = data.get("search")
            queryset = apply_supplier_search(queryset, search)

            created_by_name = data.get("created_by_name")
            modified_by_name = data.get("modified_by_name")

            if created_by_name:
                user_ids = return_user_id_by_name(created_by_name)
                queryset = queryset.filter(created_by__in=user_ids)
            if modified_by_name:
                user_ids = return_user_id_by_name(modified_by_name)
                queryset = queryset.filter(modified_by__in=user_ids)

            order_by_dict = {
                "company": "company", "name": "name", "code": "code",
                "country": "country", "email": "email", "phone": "phone",
                "description": "description", "is_active": "is_Active"
            }

            query_filter = order_by_dict.get(order_by, None)
            if order_type == "desc" and query_filter:
                query_filter = f"-{query_filter}"
            if query_filter:
                queryset = queryset.order_by(query_filter)

            # Create Paginator object with page_size objects per page
            paginator = Paginator(queryset, page_size)
            number_pages = paginator.num_pages
            if page > number_pages and page > 1:
                return Response({"message": "Page not found"}, status=status.HTTP_400_BAD_REQUEST)
            # Get the page object for the requested page number
            page_obj = paginator.get_page(page)
            serializer = self.serializer_class(page_obj, many=True, context=self.request)
            data = serializer.data
            return Response({"count": queryset.count(), "results": data}, status=status.HTTP_200_OK)
        except Exception as e:
            return Response(str(e), status=status.HTTP_400_BAD_REQUEST)


class CustomerMappingCreateView(CreateAPIView):
    """
    This view is used to create a new customer mapping.
    """
    permission_classes = (CozentusPermission,)

    serializer_class = CompanyCustomerSerializer
    queryset = CompanyCustomer.objects.all()

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user.id)


class CustomerMappingUpdateView(RetrieveUpdateDestroyAPIView):
    """
    This view class is used to get, update and destroy customer mapping.
    """
    permission_classes = (CozentusPermission,)

    serializer_class = CompanyCustomerSerializer
    queryset = CompanyCustomer.objects.all()

    def get_object(self):
        company_id = self.kwargs.get("company_id")
        company = Company.objects.filter(id=company_id).first()
        if not company:
            raise serializers.ValidationError("Invalid company_id provided.")
        return company

    def perform_update(self, serializer):
        serializer.save(modified_by=self.request.user.id,
                        modified_on=datetime.now(timezone.utc))

    def perform_destroy(self, instance):
        CompanyCustomer.objects.filter(company=instance).update(
            is_active=False,
            modified_by=self.request.user.id,
        )


class CompanyCustomerFilterApi(GenericAPIView):
    serializer_class = CompanyCustomerFilterSerializer
    # vendor_booking_tool_object_permissions = {
    #     'POST': (permission_customer_mapping_list_view,)
    # }
    permission_classes = (CozentusPermission,)

    @extend_schema(request=CompanyCustomerFilterSerializer)
    def post(self, request):
        serializer = CompanyCustomerFilterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        try:
            page_size = data.get("page_size", 50) if data.get("page_size") is not None else 50
            page = data.get("page", 1) if data.get("page") is not None else 1
            if page < 1 or page_size < 1:
                return Response({"message": "page and page_size should be positive integer"},
                                status=status.HTTP_400_BAD_REQUEST)
            order_by = data.get('order_by', None)
            order_type = data.get('order_type')

            filter_dict = {
                "company": "company__id",
                "customer_company": "customer_company__id",
                "company_name": "company__name__icontains",
                "customer_company_name": "customer_company__name__icontains",
            }
            query_dict = {filter_dict.get(key, None): value for key, value in data.items() if
                          value or isinstance(value, (int, float))}
            query_dict = {key: value for key, value in query_dict.items() if key}

            queryset = CompanyCustomer.objects.filter(**query_dict).order_by("company")
            queryset = apply_date_time_range_filters(queryset, data)

            # Dynamic search
            search = data.get("search")
            queryset = apply_company_customer_search(queryset, search)
            # total_count = CompanyCustomer.objects.aggregate(
            #     total_active=Count('id', filter=Q(is_active=True)),
            #     total_inactive=Count('id', filter=Q(is_active=False))
            # )
            # total_is_active = total_count['total_active'] or 0
            # total_inactive = total_count['total_inactive'] or 0

            order_by_dict = {
                "company": "company",
                "customer_company": "customer_company",
                "created_on": "created_on"
            }
            query_filter = order_by_dict.get(order_by, None)
            if order_type == "desc" and query_filter:
                query_filter = f"-{query_filter}"
            if query_filter:
                queryset = queryset.order_by(query_filter)

            # # paginator = Paginator(queryset, page_size)
            # # number_pages = paginator.num_pages
            # # if page > number_pages and page > 1:
            # #     return Response({"message": "Page not found"}, status=status.HTTP_400_BAD_REQUEST)
            # # Get the page object for the requested page number
            # page_obj = paginator.get_page(page)
            serializer = CompanyCustomerReadSerializer(queryset, many=True, context=self.request)
            list_data = serializer.data

            grouped_data = defaultdict(
                lambda: {"company_id": None, "company_name": None, "customers": []}
            )
            for item in list_data:
                company_id = item.get("company")
                company_name = item.get("company_name")

                grouped_data[company_id]["company_id"] = company_id
                grouped_data[company_id]["company_name"] = company_name

                grouped_data[company_id]["customers"].append({
                    "customer_company_id": item.get("customer_company"),
                    "customer_company_name": item.get("customer_company_name"),
                    "is_active": item.get("is_active"),
                    "created_on": item.get("created_on")
                })

            company_ids = list(grouped_data.keys())  # Extract all company IDs
            company_customer_counts = CompanyCustomer.objects.filter(company__in=company_ids).values(
                'company').annotate(
                total_active=Count('id', filter=Q(is_active=True)),
                total_inactive=Count('id', filter=Q(is_active=False))
            )

            total_is_active = 0
            total_inactive = 0

            for company_count in company_customer_counts:
                company_id = company_count['company']
                db_total_active = company_count['total_active'] or 0
                db_total_inactive = company_count['total_inactive'] or 0

                if db_total_active > 0:
                    grouped_data[company_id]["total_is_active"] = db_total_active
                    grouped_data[company_id]["total_inactive"] = db_total_inactive
                    grouped_data[company_id]["is_active"] = True
                    total_is_active += 1
                else:
                    grouped_data[company_id]["total_is_active"] = db_total_active
                    grouped_data[company_id]["total_inactive"] = db_total_inactive
                    grouped_data[company_id]["is_active"] = False
                    total_inactive += 1

            grouped_list = list(grouped_data.values())

            paginator = Paginator(grouped_list, page_size)
            number_pages = paginator.num_pages
            if page > number_pages and page > 1:
                return Response({"message": "Page not found"}, status=status.HTTP_400_BAD_REQUEST)

            page_obj = paginator.get_page(page)

            return Response(
                {
                    "count": len(grouped_list),
                    "total_is_active": total_is_active,
                    "total_inactive": total_inactive,
                    "page": page,
                    "num_pages": number_pages,
                    "results": list(page_obj)
                },
                status=status.HTTP_200_OK
            )

        except Exception as e:
            return Response({"detail": str(e)}, status=status.HTTP_400_BAD_REQUEST)


class TransportModeListApi(ListAPIView):
    # vendor_booking_tool_object_permissions = {
    #     'POST': (permission_transport_mode_list_view,)
    # }
    permission_classes = (CozentusPermission,)

    serializer_class = TransportModeSerializer
    queryset = TransportMode.objects.filter(is_active=True).order_by('mode_name')


class ShipmentTypeListApi(ListAPIView):
    # vendor_booking_tool_object_permissions = {
    #     'POST': (permission_shipment_type_list_view,)
    # }
    permission_classes = (CozentusPermission,)
    serializer_class = ShipmentTypeSerializer
    queryset = ShipmentType.objects.filter(is_active=True).order_by('shipment_type_name')


class EquipmentTypeListApi(GenericAPIView):
    """
    This view class is used to return Equipment details with filter and pagination
    """
    # vendor_booking_tool_object_permissions = {
    #     'POST': (permission_equipment_type_list_view,)
    # }
    serializer_class = EquipmentFilterSerializer

    # permission_classes = (CozentusPermission,)

    @extend_schema(request=EquipmentFilterSerializer)
    def post(self, request):
        serializer = EquipmentFilterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.data

        try:
            page_size = data.get("page_size", 50) if data.get("page_size") is not None else 50
            page = data.get("page", 1) if data.get("page") is not None else 1

            if page < 1 or page_size < 1:
                return Response(
                    {"message": "page and page_size should be positive integer"},
                    status=status.HTTP_400_BAD_REQUEST
                )

            order_by = request.data.get("order_by", None)
            order_type = request.data.get("order_type", None)

            filter_dict = {
                "is_active": "is_active",
                "equipment_name": "equipment_name__icontains",
                "equipment_category": "equipment_category__icontains",
                "mode_name": "mode__mode_name__icontains",
                "mode": "mode_id",
            }

            query_dict = {
                filter_dict.get(key, None): value
                for key, value in data.items()
                if value is not None
            }
            query_dict = {key: value for key, value in query_dict.items() if key}
            if "is_active" not in query_dict:
                query_dict["is_active"] = True

            queryset = EquipmentType.objects.filter(**query_dict).order_by("equipment_name")
            queryset = apply_date_time_range_filters(queryset, data)

            # # Dynamic search
            # search = data.get("search")
            # queryset = apply__EquipmentTypeListApi_search(queryset, search)

            created_by_name = data.get("created_by_name")
            modified_by_name = data.get("modified_by_name")

            if created_by_name:
                user_ids = return_user_id_by_name(created_by_name)
                queryset = queryset.filter(created_by__in=user_ids)

            if modified_by_name:
                user_ids = return_user_id_by_name(modified_by_name)
                queryset = queryset.filter(modified_by__in=user_ids)

            total_count = EquipmentType.objects.aggregate(
                total_active=Count("id", filter=Q(is_active=True)),
                total_inactive=Count("id", filter=Q(is_active=False))
            )

            total_is_active = total_count["total_active"] or 0
            total_inactive = total_count["total_inactive"] or 0

            order_by_dict = {
                "is_active": "is_active",
                "equipment_name": "equipment_name",
                "equipment_category": "equipment_category",
                "mode_name": "mode__mode_name",
                "mode": "mode_id",
            }

            query_filter = order_by_dict.get(order_by, None)
            if order_type == "desc" and query_filter:
                query_filter = f"-{query_filter}"

            if query_filter:
                queryset = queryset.order_by(query_filter)

            paginator = Paginator(queryset, page_size)
            number_pages = paginator.num_pages

            if page > number_pages and page > 1:
                return Response(
                    {"message": "Page not found"},
                    status=status.HTTP_400_BAD_REQUEST
                )

            page_obj = paginator.get_page(page)
            serializer = EquipmentTypeSerializer(page_obj, many=True, context=self.request)

            return Response(
                {
                    "count": queryset.count(),
                    "total_is_active": total_is_active,
                    "total_inactive": total_inactive,
                    "results": serializer.data,
                },
                status=status.HTTP_200_OK
            )

        except Exception as ee:
            return Response(str(ee), status=status.HTTP_400_BAD_REQUEST)


class CompanyTypeListApi(ListAPIView):
    # vendor_booking_tool_object_permissions = {
    #     'POST': (permission_company_type_list_view,)
    # }
    permission_classes = (CozentusPermission,)
    serializer_class = CompanyTypeSerializer
    queryset = CompanyType.objects.filter(is_active=True).order_by('company_type_name')


class IncotermListApi(ListAPIView):
    # vendor_booking_tool_object_permissions = {
    #     'POST': (permission_incoterm_list_view,)
    # }
    permission_classes = (CozentusPermission,)
    serializer_class = IncotermSerializer
    queryset = Incoterm.objects.filter(is_active=True).order_by('incoterm_name')


class UserCompanyCustomerListView(ListAPIView):
    permission_classes = (CozentusPermission,)
    serializer_class = CompanySerializer

    def get_queryset(self):
        try:
            user = self.request.user

            if not user or not user.id:
                raise serializers.ValidationError({"detail": "Invalid user"})

            company_ids = UserCompany.objects.filter(
                user=user,
                is_active=True
            ).values_list("company_id", flat=True)

            customer_company_ids = CompanyCustomer.objects.filter(
                company_id__in=company_ids,
                is_active=True
            ).values_list("customer_company_id", flat=True)

            queryset = Company.objects.filter(
                id__in=customer_company_ids,
                is_active=True
            ).distinct()

            return queryset

        except serializers.ValidationError:
            raise

        except Exception as e:
            logging.error(f"Error in UserCompanyCustomerListView.get_queryset: {e}", exc_info=True)
            raise serializers.ValidationError({"detail": "Failed to fetch customer companies"})


class CustomerCompanyUserListView(ListAPIView):
    """
    Returns all companies linked to the given customer_company.
    """
    permission_classes = (CozentusPermission,)
    serializer_class = CompanyReadSerializer

    def get_queryset(self):
        try:
            customer_company_id = self.kwargs.get("customer_id")

            if not Company.objects.filter(id=customer_company_id).exists():
                raise serializers.ValidationError(
                    {"detail": "Invalid customer_id. Company does not exist."}
                )

            company_ids = CompanyCustomer.objects.filter(
                customer_company_id=customer_company_id,
                is_active=True
            ).values_list("company_id", flat=True)

            queryset = Company.objects.filter(id__in=company_ids).distinct()

            return queryset

        except serializers.ValidationError:
            raise

        except Exception as e:
            logging.error(f"Error in CustomerCompanyUserListView.get_queryset: {e}", exc_info=True)
            raise serializers.ValidationError(
                {"detail": "Failed to fetch companies linked to this customer_company."}
            )
