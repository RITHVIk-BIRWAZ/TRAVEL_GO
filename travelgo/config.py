import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    # Flask
    SECRET_KEY = os.environ.get('SECRET_KEY', 'travelgo-secret-key-change-in-production')
    DEBUG = os.environ.get('DEBUG', 'True') == 'True'

    # AWS
    AWS_REGION = os.environ.get('AWS_REGION', 'us-east-1')
    AWS_ACCESS_KEY_ID = os.environ.get('AWS_ACCESS_KEY_ID', '')
    AWS_SECRET_ACCESS_KEY = os.environ.get('AWS_SECRET_ACCESS_KEY', '')

    # DynamoDB Table Names
    USERS_TABLE = 'travelgo-users'
    BOOKINGS_TABLE = 'travelgo-bookings'

    # SNS
    SNS_TOPIC_ARN = os.environ.get('SNS_TOPIC_ARN', '')
    SNS_ADMIN_EMAIL = os.environ.get('SNS_ADMIN_EMAIL', 'admin@travelgo.com')

    # Demo/Local mode (no real AWS needed)
    # Set USE_LOCAL_MOCK=True to run locally without AWS
    USE_LOCAL_MOCK = os.environ.get('USE_LOCAL_MOCK', 'True') == 'True'
