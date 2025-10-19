import os
import requests
import json
from django.conf import settings
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response
from django.views.decorators.csrf import csrf_exempt
from django.core.mail import send_mail
from .models import Booking, Payment, Listing
from .serializers import BookingSerializer, PaymentSerializer
from .tasks import send_booking_confirmation_email

# Chapa API configuration
CHAPA_SECRET_KEY = os.getenv('CHAPA_SECRET_KEY', 'your-chapa-secret-key-here')
CHAPA_BASE_URL = 'https://api.chapa.co/v1'
CHAPA_INITIATE_URL = f'{CHAPA_BASE_URL}/transaction/initialize'
CHAPA_VERIFY_URL = f'{CHAPA_BASE_URL}/transaction/verify/'

@api_view(['POST'])
def initiate_payment(request, booking_id):
    """
    Initiate payment with Chapa API for a booking
    """
    try:
        booking = get_object_or_404(Booking, id=booking_id)
        
        # Check if payment already exists
        if hasattr(booking, 'payment'):
            return Response({
                'error': 'Payment already initiated for this booking'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Prepare payload for Chapa API
        payload = {
            'amount': str(booking.total_price),
            'currency': 'ETB',
            'email': booking.user.email,
            'first_name': booking.user.first_name or 'Customer',
            'last_name': booking.user.last_name or 'User',
            'phone_number': '0912345678',  # You might want to store this in user profile
            'tx_ref': str(booking.id),
            'callback_url': f"{settings.BASE_URL}/api/payments/verify/",
            'return_url': f"{settings.BASE_URL}/bookings/{booking.id}/success/",
            'customization': {
                'title': 'ALX Travel Booking',
                'description': f'Payment for booking {booking.id}'
            }
        }
        
        # Headers for Chapa API
        headers = {
            'Authorization': f'Bearer {CHAPA_SECRET_KEY}',
            'Content-Type': 'application/json'
        }
        
        # Make request to Chapa API
        response = requests.post(CHAPA_INITIATE_URL, json=payload, headers=headers)
        
        if response.status_code == 200:
            data = response.json()
            
            # Create payment record
            payment = Payment.objects.create(
                booking=booking,
                amount=booking.total_price,
                chapa_transaction_id=data.get('data', {}).get('reference'),
                checkout_url=data.get('data', {}).get('checkout_url'),
                status='pending'
            )
            
            return Response({
                'message': 'Payment initiated successfully',
                'checkout_url': data.get('data', {}).get('checkout_url'),
                'payment_id': str(payment.id),
                'booking_id': str(booking.id)
            }, status=status.HTTP_200_OK)
        else:
            return Response({
                'error': 'Failed to initiate payment',
                'details': response.json()
            }, status=status.HTTP_400_BAD_REQUEST)
            
    except Exception as e:
        return Response({
            'error': f'Payment initiation failed: {str(e)}'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

@api_view(['POST'])
@csrf_exempt
def verify_payment(request):
    """
    Verify payment status with Chapa API (callback from Chapa)
    """
    try:
        transaction_id = request.data.get('trx_ref')
        
        if not transaction_id:
            return Response({
                'error': 'Transaction reference is required'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Verify payment with Chapa API
        headers = {
            'Authorization': f'Bearer {CHAPA_SECRET_KEY}'
        }
        
        verify_url = f"{CHAPA_VERIFY_URL}{transaction_id}"
        response = requests.get(verify_url, headers=headers)
        
        if response.status_code == 200:
            data = response.json()
            payment_status = data.get('data', {}).get('status')
            
            # Find payment by booking ID (since tx_ref is booking ID)
            try:
                booking = Booking.objects.get(id=transaction_id)
                payment = Payment.objects.get(booking=booking)
                
                if payment_status == 'success':
                    # Update payment status
                    payment.status = 'completed'
                    payment.chapa_transaction_id = data.get('data', {}).get('id')
                    payment.payment_method = data.get('data', {}).get('payment_method')
                    payment.save()
                    
                    # Update booking status
                    booking.status = 'confirmed'
                    booking.save()
                    
                    # Send confirmation email asynchronously
                    send_booking_confirmation_email.delay(
                        booking.user.email,
                        str(booking.id),
                        str(payment.amount)
                    )
                    
                    return Response({
                        'message': 'Payment verified successfully',
                        'status': 'completed',
                        'booking_id': str(booking.id),
                        'payment_id': str(payment.id)
                    }, status=status.HTTP_200_OK)
                    
                else:
                    # Payment failed
                    payment.status = 'failed'
                    payment.save()
                    
                    booking.status = 'cancelled'
                    booking.save()
                    
                    return Response({
                        'message': 'Payment failed',
                        'status': 'failed',
                        'booking_id': str(booking.id)
                    }, status=status.HTTP_200_OK)
                    
            except (Booking.DoesNotExist, Payment.DoesNotExist):
                return Response({
                    'error': 'Booking or payment not found'
                }, status=status.HTTP_404_NOT_FOUND)
        else:
            return Response({
                'error': 'Failed to verify payment',
                'details': response.json()
            }, status=status.HTTP_400_BAD_REQUEST)
            
    except Exception as e:
        return Response({
            'error': f'Payment verification failed: {str(e)}'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

@api_view(['GET'])
def payment_status(request, booking_id):
    """
    Check payment status for a booking
    """
    try:
        booking = get_object_or_404(Booking, id=booking_id)
        
        if hasattr(booking, 'payment'):
            payment = booking.payment
            serializer = PaymentSerializer(payment)
            return Response(serializer.data, status=status.HTTP_200_OK)
        else:
            return Response({
                'error': 'No payment found for this booking'
            }, status=status.HTTP_404_NOT_FOUND)
            
    except Exception as e:
        return Response({
            'error': f'Failed to get payment status: {str(e)}'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

@api_view(['POST'])
def create_booking(request):
    """
    Create a new booking and initiate payment
    """
    try:
        serializer = BookingSerializer(data=request.data)
        if serializer.is_valid():
            booking = serializer.save()
            
            # Return booking details with payment initiation endpoint
            return Response({
                'message': 'Booking created successfully',
                'booking_id': str(booking.id),
                'total_price': str(booking.total_price),
                'next_step': f'Initiate payment at /api/payments/initiate/{booking.id}/'
            }, status=status.HTTP_201_CREATED)
        else:
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
            
    except Exception as e:
        return Response({
            'error': f'Booking creation failed: {str(e)}'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)