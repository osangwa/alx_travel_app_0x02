from django.urls import path
from . import views

urlpatterns = [
    # Booking endpoints
    path('bookings/create/', views.create_booking, name='create_booking'),
    
    # Payment endpoints
    path('payments/initiate/<uuid:booking_id>/', views.initiate_payment, name='initiate_payment'),
    path('payments/verify/', views.verify_payment, name='verify_payment'),
    path('payments/status/<uuid:booking_id>/', views.payment_status, name='payment_status'),
]