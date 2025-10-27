# Survey Automation System

A single-file Python application that automates survey invitations and reminders using **FastAPI**, **Celery**, and **Redis**.

## 🌟 Features

- **REST API** with FastAPI for managing surveys
- **Automated email invitations** when participants are added
- **Automatic reminder emails** after 24 hours for non-responders
- **Celery task queue** with Redis for async processing
- **Celery Beat** for scheduled reminder checks (every hour)
- **SQLite database** for storing participants and responses
- **Environment-based configuration** using `.env` file
- **HTML email templates** with professional styling
- **Comprehensive logging** for all operations

## 📋 Requirements

- Python 3.8+
- Redis server
- SMTP email credentials (Gmail recommended)

## 🚀 Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Install and Start Redis

**Windows (using Chocolatey):**
```bash
choco install redis-64
redis-server
```

**Linux/Mac:**
```bash
# Ubuntu/Debian
sudo apt-get install redis-server
redis-server

# macOS
brew install redis
redis-server
```

### 3. Configure Environment Variables

Copy `.env.example` to `.env` and fill in your credentials:

```bash
cp .env.example .env
```

Edit `.env`:
```env
EMAIL_ADDRESS=your-email@gmail.com
EMAIL_PASSWORD=your-app-password
SMTP_SERVER=smtp.gmail.com
SMTP_PORT=587
BASE_URL=http://localhost:8000
REDIS_URL=redis://localhost:6379/0
```

**For Gmail:** Generate an App Password at https://myaccount.google.com/apppasswords

### 4. Run the Application

You need **3 separate terminals**:

**Terminal 1 - Celery Worker:**
```bash
celery -A survey_app.celery_app worker --loglevel=info
```

**Terminal 2 - Celery Beat (Scheduler):**
```bash
celery -A survey_app.celery_app beat --loglevel=info
```

**Terminal 3 - FastAPI Server:**
```bash
python survey_app.py
```

## 📡 API Endpoints

### Base URL: `http://localhost:8000`

Interactive API documentation available at: `http://localhost:8000/docs`

### 1. Add Participant and Send Invitation

**POST** `/participants/`

```bash
curl -X POST "http://localhost:8000/participants/" \
  -H "Content-Type: application/json" \
  -d '{
    "email": "user@example.com",
    "name": "John Doe"
  }'
```

**Response:**
```json
{
  "email": "user@example.com",
  "name": "John Doe",
  "token": "abc123...",
  "invited_at": "2024-01-15T10:30:00",
  "has_responded": false,
  "reminder_sent": false
}
```

### 2. Get Survey Form

**GET** `/survey/{token}`

```bash
curl "http://localhost:8000/survey/abc123..."
```

**Response:**
```json
{
  "message": "Welcome John Doe!",
  "email": "user@example.com",
  "token": "abc123...",
  "already_responded": false,
  "survey_question": "Please share your feedback with us:",
  "instructions": "Submit your response using POST /survey/{token} with response_text"
}
```

### 3. Submit Survey Response

**POST** `/survey/{token}`

```bash
curl -X POST "http://localhost:8000/survey/abc123..." \
  -H "Content-Type: application/json" \
  -d '{
    "response_text": "Great survey! Very helpful."
  }'
```

**Response:**
```json
{
  "email": "user@example.com",
  "token": "abc123...",
  "response_text": "Great survey! Very helpful.",
  "submitted_at": "2024-01-15T11:00:00"
}
```

### 4. View All Responses

**GET** `/responses/`

```bash
curl "http://localhost:8000/responses/"
```

**Response:**
```json
[
  {
    "email": "user@example.com",
    "token": "abc123...",
    "response_text": "Great survey!",
    "submitted_at": "2024-01-15T11:00:00"
  }
]
```

### 5. Get System Status

**GET** `/status/`

```bash
curl "http://localhost:8000/status/"
```

**Response:**
```json
{
  "total_participants": 10,
  "total_responded": 6,
  "total_pending": 4,
  "reminders_sent": 2,
  "response_rate": 60.0
}
```

## ⚙️ How It Works

### Email Flow

1. **Invitation Email**: Sent immediately when a participant is added via `/participants/` endpoint
2. **Reminder Email**: Automatically sent after 24 hours if participant hasn't responded
   - Celery Beat checks every hour for participants needing reminders
   - Only one reminder is sent per participant

### Database Schema

**Participants Table:**
- `email` (primary key)
- `name`
- `token` (unique survey link)
- `invited_at`
- `responded_at`
- `has_responded`
- `reminder_sent`

**Survey Responses Table:**
- `email` (primary key)
- `token`
- `response_text`
- `submitted_at`

## 🎨 Email Templates

Both invitation and reminder emails include:
- Professional HTML styling
- Clickable button with survey link
- Plain text fallback link
- Unique token reference

## 🔧 Configuration Options

All configuration is managed through the `.env` file:

| Variable | Description | Default |
|----------|-------------|---------|
| `EMAIL_ADDRESS` | Sender email address | Required |
| `EMAIL_PASSWORD` | Email password/app password | Required |
| `SMTP_SERVER` | SMTP server hostname | smtp.gmail.com |
| `SMTP_PORT` | SMTP server port | 587 |
| `BASE_URL` | Base URL for survey links | http://localhost:8000 |
| `REDIS_URL` | Redis connection URL | redis://localhost:6379/0 |

## 📊 Monitoring

The application provides extensive logging:

- ✉️ Email sent notifications
- ⏰ Reminder trigger events
- ✅ Successful operations
- ❌ Error messages with details
- 📧 Invitation email sends
- 🔍 Reminder checks

## 🐛 Troubleshooting

### Redis Connection Error
```
Error: Error connecting to Redis
```
**Solution:** Make sure Redis is running with `redis-server`

### Email Not Sending
```
❌ Email not configured
```
**Solution:** Check your `.env` file has valid `EMAIL_ADDRESS` and `EMAIL_PASSWORD`

### Gmail App Password
If using Gmail, you need to:
1. Enable 2-Factor Authentication
2. Generate an App Password at https://myaccount.google.com/apppasswords
3. Use the App Password (not your regular password) in `.env`

### Celery Worker Not Running
```
Error: Task not registered
```
**Solution:** Make sure Celery worker is running before starting the FastAPI app

## 📁 Project Structure

```
Automate/
├── survey_app.py          # Main application (single file)
├── requirements.txt       # Python dependencies
├── .env.example          # Environment variables template
├── .env                  # Your actual config (create this)
├── README.md             # This file
└── survey_app.db         # SQLite database (created automatically)
```

## 🔐 Security Notes

- Never commit `.env` file to version control
- Use App Passwords instead of real passwords
- Tokens are generated using `secrets.token_urlsafe(32)` for security
- SMTP connection uses TLS encryption

## 🚀 Production Deployment

For production use:

1. Use PostgreSQL instead of SQLite
2. Use environment variables from hosting platform
3. Configure proper email service (SendGrid, AWS SES, etc.)
4. Use supervisor or systemd to manage Celery processes
5. Set up proper monitoring and error tracking
6. Use nginx as reverse proxy
7. Enable HTTPS

## 📝 License

MIT License - Feel free to use this for your projects!

## 🤝 Contributing

This is a single-file application for simplicity. Feel free to extend it for your needs!

## 📞 Support

If you encounter any issues:
1. Check Redis is running
2. Verify `.env` configuration
3. Check logs in all 3 terminals
4. Ensure all dependencies are installed

---

**Built with ❤️ using FastAPI, Celery, and Redis**
