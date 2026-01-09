import dateutil.parser
import logging
from datetime import datetime, timezone, timedelta
from decimal import Decimal

from django.utils import timezone as utils_timezone

from enum import Enum

DATE_FOLDER_FORMAT = "%Y/%m/%d"


def get_custom_folder_path(document_type_id, is_temporary, data_dict: dict, application_name,
                           le_id=None, document_type_name=""):
    folder_path = []

    # Append the current date in YYYY/MM/DD format
    current_date = datetime.now().strftime(DATE_FOLDER_FORMAT)

    folder_path.append(current_date)

    return "/".join(folder_path)


class BaseEnum(Enum):
    def __init__(self, code, description):
        self.CODE = code
        self.DESCRIPTION = description

    @classmethod
    def get_module_id_by_name(cls, module_name):
        """
        Retrieve the module_id by providing the module_name.
        :param module_name: The name of the module as a string.
        :return: The corresponding module_id or None if not found.
        """
        if not module_name:
            return None

        cleaned_input = module_name.strip().lower()
        for module in cls:
            if module.DESCRIPTION.strip().lower() == cleaned_input:
                return module.CODE
        return None

    @classmethod
    def get_module_name_by_id(cls, module_id):
        """
        Retrieve the module_name by providing the module_id.
        :param module_id: The ID of the module.
        :return: The corresponding module_name or None if not found.
        """
        if not module_id:
            return None

        for module in cls:
            if module.value[0] == module_id:
                return module.value[1]
        return None

    @classmethod
    def choices(cls):
        """
        Generate choices for Django model fields.
        :return: List of tuples (code, description.
        """

        return [(module.CODE, module.DESCRIPTION) for module in cls]

class ShipmentStatusEnum(BaseEnum):
    DRAFT = (5, "Draft")
    BOOKED = (10, "Booked")
    CONFIRMED = (15, "Confirmed")
    SHIPPED = (25, "Shipped")
    MODIFIED = (20, "Modified")
    CANCELLED = (30, "Cancelled")

class TransportModeEnum(BaseEnum):
    OCEAN = (5, "Ocean")
    AIR = (10, "Air")
    Road = (15, "Road")
    RAIL = (20, "Rail")

class ServiceTypeEnum(BaseEnum):
    CY = (5, "CY")
    CFS = (10, 'CFS')

class CargoTypeEnum(BaseEnum):
    NORMAL = (5, "Normal")
    REEFER = (10, "Reefer")
    DG = (15, "Dangerous Goods")

class CompanyTypeEnum(BaseEnum):
    """
    Enum representing the type of logistics company:
    """
    VENDOR = (5, "Vendor")
    ORIGIN_AGENT = (10, "Origin_agent")
    DESTINATION_AGENT = (15, "Destination_agent")
    CUSTOMER = (20, "Customer")
    SUPPLIER = (25, "Supplier")

class IncotermEnum(BaseEnum):
    EXW = (5, "ExWorks")
    FOB = (10, "FreeOnBoard")
    FCA = (15, "FreeCarrier")
    DAP = (20, "DeliveredAtPlace")
    FAS = (25, "Free Alongside Ship")
    CFR = (30, "Cost and Freight")
    CIS = (35, "Cost, Insurance and Freight")
    CPT = (40, "Carriage Paid To")
    CIP = (45, "Carriage and Insurance Paid To")
    DAF = (50, "Delivered At Frontier")
    DPU = (55, "Delivered at Place Unloaded")
    DDP = (60, "Delivered Duty Paid")
    DDU = (65, "Delivered Duty Unpaid")

class PaymentTermsEnum(BaseEnum):
    PREPAID = (5, "Prepaid")
    COLLECT = (10, "Collect")