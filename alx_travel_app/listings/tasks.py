from celery import shared_task
from django.core.mail import send_mail
from django.conf import settings

@shared_task
def send_booking_confirmation_email(user_email, booking_id, amount):
    """
    Send booking confirmation email after successful payment
    """
    subject = 'Booking Confirmation - ALX Travel'
    message = f'''
    Thank you for your booking!
    
    Booking Details:
    - Booking ID: {booking_id}
    - Amount Paid: {amount} ETB
    - Status: Confirmed
    
    Your booking has been confirmed. We look forward to hosting you!
    
    Best regards,
    ALX Travel Team
    '''
    
    send_mail(
        subject,
        message,
        settings.DEFAULT_FROM_EMAIL,
        [user_email],
        fail_silently=False,
    )
    
    return f"Confirmation email sent to {user_email}"

@shared_task
def send_payment_failed_email(user_email, booking_id):
    """
    Send payment failure notification email
    """
    subject = 'Payment Failed - ALX Travel'
    message = f'''
    Unfortunately, your payment for booking {booking_id} has failed.
    
    Please try again or contact support if the issue persists.
    
    Best regards,
    ALX Travel Team
    '''
    
    send_mail(
        subject,
        message,
        settings.DEFAULT_FROM_EMAIL,
        [user_email],
        fail_silently=False,
    )
    
    return f"Payment failure email sent to {user_email}"