from django.db.models import Value
from django.db.models.functions import Concat

from decimal import Decimal, InvalidOperation
from rest_framework import serializers
from shipment_management.utility import TransportModeEnum
from master_data_management.models import Company
from django.db.models import Q
import re


def get_company_info():
    """
    Returns a company .
    """
    queryset = Company.objects.values('id', 'name')
    company_dict = {c['id']: c['name'] for c in queryset}
    return company_dict


def validate_decimal_coordinate(value, field_name: str, min_val: float, max_val: float):
    """
    Validates a decimal coordinate value( latitude or longitude )
    - Allows None (for nullable fields)
    - Checks numeric validity
    - Ensures within range
    - Enforces up to 6 decimal places
    """

    if value is None:
        return

    try:
        dec_value = Decimal(value)
    except (InvalidOperation, TypeError):
        raise serializers.ValidationError(
            {field_name: f"{field_name.capitalize()} must be a valid decimal number."}
        )

    if dec_value < Decimal(str(min_val)) or dec_value > Decimal(str(max_val)):
        raise serializers.ValidationError(
            {field_name: f"{field_name.capitalize()} must be between {min_val} and {max_val}."}
        )

    parts = str(dec_value).split('.')
    if len(parts) == 2 and len(parts[1]) > 6:
        raise serializers.ValidationError(
            {field_name: f"{field_name.capitalize()} cannot have more than 6 decimal places."}
        )


def apply_port_of_loading_search(queryset, search):
    if search:
        queryset = queryset.filter(
            # Text fields
            Q(name__icontains=search) |
            Q(code__icontains=search) |
            Q(country__icontains=search) |
            Q(unlocode__icontains=search) |
            Q(timezone__icontains=search) |
            Q(address__icontains=search) |
            Q(description__icontains=search) |
            Q(supplyx_code__icontains=search) |

            # Numerical fields (exact match)
            Q(latitude__icontains=search) |
            Q(longitude__icontains=search)
        )
    return queryset


def apply_supplier_search(queryset, search):
    if search:
        queryset = queryset.filter(
            # Text fields
            Q(name__icontains=search) |
            Q(code__icontains=search) |
            Q(country__icontains=search) |
            Q(unlocode__icontains=search) |
            Q(timezone__icontains=search) |
            Q(address__icontains=search) |
            Q(description__icontains=search) |
            Q(supplyx_code__icontains=search) |

            # Numerical fields (exact match)
            Q(latitude__icontains=search) |
            Q(longitude__icontains=search)
        )
    return queryset


from django.db.models import Q


def apply_port_of_destination_search(queryset, search):
    if search:
        queryset = queryset.filter(
            # Text fields
            Q(name__icontains=search) |
            Q(code__icontains=search) |
            Q(country__icontains=search) |
            Q(unlocode__icontains=search) |
            Q(timezone__icontains=search) |
            Q(address__icontains=search) |
            Q(description__icontains=search) |
            Q(supplyx_code__icontains=search) |

            # Numerical fields (exact match)
            Q(latitude__icontains=search) |
            Q(longitude__icontains=search)
        )
    return queryset


# def apply_port_of_destination_search(queryset, search):
#     if search:
#         queryset = queryset.filter(
#             Q(name__icontains=search) |
#             Q(code__icontains=search) |
#             Q(country__icontains=search) |
#             Q(unlocode__icontains=search) |
#             Q(address__icontains=search) |
#             Q(description__icontains=search)
#         )
#     return queryset
from django.db.models import Q


def apply_company_search(queryset, search):
    if search:
        queryset = queryset.filter(
            # Text fields
            Q(name__icontains=search) |
            Q(short_name__icontains=search) |
            Q(country__icontains=search) |
            Q(email__icontains=search) |
            Q(phone__icontains=search) |
            Q(contact_person__icontains=search) |
            Q(address__icontains=search) |
            Q(supplyx_code__icontains=search) |

            # Numerical fields (exact match)
            Q(company_type__icontains=search) |
            Q(parent_company__icontains=search)
        )
    return queryset


from django.db.models import Q

from django.db.models import Q


def apply_carrier_search(queryset, search):
    if not search:
        return queryset

    search_str = str(search).strip().lower()

    # --------------------------------
    # Base text search
    # --------------------------------
    q_objects = (
            Q(name__icontains=search_str) |
            Q(carrier_code__icontains=search_str) |
            Q(description__icontains=search_str) |
            Q(supplyx_code__icontains=search_str)
    )

    # --------------------------------
    # Transportation Mode search (ENUM)
    # --------------------------------

    # Case 1: Search by enum name ("ocean", "road", etc.)
    transport_mode_id = TransportModeEnum.get_module_id_by_name(search_str)
    if transport_mode_id is not None:
        q_objects |= Q(transportation_mode=transport_mode_id)

    # Case 2: Search by numeric ID ("5")
    if search_str.isdigit():
        q_objects |= Q(transportation_mode=int(search_str))

    return queryset.filter(q_objects)


# def apply_carrier_search(queryset, search):
#     if search:
#         queryset = queryset.filter(
#             # Text fields
#             Q(name__icontains=search) |
#             Q(carrier_code__icontains=search) |
#             Q(description__icontains=search) |
#             Q(supplyx_code__icontains=search) |
#
#             # Numerical fields (exact match)
#             Q(transportation_mode__icontains=search)
#         )
#     return queryset

from django.db.models import Q


def apply_company_customer_search(queryset, search):
    if search:
        queryset = queryset.filter(
            Q(company__name__icontains=search) |
            Q(customer_company__name__icontains=search) |
            Q(company__short_name__icontains=search) |
            Q(customer_company__short_name__icontains=search) |
            Q(company__country__icontains=search) |
            Q(customer_company__country__icontains=search) |
            Q(company__supplyx_code__icontains=search) |
            Q(customer_company__supplyx_code__icontains=search)
        )
    return queryset
