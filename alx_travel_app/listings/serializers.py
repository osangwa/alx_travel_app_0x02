from rest_framework import serializers
from .models import Booking, Payment, Listing

class ListingSerializer(serializers.ModelSerializer):
    class Meta:
        model = Listing
        fields = '__all__'

class BookingSerializer(serializers.ModelSerializer):
    listing_title = serializers.CharField(source='listing.title', read_only=True)
    user_email = serializers.CharField(source='user.email', read_only=True)
    
    class Meta:
        model = Booking
        fields = [
            'id', 'user', 'listing', 'listing_title', 'user_email',
            'check_in', 'check_out', 'guests', 'total_price', 'status',
            'created_at'
        ]
        read_only_fields = ['id', 'user', 'status', 'created_at']

class PaymentSerializer(serializers.ModelSerializer):
    booking_id = serializers.UUIDField(source='booking.id', read_only=True)
    user_email = serializers.CharField(source='booking.user.email', read_only=True)
    
    class Meta:
        model = Payment
        fields = [
            'id', 'booking_id', 'user_email', 'amount', 'status',
            'chapa_transaction_id', 'checkout_url', 'payment_method',
            'currency', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']