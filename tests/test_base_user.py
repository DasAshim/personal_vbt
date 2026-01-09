import os
from django.utils import timezone

# from common_app.models import Currency
# from freight_audit_project.utility import RateCardTypeEnum, ApplicableTypeEnum
# from master.models import Customer, CustomerSBU, TransportMode, Vendor, VendorTransportMode, UserCompany, Shipment, \
#     RateCard, Surcharges, ChargeType
# from user_management.models import Client, UserTypeDomain, UserProfile

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'Vendor_Booking_Tool.settings')
from rest_framework.test import APITestCase, APIClient
from django.contrib.auth import get_user_model
from django.urls import reverse

from acl.models import Role, RolePermission, UserRole, MasterPrivilege
from acl.permissions import permission_role_list, permission_role_create, permission_role_edit, permission_role_delete, \
    permission_role_permission_create, \
    permission_role_permission_list  # permission_role_user_create

# from common_app.permissions import permission_currency_exchange_create,permission_currency_exchange_retrieve,permission_currency_exchange_edit,\
#                                 permission_currency_exchange_delete,permission_currency_exchange_list_view,permission_country_create,permission_country_retrieve,\
#                                 permission_country_edit,permission_country_delete,permission_country_list_view,permission_charge_sheet_create,permission_charge_sheet_retrieve,\
#                                 permission_charge_sheet_edit,permission_charge_sheet_delete,permission_charge_sheet_list_view,permission_file_type_create,permission_file_type_retrieve,\
#                                 permission_file_type_edit,permission_file_type_delete,permission_file_type_list_view,permission_document_type_create,permission_document_type_retrieve,\
#                                 permission_document_type_edit,permission_document_type_delete,permission_document_type_list_view,permission_zip_alias_list_view,permission_zip_alias_create,\
#                                 permission_zip_alias_retrieve,permission_zip_alias_edit,permission_zip_alias_delete,permission_vat_alias_list_view,permission_vat_alias_retrieve,\
#                                 permission_vat_alias_edit,permission_vat_alias_delete,permission_vat_alias_create,permission_name_alias_create,permission_name_alias_retrieve,\
#                                 permission_name_alias_edit,permission_name_alias_delete,permission_name_alias_list_view,permission_currency_create,permission_currency_retrieve,\
#                                 permission_currency_edit,permission_currency_delete,permission_currency_list_view,permission_currency_alias_create,permission_currency_alias_retrieve,\
#                                 permission_currency_alias_edit,permission_currency_alias_delete,permission_currency_alias_list_view,permission_city_alias_list_view,\
#                                 permission_city_alias_retrieve,permission_city_alias_edit,permission_city_alias_delete,permission_city_alias_create,permission_billing_retrieve,\
# permission_billing_list_view
#
# from connectivity.permissions import permission_connectivity_setup_create,permission_connectivity_setup_retrieve,permission_connectivity_setup_edit,\
#                                     permission_connectivity_setup_delete,permission_connectivity_setup_list_view,permission_smtp_connectivity_create,\
#                                     permission_smtp_connectivity_retrieve,permission_smtp_connectivity_edit,permission_smtp_connectivity_delete,\
#                                     permission_smtp_connectivity_list_view,permission_ftp_connectivity_create,permission_ftp_connectivity_retrieve,\
#                                     permission_ftp_connectivity_edit,permission_ftp_connectivity_delete,permission_ftp_connectivity_list_view,\
#                                     permission_sftp_connectivity_create,permission_sftp_connectivity_retrieve,permission_sftp_connectivity_edit,\
#                                     permission_sftp_connectivity_delete,permission_sftp_connectivity_list_view,permission_email_receive_connectivity_create,\
#                                     permission_email_receive_connectivity_retrieve,permission_email_receive_connectivity_edit,permission_email_receive_connectivity_delete,\
#                                     permission_email_receive_connectivity_list_view,permission_email_send_connectivity_create,permission_email_send_connectivity_retrieve,\
#                                     permission_email_send_connectivity_edit,permission_email_send_connectivity_delete,permission_email_send_connectivity_list_view
#
# from extraction.permissions import permission_document_create, permission_document_detail_view, permission_document_detail_edit,permission_document_detail_delete,\
#                                     permission_document_list_view,permission_extracted_data_edit, permission_extracted_data_list,permission_extracted_data_view,\
#                                     permission_action_status_create,permission_action_status_retrieve,permission_action_status_edit,permission_action_status_delete,permission_action_status_list,\
#                                     permission_validation_module_create, permission_validation_module_retrieve, permission_validation_module_edit,permission_validation_module_delete,\
#                                     permission_validation_module_list, permission_validation_rule_bulk_create, permission_validation_rule_list
#
# from config_management.permissions import permission_column_setting_bulk_create
#
# from master.permissions import (permission_shipment_detail_view, permission_shipment_detail_edit,
#                           permission_shipment_detail_delete, permission_shipment_create, permission_shipment_list_view,
#                           permission_contract_create,permission_charge_type_edit,permission_charge_type_list_view,permission_charge_type_create,
#                           permission_contract_retrieve, permission_contract_edit, permission_contract_delete,
#                           permission_contract_list_view,permission_transport_mode_create,permission_charge_type_retrieve,permission_charge_type_delete,
#                           permission_rate_card_create, permission_rate_card_retrieve, permission_rate_card_edit,
#                           permission_rate_card_delete,permission_transport_mode_detail_view,permission_transport_mode_detail_edit,
#                           permission_rate_card_list_view, permission_user_company_create,
#                           permission_user_company_view,permission_transport_mode_detail_delete,
#                           permission_user_company_edit,permission_transport_mode_list_view,
#                           permission_user_company_delete, permission_user_company_list, permission_error_code_list_view,
#                           permission_error_code_retrieve, permission_error_code_edit, permission_error_code_delete,
#                           permission_error_code_create, permission_master_error_category_create,
#                           permission_master_error_category_edit,
#                           permission_master_error_category_retrieve, permission_service_type_create,
#                           permission_service_type_retrieve,
#                           permission_service_type_edit, permission_service_type_delete,
#                           permission_service_type_list_view,
#                           permission_uom_create, permission_uom_retrieve, permission_uom_edit, permission_uom_delete,
#                           permission_uom_list_view,
#                           permission_customer_create, permission_customer_list, permission_customer_view,
#                           permission_customer_edit, permission_customer_delete)
#
# from notification.permissions import (permission_user_activity_log_list,
#     permission_system_announcement_create, permission_system_announcement_update, permission_system_announcement_delete,
#     permission_system_announcement_list, permission_system_announcement_retrieve, permission_user_notification_list,
#     permission_user_notification_retrieve, permission_user_notification_update, permission_user_notification_delete,
#     permission_user_notification_create)
#
# from tracker_email.permissions import (permission_email_list,
#                           permission_download_email_attachment,
#                           permission_assigned_email, permission_comment_create, permission_remark_create,
#                           permission_email_template_manual_create, permission_email_template_auto_create,
#                           permission_email_template_auto_delete, permission_email_template_auto_update,
#                           permission_email_template_manual_delete, permission_email_template_manual_update,
#                           permission_email_template_auto_list, permission_email_template_manual_list,
#                           permission_email_template_manual_private_create,
#                           permission_email_template_manual_private_delete,
#                           permission_email_template_manual_private_update, permission_email_template_usage_list, )
#
# from user_management.permissions import (permission_user_list_view, permission_client_create, permission_client_edit,
#                           permission_client_delete, permission_client_retrieve, permission_user_status_edit,
#                           permission_user_create,permission_application_create,permission_application_edit,permission_application_delete,
#                           permission_user_detail_edit, permission_user_detail_delete)

