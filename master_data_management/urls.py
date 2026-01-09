from django.urls import path
from . import views
from .views import CarrierCreateView, SupplierCreateView

urlpatterns = [
    path('v1/pol', views.PortOfLoadingCreateView.as_view(), name='pol_create'),
    path('v1/pol/list', views.PortOfLoadingFilterApi.as_view(),name='pol_list'),
    path('v1/pol/<int:pk>', views.PortOfLoadingUpdateView.as_view(), name = 'pol_edit'),

    path('v1/pod',views.PortOfDestinationCreateView.as_view(), name = 'pod_create'),
    path('v1/pod/list', views.PortOfDestinationFilterApi.as_view(), name = 'pod_list'),
    path('v1/pod/<int:pk>', views.PortOfDestinationUpdateView.as_view(), name = 'pod_edit'),

    path('v1/company', views.CompanyCreateView.as_view(), name='company_create'),
    path('v1/company/<int:pk>', views.CompanyUpdateView.as_view(), name = 'company_edit'),
    path('v1/company/list', views.CompanyFilterApi.as_view(), name = 'company_list'),

    path('v1/carrier', CarrierCreateView.as_view(), name='carrier_create'),
    path('v1/carrier/<int:pk>', views.CarrierUpdateView.as_view(), name = 'carrier_edit'),
    path('v1/carrier/list', views.CarrierFilterApi.as_view(), name = 'carrier_list'), # till here testcses are done

    # path('v1/user/company', views.UserCompanyCreateAPI.as_view(), name= 'user_company_create'),

    path('v1/customer-mappings', views.CustomerMappingCreateView.as_view(), name= 'customer_mapping_create'),
    path('v1/customer-mappings/<int:company_id>', views.CustomerMappingUpdateView.as_view(), name = 'customer_mapping_edit'),
    path('v1/customer-mappings/list', views.CompanyCustomerFilterApi.as_view(), name='customer_mapping_list'),

    path('v1/supplier', SupplierCreateView.as_view(), name='supplier_create'),
    path('v1/supplier/<int:pk>', views.SupplierUpdateView.as_view(), name='supplier_edit'),
    path('v1/supplier/list', views.SupplierFilterApi.as_view(), name='supplier_list'),

    path('v1/lookups/transport-modes/', views.TransportModeListApi.as_view(), name='transport_mode_list'),
    path('v1/lookups/shipment-types/', views.ShipmentTypeListApi.as_view(), name='shipment_type_list'),
    path('v1/lookups/equipment-types/', views.EquipmentTypeListApi.as_view(), name='equipment_type_list'),
    path('v1/lookups/company-types/', views.CompanyTypeListApi.as_view(), name='company_type_list'),

    path("v1/user_customers/", views.UserCompanyCustomerListView.as_view(), name="user-company-customers"),
    path("customer/<int:customer_id>/users/", views.CustomerCompanyUserListView.as_view(), name="customer-company-users")

]