# TravelGo — AWS EC2 Deployment Guide

## Prerequisites
- AWS account with IAM privileges
- EC2 Ubuntu instance (t2.micro or above)
- Elastic IP (recommended)

---

## Step 1 — Launch EC2 Instance

1. Log in to AWS Console → EC2 → Launch Instance
2. Choose: **Ubuntu Server 22.04 LTS**
3. Instance type: **t2.micro** (free tier)
4. Security Group — open ports:
   - 22 (SSH)
   - 80 (HTTP)
   - 443 (HTTPS)
   - 5000 (Flask dev, optional)
5. Create/select key pair → Download `.pem` file
6. Launch

---

## Step 2 — Create IAM Role

1. IAM → Roles → Create Role → EC2
2. Attach these policies:
   - `AmazonDynamoDBFullAccess`
   - `AmazonSNSFullAccess`
   - `CloudWatchLogsFullAccess`
3. Name it `travelgo-ec2-role`
4. Attach role to your EC2 instance (Actions → Security → Modify IAM Role)

---

## Step 3 — Connect and Setup Server

```bash
# SSH into your instance
ssh -i your-key.pem ubuntu@<EC2-PUBLIC-IP>

# Update system
sudo apt update && sudo apt upgrade -y

# Install Python and tools
sudo apt install -y python3 python3-pip python3-venv nginx git

# Clone or upload your project
git clone https://github.com/yourusername/travelgo.git
# OR use scp: scp -r -i your-key.pem travelgo/ ubuntu@<EC2-IP>:/home/ubuntu/

cd travelgo

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
pip install gunicorn
```

---

## Step 4 — Configure Environment

```bash
cp .env.example .env
nano .env
```

Fill in:
```
AWS_REGION=us-east-1
AWS_ACCESS_KEY_ID=        # Leave blank if using IAM role
AWS_SECRET_ACCESS_KEY=    # Leave blank if using IAM role
SECRET_KEY=your-super-secret-production-key
SNS_TOPIC_ARN=arn:aws:sns:us-east-1:YOUR_ACCOUNT:travelgo-notifications
SNS_ADMIN_EMAIL=admin@yourdomain.com
USE_LOCAL_MOCK=False
DEBUG=False
```

---

## Step 5 — Provision DynamoDB Tables

```bash
source venv/bin/activate
python3 -c "from services.dynamodb_service import provision_tables; provision_tables()"
```

---

## Step 6 — Create SNS Topic

```bash
aws sns create-topic --name travelgo-notifications --region us-east-1
# Copy the TopicArn output into your .env
```

Or via AWS Console: SNS → Topics → Create Topic → Standard → Name: `travelgo-notifications`

---

## Step 7 — Run with Gunicorn

```bash
# Test manually
gunicorn -w 4 -b 0.0.0.0:5000 "app:create_app()"
```

Create a systemd service:
```bash
sudo nano /etc/systemd/system/travelgo.service
```

```ini
[Unit]
Description=TravelGo Flask App
After=network.target

[Service]
User=ubuntu
WorkingDirectory=/home/ubuntu/travelgo
Environment="PATH=/home/ubuntu/travelgo/venv/bin"
EnvironmentFile=/home/ubuntu/travelgo/.env
ExecStart=/home/ubuntu/travelgo/venv/bin/gunicorn -w 4 -b 127.0.0.1:5000 "app:create_app()"
Restart=always

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl daemon-reload
sudo systemctl enable travelgo
sudo systemctl start travelgo
sudo systemctl status travelgo
```

---

## Step 8 — Configure Nginx Reverse Proxy

```bash
sudo nano /etc/nginx/sites-available/travelgo
```

```nginx
server {
    listen 80;
    server_name YOUR_DOMAIN_OR_IP;

    location / {
        proxy_pass http://127.0.0.1:5000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    }

    location /static {
        alias /home/ubuntu/travelgo/static;
        expires 1d;
    }
}
```

```bash
sudo ln -s /etc/nginx/sites-available/travelgo /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl restart nginx
```

---

## Step 9 — HTTPS with Certbot (Optional)

```bash
sudo apt install certbot python3-certbot-nginx -y
sudo certbot --nginx -d yourdomain.com
```

---

## Step 10 — CloudWatch Monitoring

```bash
# Install CloudWatch agent
wget https://s3.amazonaws.com/amazoncloudwatch-agent/ubuntu/amd64/latest/amazon-cloudwatch-agent.deb
sudo dpkg -i amazon-cloudwatch-agent.deb

# Enable CloudWatch in Flask (add to app.py for production):
# import logging, watchtower
# logging.getLogger().addHandler(watchtower.CloudWatchLogHandler())
```

Enable via AWS Console: CloudWatch → Log Groups → `/travelgo/application`

---

## Verify Deployment

```bash
curl http://YOUR_EC2_IP/
# Should return HTML of the TravelGo homepage
```

Visit your EC2 public IP in browser to see the live site! 🎉