import json
import jwt
from decouple import config
from datetime import *
from user_management.models import User

# User = get_user_model()

privileges = [permission_role_list, permission_role_create, permission_role_edit, permission_role_delete,
              permission_role_permission_create]  # permission_user_list_view,
#                     permission_role_permission_list,permission_role_user_create,permission_currency_exchange_create, permission_currency_exchange_retrieve,
#                       permission_currency_exchange_edit,permission_currency_exchange_delete,permission_currency_exchange_list_view,permission_country_create,
#                         permission_country_retrieve,permission_country_edit,permission_country_delete,permission_country_list_view,
#                         permission_charge_sheet_create,permission_charge_sheet_edit,permission_charge_sheet_delete,permission_charge_sheet_retrieve,
#                         permission_charge_sheet_list_view,permission_file_type_create,permission_file_type_retrieve,permission_file_type_edit,
#                         permission_file_type_delete,permission_file_type_list_view,permission_document_type_create,permission_document_type_retrieve,
#                         permission_document_type_edit,permission_document_type_delete,permission_document_type_list_view,permission_zip_alias_list_view,
#                         permission_zip_alias_create,permission_zip_alias_retrieve,permission_zip_alias_edit,permission_zip_alias_delete,permission_vat_alias_list_view,
#                         permission_vat_alias_retrieve,permission_vat_alias_edit,permission_vat_alias_delete,permission_vat_alias_create,permission_name_alias_create,
#                         permission_name_alias_retrieve,permission_name_alias_edit,permission_name_alias_delete,permission_name_alias_list_view,permission_currency_create,
#                         permission_currency_retrieve,permission_currency_edit,permission_currency_delete,permission_currency_list_view,permission_currency_alias_create,
#                         permission_currency_alias_retrieve,permission_currency_alias_edit,permission_currency_alias_delete,permission_currency_alias_list_view,
#                         permission_city_alias_list_view,permission_city_alias_retrieve,permission_city_alias_edit,permission_city_alias_delete,permission_city_alias_create,
#                         permission_billing_retrieve,permission_billing_list_view,permission_charge_type_edit,permission_charge_type_list_view,permission_charge_type_create,
#                       permission_column_setting_bulk_create,permission_connectivity_setup_create, permission_connectivity_setup_retrieve,
#                       permission_connectivity_setup_edit,permission_connectivity_setup_delete, permission_connectivity_setup_list_view,
#                       permission_smtp_connectivity_create,permission_smtp_connectivity_retrieve, permission_smtp_connectivity_edit,
#                       permission_smtp_connectivity_delete,permission_smtp_connectivity_list_view, permission_ftp_connectivity_create,
#                       permission_ftp_connectivity_retrieve,permission_ftp_connectivity_edit, permission_ftp_connectivity_delete,
#                       permission_ftp_connectivity_list_view,permission_sftp_connectivity_create, permission_sftp_connectivity_retrieve,
#                       permission_sftp_connectivity_edit,permission_sftp_connectivity_delete, permission_sftp_connectivity_list_view,
#                       permission_email_receive_connectivity_create,permission_email_receive_connectivity_retrieve, permission_email_receive_connectivity_edit,
#                       permission_email_receive_connectivity_delete,permission_email_receive_connectivity_list_view, permission_email_send_connectivity_create,
#                       permission_email_send_connectivity_retrieve,permission_email_send_connectivity_edit, permission_email_send_connectivity_delete,permission_email_send_connectivity_list_view,
#                       permission_document_create, permission_document_detail_view, permission_document_detail_edit,
#                       permission_document_detail_delete,permission_transport_mode_list_view,
#                       permission_document_list_view, permission_extracted_data_view, permission_extracted_data_edit,
#                       permission_extracted_data_list,permission_transport_mode_detail_delete,
#                       permission_extracted_data_view, permission_action_status_create,permission_action_status_retrieve,
#                       permission_action_status_edit, permission_action_status_delete, permission_action_status_list,
#                       permission_shipment_detail_view, permission_shipment_detail_edit,
#                       permission_shipment_detail_delete, permission_shipment_create, permission_shipment_list_view,
#                        permission_contract_create,permission_transport_mode_detail_edit,
#                       permission_contract_retrieve, permission_contract_edit, permission_contract_delete,
#                       permission_contract_list_view,
#                       permission_rate_card_create, permission_rate_card_retrieve, permission_rate_card_edit,
#                       permission_rate_card_delete,permission_charge_type_retrieve,permission_charge_type_delete,
#                       permission_rate_card_list_view, permission_user_company_create,
#                       permission_user_company_view,
#                       permission_user_company_edit,
#                       permission_user_company_delete, permission_user_company_list, permission_error_code_list_view,
#                       permission_error_code_retrieve, permission_error_code_edit, permission_error_code_delete,
#                       permission_error_code_create, permission_master_error_category_create,
#                       permission_master_error_category_edit,
#                       permission_master_error_category_retrieve, permission_service_type_create,
#                       permission_service_type_retrieve,
#                       permission_service_type_edit, permission_service_type_delete,
#                       permission_service_type_list_view,
#                       permission_uom_create, permission_uom_retrieve, permission_uom_edit, permission_uom_delete,
#                       permission_uom_list_view,permission_transport_mode_detail_view,
#                       permission_customer_create, permission_customer_list, permission_customer_view,
#                       permission_customer_edit, permission_customer_delete,
#                       permission_user_activity_log_list,permission_transport_mode_create,
#                       permission_system_announcement_create, permission_system_announcement_update,
#                       permission_system_announcement_delete,
#                       permission_system_announcement_list, permission_system_announcement_retrieve,
#                       permission_user_notification_list,
#                       permission_user_notification_retrieve, permission_user_notification_update,
#                       permission_user_notification_delete,
#                       permission_user_notification_create, permission_email_list,
#                           permission_download_email_attachment,
#                           permission_assigned_email, permission_comment_create, permission_remark_create,
#                           permission_email_template_manual_create, permission_email_template_auto_create,
#                           permission_email_template_auto_delete, permission_email_template_auto_update,
#                           permission_email_template_manual_delete, permission_email_template_manual_update,
#                           permission_email_template_auto_list, permission_email_template_manual_list,
#                           permission_email_template_manual_private_create,
#                           permission_email_template_manual_private_delete,
#                           permission_email_template_manual_private_update, permission_email_template_usage_list,
#                       permission_user_list_view, permission_client_create, permission_client_edit,
#                       permission_client_delete, permission_client_retrieve, permission_user_status_edit,
#                       permission_user_create,permission_application_create,permission_application_edit,
#                       permission_user_detail_edit, permission_user_detail_delete,permission_application_delete,
# permission_validation_module_create, permission_validation_module_retrieve, permission_validation_module_edit,permission_validation_module_delete,\
#                                     permission_validation_module_list, permission_validation_rule_bulk_create, permission_validation_rule_list
#                       ]

