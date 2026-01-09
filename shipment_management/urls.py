from django.urls import path
from .views import  ShipmentCreateAPI, ShipmentDetailsAPI, ShipmentFilterApi

urlpatterns = [
    # path('api/cargo-optimization/', CargoOptimizationAPI.as_view(), name='cargo-optimization'),
    path('v1/list',ShipmentFilterApi.as_view(), name='shipment_list'),
    path('v1', ShipmentCreateAPI.as_view(), name='shipment_create'),
    path('v1/<int:pk>', ShipmentDetailsAPI.as_view(), name= 'shipment_details')
]
