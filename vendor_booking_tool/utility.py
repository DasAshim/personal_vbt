import io
from datetime import datetime, timedelta
import random
from enum import Enum

import xlsxwriter
from django.contrib.auth import get_user_model
from django.db.models import Value, Q

from django.db.models.functions import Concat
from django.shortcuts import render
from rest_framework import status
from rest_framework.exceptions import ValidationError
from rest_framework.pagination import PageNumberPagination
from django.db import models

User = get_user_model()

MODULES = {
    "ROLE_MANAGEMENT": {
        "Role Name": {"value": "role_name"},
        "Role Description": {"value": "role_description"},
        "Created On(UTC)": {"value": "created_on"},
        "Created By": {"value": "created_by"}, "Modified On(UTC)": {"value": "modified_on"},
        "Modified By": {"value": "modified_by"}
    },
    "USER_MANAGEMENT": {
        "Status": {
            "value": "is_active",
            "convert": {1: "Active", 0: "Inactive"}
        },
        "Email": {"value": "email"},
        "First Name": {"value": "first_name"},
        "Last Name": {"value": "last_name"},
        "Company Name": {"value": "organization_name"},
        "Role": {"value": "role_data"},
        "Phone Number": {"value": "phone_number"},
        "Legal Entity Allocation": {"value": "legal_entity_data"},
        "Last Login (UTC)": {"value": "last_login"},
        "Created On(UTC)": {"value": "created_on"},
        "Created By": {"value": "created_by"},
        "Modified On(UTC)": {"value": "modified_on"},
        "Modified By": {"value": "modified_by"}
    },
    "TRADING_PARTNER_SETUP": {
        "Status": {
            "value": "is_active",
            "convert": {1: "Active", 0: "Inactive"}
        },
        "File Format": {"value": "file_format"},
        "TP Profile Name": {"value": "profile_name"},
        "Sender ID": {"value": "sender_id"},
        "Receiver ID": {"value": "receiver_id"},
        "Sender Name": {"value": "sender_name"},
        "Receiver Name": {"value": "receiver_name"},
        "Message Type": {"value": "message_type"},
        "Message Version": {"value": "message_version"},
        "Message Direction": {
            "value": "message_direction",
            "convert": {"I": "IN", "O": "OUT"}
        },
        "Acknowledgement Flag": {
            "value": "acknowledgement_flag",
            "convert": {True: "Yes", False: "No"}
        },
        "PDF Required": {
            "value": "pdf_required",
            "convert": {True: "Yes", False: "No"}
        },
        "Allow Duplicate": {
            "value": "allow_duplicate_flag",
            "convert": {True: "Yes", False: "No"}
        },
        "Email ID": {"value": "email_id"},
        "Contact No.": {"value": "contact_number"},
        "Created By": {"value": "created_by"},
        "Created On(UTC)": {"value": "created_on"},
        "Modified By": {"value": "modified_by"},
        "Modified On(UTC)": {"value": "modified_on"}
    },
    "CODE_LIST_SETUP": {
        "Table Name": {"value": "name"},
        "Description": {"value": "description"},
        "Created By": {"value": "created_by"},
        "Created On(UTC)": {"value": "created_on"},
        "Modified By": {"value": "modified_by"},
        "Modified On(UTC)": {"value": "modified_on"}
    },
    "CONNECTIVITY": {
        "Status": {
            "value": "is_active",
            "convert": {1: "Active", 0: "Inactive"}
        },
        "Connectivity Name": {"value": "connectivity_name"},
        "Connectivity Type": {
            "value": "connectivity_type_id",
            "convert": {
                5: "SFTP",
                10: "SFTP",
                15: "API",
                20: "ESB",
                25: "AS2",
                30: "FSA",
                35: "SMTP"
            }
        },
        "Message Direction": {
            "value": "direction",
            "convert": {"I": "IN", "O": "OUT"}
        },
        "Payload": {"value": "payload"},
        "Created By": {"value": "created_by"},
        "Created On(UTC)": {"value": "created_on"},
        "Action By": {"value": "modified_by"},
        "Action On(UTC)": {"value": "modified_on"}
    },

    "CODELIST_LIBRARY": {
        "Sender ID": {"value": "sender_id"},
        "Receiver ID": {"value": "receiver_id"},
        "Message Type": {"value": "message_type"},
        "Lookup Value": {"value": "lookup_value"},
        "Replace Value 1": {"value": "text1"},
        "Replace Value 2": {"value": "text2"},
        "Replace Value 3": {"value": "text3"},
        "Replace Value 4": {"value": "text4"},
        "Replace Value 5": {"value": "text5"},
        "Replace Value 6": {"value": "text6"},
        "Replace Value 7": {"value": "text7"}
    },
    "RULES_SETUP": {
        "Rule Name": {"value": "rule_name"},
        "Outer Rule Tag": {"value": "output_tag"},
        "In Rule Tag": {"value": "input_tag"},
        "Input Path": {"value": "input_path"},
        "Code List": {"value": "codelist_name"},
        "Hardcode Value": {"value": "default_value"},
        "Data Separator": {"value": "data_separator"}
    },
}


def get_random_string(length=12, allowed_chars='abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789'):
    """
    Return a  generated random string.
    """

    return ''.join(random.choice(allowed_chars) for _ in range(length))


class CustomPagination(PageNumberPagination):
    page_size = 50
    page_size_query_param = 'page_size'
    max_page_size = 10000


def apply_date_time_range_filters(queryset, data, module_id=0):
    date_filters = {}
    summary_keys = ["due_date__gte", "received_on__gte", "invoice_date__gte", "due_date__lte", "received_on__lte",
                    "invoice_date__lte"]

    # Collect start and end date filters
    for key, value in data.items():
        if value and (key.endswith("_start_date") or key.endswith("_end_date")):
            filter_key = key.replace("_start_date", "__gte").replace("_end_date", "__lte")
            date_value = datetime.fromisoformat(value.replace("Z", "+00:00"))

            if filter_key.endswith("__lte"):
                date_value += timedelta(hours=23, minutes=59, seconds=59)
            if filter_key in summary_keys:
                filter_key = f'doc_details__{filter_key}'
            date_filters[filter_key] = date_value

    if date_filters:
        queryset = queryset.filter(**date_filters)

    return queryset


class BaseUserModel(models.Model):
    created_on = models.DateTimeField(auto_now_add=True)
    created_by = models.PositiveIntegerField(null=True)
    modified_on = models.DateTimeField(null=True, blank=True)
    modified_by = models.PositiveIntegerField(null=True)

    objects = models.Manager()

    class Meta:
        abstract = True