# class BaseTestUser(APITestCase):
#     databases = {'default', 'contenttypes_session_db'}      #'client_test_db',
#
#     def setUp(self):
#         """
#         Set up test data including a user and UserActivity instances.
#         """
#         # Create a test user
#         self.test_client = Client.objects.create(
#             name="Client1",
#             email='client1@gmail.com',
#             # database_name='client_test_db'
#         )
#
#
#         self.user = User.objects.create(
#             first_name='John',
#             # last_name='Doe',
#             phone_number='9876545670',
#             email='Srikanta@cozentus.com',
#             # password=None,
#             # is_delete=False,
#             # user_type=2,
#             # client_id=self.test_client.id,
#             is_active=True,
#             user_type= 5
#             # is_superuser = True,
#             # is_staff = True
#         )
#         self.user.set_unusable_password()
#         self.user.save()
#         # self.user.user_permissions.add(permission_user_activity_log_list.module_id)
#         self.role = Role.objects.create(name="Test Role", description="Role for testing", user_type=5)
#         # Create a test role and assign it to the user
#
#
#
#         self.master_privileges = []
#         for priv in privileges:
#             if privilege := MasterPrivilege.objects.filter(name=priv.name).first():
#                 pass
#             else:
#                 privilege = MasterPrivilege.objects.create(
#                     name=priv.name,
#                     desc=priv.desc,
#                     module_id=priv.module_id
#
#                 )
#             RolePermission.objects.create(privilege=privilege, role=self.role)
#             self.master_privileges.append(privilege)
#
#         UserRole.objects.create(user=self.user, role=self.role)
#         self.client = APIClient()
#         # self.client.force_authenticate(user=self.user)
#         ad_data = json.loads(config("AZURE_AD_DATA").replace("\'", "\""))
#         tenant_id = ad_data.get("tenant_id")
#         payload = {
#             "unique_name": 'Srikanta@cozentus.com',
#             "upn": 'Srikanta@cozentus.com',
#             "iss": f"https://sts.windows.net/{tenant_id}/",
#             "exp": datetime.now(timezone.utc) + timedelta(hours=1)  # token expiration time
#         }
#
#         secret_key = config("SECRET_KEY")
#         access_token = jwt.encode(payload, secret_key, algorithm='HS256')
#         self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {access_token}')
#
#     def setUpSuperUser(self):
#         self.test_client = Client.objects.create(
#             name="Client1",
#             email='client1@gmail.com',
#             # database_name='client_test_db'
#         )
#
#         self.user = User.objects.create(
#             first_name='John',
#             # last_name='Doe',
#             # phone_number='9876545670',
#             email='Srikanta@cozentus.com',
#             # password=None,
#             # is_delete=False,
#             # user_type=2,
#             # client_id=self.test_client.id,
#             is_active=True,
#             user_type=5,
#             is_superuser = True,
#             is_staff = True
#         )
#         self.user.set_unusable_password()
#         self.user.save()
#
#         self.client = APIClient()
#         # self.client.force_authenticate(user=self.user)
#         ad_data = json.loads(config("AZURE_AD_DATA").replace("\'", "\""))
#         tenant_id = ad_data.get("tenant_id")
#         payload = {
#             "unique_name": 'Srikanta@cozentus.com',
#             "upn": 'Srikanta@cozentus.com',
#             "iss": f"https://sts.windows.net/{tenant_id}/",
#             "exp": datetime.now(timezone.utc) + timedelta(hours=1)  # token expiration time
#         }
#
#         secret_key = config("SECRET_KEY")
#         access_token = jwt.encode(payload, secret_key, algorithm='HS256')
#         self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {access_token}')
#
#
#
#
#
# class BaseTestClientUser(APITestCase):
#     databases = {'default', 'contenttypes_session_db'}      #'client_test_db',
#
#     def setUp(self):
#         """
#         Set up test data including a user and UserActivity instances.
#         """
#         # Create a test user
#         self.test_client = Client.objects.create(
#             name="Client1",
#             email='client1@gmail.com',
#             # client_uuid = '4a6b8149-2092-4487-afac-8066c47c3a00'
#             # database_name='client_test_db'
#         )
#
#         UserTypeDomain.objects.create(
#             user_type = 10,
#             domain_name = "bridgenetsolutions.com"
#         )
#
#         self.customer = Customer.objects.create(name='3M', record_id = -1, client_id = self.test_client.id)
#         self.sbu = CustomerSBU.objects.create(name='3M Australia', record_id=-1, client_id=self.test_client.id, customer = self.customer)
#         self.tm = TransportMode.objects.create(client_id = self.test_client.id, name='OCEAN')
#         self.vendor = Vendor.objects.create(client_id = self.test_client.id, name='OOCL Australia', record_id = -1, registration_code = 'OOCLA',
#                                             service_level_type = 5)
#         VendorTransportMode.objects.create(client_id = self.test_client.id, transport_mode = self.tm, vendor = self.vendor)
#
#         self.user = User.objects.create(
#             first_name='John',
#             # last_name='Doe',
#             phone_number='9876545670',
#             email='rbera@bridgenetsolutions.com',
#             # password=None,
#             # is_delete=False,
#             # user_type=2,
#             client_id=self.test_client.id,
#             is_active=True,
#             user_type= 10,
#             # is_superuser = True,
#             # is_staff = True
#         )
#         self.user.set_unusable_password()
#         self.user.save()
#         UserCompany.objects.create(client_id =self.test_client.id,user_id = self.user.id, company_id = self.customer.id,company_sbu_id = None,
#                                     company_type = 5)
#         UserCompany.objects.create(client_id=self.test_client.id, user_id=self.user.id, company_id=self.customer.id,
#                                    company_sbu_id=self.sbu.id,
#                                    company_type=5)
#         UserCompany.objects.create(client_id=self.test_client.id, user_id=self.user.id, company_id=self.vendor.id,
#                                    company_sbu_id=None,
#                                    company_type=10)
#         self.currency = Currency.objects.create(is_active = True,name = 'American Dollar',symbol = 'USD')
#         self.shipment = Shipment.objects.create(is_active = True,client_id = self.test_client.id,booking_no = 'BNST000001234',ocean_reference_number = None,
#                             contract_number = None,house_bl_number = 'NAM65432', master_bl_number = 'NAM65432',customer = self.customer.id,customer_sbu = self.sbu.id,
#                             transport_mode = self.tm.id)
#
#         self.rate_card = RateCard.objects.create(is_active = True,client_id = self.test_client.id,shipment = self.shipment,vendor = self.vendor.id,
#                                                 rate_card_type =  RateCardTypeEnum.MAIN.CODE,valid_from = datetime.now(timezone.utc),valid_to = None)
#
#         self.chargetype1 = ChargeType.objects.create(client_id =self.test_client.id,is_active = True,name = 'Basic Freight',code = 'BF01',
#                                                         applicable_type= ApplicableTypeEnum.ORIGIN.CODE)
#         self.chargetype2 = ChargeType.objects.create(client_id=self.test_client.id, is_active=True,
#                                                      name='Ocean Freight', code='OF01',
#                                                      applicable_type=ApplicableTypeEnum.ORIGIN.CODE)
#
#         self.surcharge1 = Surcharges.objects.create(is_active = True,client_id = self.test_client.id,rate_card = self.rate_card,surcharge_code = self.chargetype1.code,
#                                                     surcharge_name = self.chargetype1.name,surcharge_amount = 1289,surcharge_currency = self.currency.id,
#                                                     applicable_type = ApplicableTypeEnum.ORIGIN.CODE)
#         self.surcharge2 = Surcharges.objects.create(is_active=True, client_id=self.test_client.id,
#                                                     rate_card=self.rate_card, surcharge_code=self.chargetype2.code,
#                                                     surcharge_name=self.chargetype2.name, surcharge_amount=1043,
#                                                     surcharge_currency=self.currency.id,
#                                                     applicable_type=ApplicableTypeEnum.ORIGIN.CODE)
#
#         # UserProfile.objects.create(
#         #     alternative_email='rajendra.bera@cozentus.com',
#         #     user_id = self.user.id
#         # )
#         # self.user.user_permissions.add(permission_user_activity_log_list.module_id)
#         self.role = Role.objects.create(name="BNS Admin", description="Role for testing", client_id = self.test_client.id, user_type=10)
#         # Create a test role and assign it to the user
#
#
#         self.master_privileges = []
#         for priv in privileges:
#             if privilege := MasterPrivilege.objects.filter(name=priv.name).first():
#                 pass
#             else:
#                 privilege = MasterPrivilege.objects.create(
#                     name=priv.name,
#                     desc=priv.desc,
#                     module_id=priv.module_id,
#                     # client_id=self.test_client.id
#                 )
#             RolePermission.objects.create(privilege=privilege, role=self.role, client_id=self.test_client.id)
#             self.master_privileges.append(privilege)
#
#         UserRole.objects.create(user=self.user, role=self.role, client_id=self.test_client.id)
#         # Customer.objects.create(name = '3M', client = self.test_client.id, record_id = '1')
#         self.client = APIClient()
#         # self.client.force_authenticate(user=self.user)
#         ad_data = json.loads(config("AZURE_AD_DATA").replace("\'", "\""))
#         # print(ad_data)
#         tenant_id = ad_data[0].get("tenant_id")
#         payload = {
#             "unique_name": 'rbera@bridgenetsolutions.com',
#             "upn": 'rbera@bridgenetsolutions.com',
#             "iss": f"https://sts.windows.net/{tenant_id}/",
#             "exp": datetime.now(timezone.utc) + timedelta(hours=1)  # token expiration time
#         }
#
#         secret_key = config("SECRET_KEY")
#         access_token = jwt.encode(payload, secret_key, algorithm='HS256')
#         self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {access_token}')
#
#     # def setUpSuperUser(self):
#     #     self.test_client = Client.objects.create(
#     #         name="Client1",
#     #         email='client1@gmail.com',
#     #         # database_name='client_test_db'
#     #     )
#     #
#     #     self.user = User.objects.create(
#     #         first_name='John',
#     #         # last_name='Doe',
#     #         # phone_number='9876545670',
#     #         email='Srikanta@cozentus.com',
#     #         # password=None,
#     #         # is_delete=False,
#     #         # user_type=2,
#     #         client_id=self.test_client.id,
#     #         is_active=True,
#     #         user_type=10,
#     #         is_superuser = True,
#     #         is_staff = True
#     #     )
#     #     self.user.set_unusable_password()
#     #     self.user.save()
#     #
#     #     self.client = APIClient()
#     #     # self.client.force_authenticate(user=self.user)
#     #     ad_data = json.loads(config("AZURE_AD_DATA").replace("\'", "\""))
#     #     tenant_id = ad_data.get("tenant_id")
#     #     payload = {
#     #         "unique_name": 'Srikanta@cozentus.com',
#     #         "upn": 'Srikanta@cozentus.com',
#     #         "iss": f"https://sts.windows.net/{tenant_id}/",
#     #         "exp": datetime.now(timezone.utc) + timedelta(hours=1)  # token expiration time
#     #     }
#     #
#     #     secret_key = config("SECRET_KEY")
#     #     access_token = jwt.encode(payload, secret_key, algorithm='HS256')
#     #     self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {access_token}')

from rest_framework.test import APITestCase, APIClient
from django.contrib.auth import get_user_model
from acl.models import Role, UserRole

User = get_user_model()


class BaseTestJWTUser(APITestCase):
    databases = {"default"}

    def setUp(self):
        super().setUp()

        # Create a test user
        self.user = User.objects.create_user(
            email="test@example.com",
            first_name="Unit",
            password="Test@123",

        )

        # Create role with required ID = 1
        self.role = Role.objects.create(
            id=1,
            role_name="Admin",
            role_description="Unit Test Role"
        )

        # Assign role to user
        UserRole.objects.create(
            user=self.user,
            role=self.role
        )

        # Authenticate client without JWT complexity
        self.client = APIClient()
        self.client.force_authenticate(user=self.user)
