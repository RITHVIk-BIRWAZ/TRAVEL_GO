"""
DynamoDB Service - handles all interactions with AWS DynamoDB.
Falls back to in-memory mock storage when USE_LOCAL_MOCK=True.
"""
import boto3
import uuid
from datetime import datetime
from config import Config


# ─── In-memory mock storage (local dev without AWS) ──────────────────────────
_MOCK_USERS = {}
_MOCK_BOOKINGS = {}


def _get_dynamodb():
    if Config.USE_LOCAL_MOCK:
        return None
    return boto3.resource(
        'dynamodb',
        region_name=Config.AWS_REGION,
        aws_access_key_id=Config.AWS_ACCESS_KEY_ID,
        aws_secret_access_key=Config.AWS_SECRET_ACCESS_KEY,
    )


# ─── Users ────────────────────────────────────────────────────────────────────

def create_user(email: str, name: str, hashed_password: str) -> bool:
    """Create a new user. Returns False if email already exists."""
    if Config.USE_LOCAL_MOCK:
        if email in _MOCK_USERS:
            return False
        _MOCK_USERS[email] = {
            'email': email,
            'name': name,
            'password': hashed_password,
            'logins': 0,
            'created_at': datetime.utcnow().isoformat(),
        }
        return True

    db = _get_dynamodb()
    table = db.Table(Config.USERS_TABLE)
    # Check for existing user
    resp = table.get_item(Key={'email': email})
    if 'Item' in resp:
        return False
    table.put_item(Item={
        'email': email,
        'name': name,
        'password': hashed_password,
        'logins': 0,
        'created_at': datetime.utcnow().isoformat(),
    })
    return True


def get_user(email: str) -> dict | None:
    """Retrieve a user by email."""
    if Config.USE_LOCAL_MOCK:
        return _MOCK_USERS.get(email)

    db = _get_dynamodb()
    table = db.Table(Config.USERS_TABLE)
    resp = table.get_item(Key={'email': email})
    return resp.get('Item')


def increment_login_count(email: str):
    if Config.USE_LOCAL_MOCK:
        if email in _MOCK_USERS:
            _MOCK_USERS[email]['logins'] = _MOCK_USERS[email].get('logins', 0) + 1
        return

    db = _get_dynamodb()
    table = db.Table(Config.USERS_TABLE)
    table.update_item(
        Key={'email': email},
        UpdateExpression='SET logins = logins + :val',
        ExpressionAttributeValues={':val': 1},
    )


# ─── Bookings ─────────────────────────────────────────────────────────────────

def create_booking(data: dict) -> str:
    """Store a booking. Returns the generated booking_id."""
    booking_id = 'BK-' + str(uuid.uuid4())[:8].upper()
    record = {
        'booking_id': booking_id,
        'created_at': datetime.utcnow().isoformat(),
        'status': 'confirmed',
        **data,
    }

    if Config.USE_LOCAL_MOCK:
        _MOCK_BOOKINGS[booking_id] = record
        return booking_id

    db = _get_dynamodb()
    table = db.Table(Config.BOOKINGS_TABLE)
    table.put_item(Item=record)
    return booking_id


def get_bookings_for_user(email: str) -> list:
    """Return all bookings for a given user email."""
    if Config.USE_LOCAL_MOCK:
        return sorted(
            [b for b in _MOCK_BOOKINGS.values() if b.get('email') == email],
            key=lambda x: x.get('created_at', ''),
            reverse=True,
        )

    db = _get_dynamodb()
    table = db.Table(Config.BOOKINGS_TABLE)
    resp = table.scan(
        FilterExpression='email = :email',
        ExpressionAttributeValues={':email': email},
    )
    items = resp.get('Items', [])
    return sorted(items, key=lambda x: x.get('created_at', ''), reverse=True)


def get_booking(booking_id: str) -> dict | None:
    """Retrieve a single booking by ID."""
    if Config.USE_LOCAL_MOCK:
        return _MOCK_BOOKINGS.get(booking_id)

    db = _get_dynamodb()
    table = db.Table(Config.BOOKINGS_TABLE)
    resp = table.get_item(Key={'booking_id': booking_id})
    return resp.get('Item')


def cancel_booking(booking_id: str) -> bool:
    """Mark a booking as cancelled. Returns True if successful."""
    if Config.USE_LOCAL_MOCK:
        if booking_id not in _MOCK_BOOKINGS:
            return False
        _MOCK_BOOKINGS[booking_id]['status'] = 'cancelled'
        return True

    db = _get_dynamodb()
    table = db.Table(Config.BOOKINGS_TABLE)
    resp = table.get_item(Key={'booking_id': booking_id})
    if 'Item' not in resp:
        return False
    table.update_item(
        Key={'booking_id': booking_id},
        UpdateExpression='SET #s = :status',
        ExpressionAttributeNames={'#s': 'status'},
        ExpressionAttributeValues={':status': 'cancelled'},
    )
    return True


def provision_tables():
    """Create DynamoDB tables if they don't exist (AWS mode only)."""
    if Config.USE_LOCAL_MOCK:
        print("Mock mode: skipping DynamoDB table provisioning.")
        return

    client = boto3.client(
        'dynamodb',
        region_name=Config.AWS_REGION,
        aws_access_key_id=Config.AWS_ACCESS_KEY_ID,
        aws_secret_access_key=Config.AWS_SECRET_ACCESS_KEY,
    )
    existing = [t['TableName'] for t in client.list_tables()['TableNames']]

    for table_name, key_name in [
        (Config.USERS_TABLE, 'email'),
        (Config.BOOKINGS_TABLE, 'booking_id'),
    ]:
        if table_name not in existing:
            client.create_table(
                TableName=table_name,
                KeySchema=[{'AttributeName': key_name, 'KeyType': 'HASH'}],
                AttributeDefinitions=[{'AttributeName': key_name, 'AttributeType': 'S'}],
                BillingMode='PAY_PER_REQUEST',
            )
            print(f"Created table: {table_name}")
        else:
            print(f"Table already exists: {table_name}")
