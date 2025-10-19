# ALX Travel App - Chapa Payment Integration

This project integrates Chapa payment gateway into a Django travel booking application.

## Features

- Booking management
- Chapa payment integration
- Payment status verification
- Email notifications
- Celery background tasks

## Setup

1. Clone the repository
2. Install dependencies: `pip install -r requirements.txt`
3. Set up environment variables (copy `.env.example` to `.env`)
4. Run migrations: `python manage.py migrate`
5. Start Celery worker: `celery -A alx_travel_app worker --loglevel=info`
6. Run the server: `python manage.py runserver`

## API Endpoints

- `POST /api/bookings/create/` - Create a new booking
- `POST /api/payments/initiate/<booking_id>/` - Initiate payment
- `POST /api/payments/verify/` - Verify payment (Chapa callback)
- `GET /api/payments/status/<booking_id>/` - Check payment status

## Testing with Chapa Sandbox

1. Get test API keys from https://developer.chapa.co/
2. Use test card details provided by Chapa
3. Test the complete payment flow

## Environment Variables

See `.env.example` for all required environment variables.