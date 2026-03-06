"""
SNS Service - publishes booking notifications via AWS SNS.
Falls back to console printing in local mock mode.
"""
import boto3
from config import Config


def _get_sns_client():
    if Config.USE_LOCAL_MOCK:
        return None
    return boto3.client(
        'sns',
        region_name=Config.AWS_REGION,
        aws_access_key_id=Config.AWS_ACCESS_KEY_ID,
        aws_secret_access_key=Config.AWS_SECRET_ACCESS_KEY,
    )


def _build_booking_message(booking: dict, action: str = 'confirmed') -> tuple[str, str]:
    """Returns (subject, message_body) for an SNS notification."""
    action_str = action.upper()
    subject = f"TravelGo Booking {action_str} - {booking.get('booking_id', 'N/A')}"

    travel_type = booking.get('type', 'N/A').capitalize()
    source = booking.get('source', 'N/A')
    destination = booking.get('destination', 'N/A')
    date = booking.get('date', 'N/A')
    seat = booking.get('seat', booking.get('details', 'N/A'))
    price = booking.get('price', 'N/A')
    payment_ref = booking.get('payment_reference', 'N/A')

    body = f"""
Dear Traveller,

Your booking has been {action} successfully on TravelGo.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
 BOOKING DETAILS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  Booking ID      : {booking.get('booking_id', 'N/A')}
  Travel Type     : {travel_type}
  From            : {source}
  To              : {destination}
  Date            : {date}
  Seat / Room     : {seat}
  Total Price     : ₹{price}
  Payment Ref     : {payment_ref}
  Status          : {action.capitalize()}
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Thank you for choosing TravelGo. Have a safe journey!

──────────────────────────────
TravelGo Support Team
support@travelgo.com
""".strip()

    return subject, body


def publish_booking_notification(booking: dict, user_email: str, action: str = 'confirmed'):
    """
    Publish a booking event to SNS.
    If local mock, just print the notification to stdout.
    """
    subject, message = _build_booking_message(booking, action)

    if Config.USE_LOCAL_MOCK:
        print("\n" + "=" * 60)
        print(f"[SNS MOCK] TO: {user_email}")
        print(f"SUBJECT: {subject}")
        print(message)
        print("=" * 60 + "\n")
        return True

    try:
        client = _get_sns_client()
        # Subscribe the user's email to the topic (idempotent)
        client.subscribe(
            TopicArn=Config.SNS_TOPIC_ARN,
            Protocol='email',
            Endpoint=user_email,
        )

        # Also send to admin
        client.subscribe(
            TopicArn=Config.SNS_TOPIC_ARN,
            Protocol='email',
            Endpoint=Config.SNS_ADMIN_EMAIL,
        )

        client.publish(
            TopicArn=Config.SNS_TOPIC_ARN,
            Subject=subject,
            Message=message,
        )
        return True
    except Exception as e:
        print(f"[SNS ERROR] Failed to publish notification: {e}")
        return False


def create_sns_topic(topic_name: str = 'travelgo-notifications') -> str:
    """Create an SNS topic (if not in mock mode) and return the ARN."""
    if Config.USE_LOCAL_MOCK:
        return 'arn:aws:sns:us-east-1:000000000000:travelgo-notifications'

    client = _get_sns_client()
    resp = client.create_topic(Name=topic_name)
    return resp['TopicArn']
