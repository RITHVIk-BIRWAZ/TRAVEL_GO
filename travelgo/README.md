# TravelGo 🚀✈️

**A full-stack cloud-based travel booking platform built with Flask + AWS**

---

## Quick Start (Local)

```bash
cd travelgo
pip install -r requirements.txt
cp .env.example .env
python app.py
```

Visit `http://localhost:5000` — runs in mock mode (no AWS credentials needed).

---

## First Time Login

> ⚠️ **There are no pre-set accounts.** The app uses in-memory storage that resets on every restart — you must register a new account each time.

### Step 1 — Register
Go to **http://localhost:5000/auth/register** and fill in:

| Field | Example |
|-------|---------|
| Full Name | `Rithvik` |
| Email | `test@gmail.com` |
| Password | `test123` |
| Confirm Password | `test123` |

### Step 2 — Login
Go to **http://localhost:5000/auth/login** and use the same email + password you just registered with.

### Persistent Data (AWS)
To make accounts and bookings persist across restarts, switch to real DynamoDB:
1. Set `USE_LOCAL_MOCK=False` in `.env`
2. Add your AWS credentials to `.env`
3. See [AWS Setup](#aws-setup) below

---

## Features

| Feature | Details |
|---------|---------|
| 🔐 Auth | Register, login, logout with Werkzeug password hashing |
| 🚌 Bus | Search & book buses with seat selection |
| 🚆 Train | Search & book trains with seat selection |
| ✈️ Flight | Search & book flights with seat selection |
| 🏨 Hotel | Browse hotels filtered by city, category & budget |
| 📧 Notifications | AWS SNS email alerts on booking/cancellation |
| 📊 Dashboard | View all bookings, cancel bookings |
| ☁️ AWS | DynamoDB, SNS, EC2, IAM, CloudWatch integration |

---

## Project Structure

```
travelgo/
├── app.py                    # Flask entry point
├── config.py                 # Configuration
├── requirements.txt
├── .env.example
├── services/
│   ├── dynamodb_service.py   # DynamoDB + local mock
│   ├── sns_service.py        # SNS notifications
│   └── auth_service.py       # Session & password utils
├── routes/
│   ├── auth_routes.py        # /auth/*
│   ├── booking_routes.py     # /search, /book/*
│   └── dashboard_routes.py   # /dashboard, /cancel_booking
├── templates/                # Jinja2 HTML templates
└── static/css/style.css      # Full design system
```

---

## AWS Setup

See [deployment_guide.md](deployment_guide.md) for full EC2 deployment steps.

To switch from mock to real AWS:

1. Set credentials in `.env`
2. Set `USE_LOCAL_MOCK=False`
3. Run `python -c "from services.dynamodb_service import provision_tables; provision_tables()"` to create DynamoDB tables
4. Create SNS topic and set `SNS_TOPIC_ARN` in `.env`

---

## Tech Stack

- **Backend**: Flask (Python)
- **Database**: AWS DynamoDB (in-memory mock for local dev)
- **Notifications**: AWS SNS
- **Hosting**: AWS EC2
- **Monitoring**: AWS CloudWatch
- **Auth**: Werkzeug (password hashing) + Flask sessions
