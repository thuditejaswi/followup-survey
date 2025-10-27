"""
Complete Survey Automation System with Form Responses & Automatic Reminders
Responses stored in database - No email notifications
"""

import os
import uuid
import smtplib
import asyncio
from datetime import datetime, timedelta
from typing import List, Optional, Dict
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request, Form, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse
from pydantic import BaseModel, EmailStr, Field
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

# Load environment variables
load_dotenv()

app = FastAPI(
    title="Survey Automation System",
    description="Automated survey emails with form responses and automatic reminders",
    version="5.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ==================== Configuration ====================
class Config:
    EMAIL_ADDRESS = os.getenv("EMAIL_ADDRESS", "your-email@gmail.com")
    EMAIL_PASSWORD = os.getenv("EMAIL_PASSWORD", "your-app-password")
    SMTP_SERVER = os.getenv("SMTP_SERVER", "smtp.gmail.com")
    SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
    # Reminder settings
    REMINDER_INTERVAL_HOURS = 0.033  # Send reminder after 24 hours
    MAX_REMINDERS = 3  # Maximum number of reminders to send

config = Config()

# ==================== Data Models ====================
class Participant(BaseModel):
    email: EmailStr
    name: str = Field(..., min_length=1)
    department: Optional[str] = None

class SurveyCreate(BaseModel):
    title: str
    questions: List[str]
    participants: List[Participant]
    reminder_enabled: bool = True

class ManualResponse(BaseModel):
    survey_id: str
    participant_email: str
    answers: List[str]

# ==================== Storage ====================
surveys_db = {}
participants_db = {}
responses_db = {}
reminders_db = {}  # Track reminders sent

# ==================== Email Service ====================
class EmailService:
    @staticmethod
    def send_email(to_email: str, subject: str, html_content: str) -> bool:
        """Send email via SMTP"""
        try:
            # Demo mode if no email config
            if not config.EMAIL_ADDRESS or config.EMAIL_ADDRESS == "your-email@gmail.com":
                print(f"📧 [DEMO] Email to: {to_email}")
                print(f"📧 [DEMO] Subject: {subject}")
                print("---")
                return True
            
            # Real email sending
            msg = MIMEMultipart("alternative")
            msg["From"] = config.EMAIL_ADDRESS
            msg["To"] = to_email
            msg["Subject"] = subject
            msg.attach(MIMEText(html_content, "html"))
            
            with smtplib.SMTP(config.SMTP_SERVER, config.SMTP_PORT) as server:
                server.starttls()
                server.login(config.EMAIL_ADDRESS, config.EMAIL_PASSWORD)
                server.send_message(msg)
            
            print(f"✅ Email sent to: {to_email}")
            return True
            
        except Exception as e:
            print(f"❌ Email failed for {to_email}: {str(e)}")
            return False

# ==================== Email Templates ====================
class EmailTemplates:
    @staticmethod
    def create_survey_email(name: str, survey_title: str, questions: List[str], survey_id: str, participant_email: str) -> tuple[str, str]:
        """Create initial survey invitation email"""
        
        form_url = f"http://localhost:8000/surveys/{survey_id}/respond-form/{participant_email}"
        
        questions_html = ""
        for i, question in enumerate(questions, 1):
            questions_html += f"""
            <div style="margin: 10px 0; padding: 12px; background: #f8f9fa; border-radius: 6px;">
                <strong>Q{i}:</strong> {question}
            </div>
            """
        
        subject = f"📋 Survey: {survey_title}"
        
        html = f"""
        <html>
        <head>
            <meta charset="UTF-8">
            <style>
                body {{
                    font-family: Arial, sans-serif;
                    line-height: 1.6;
                    color: #333;
                    max-width: 600px;
                    margin: 0 auto;
                    padding: 20px;
                }}
                .container {{
                    background: white;
                    border-radius: 10px;
                    overflow: hidden;
                    box-shadow: 0 4px 6px rgba(0,0,0,0.1);
                }}
                .header {{
                    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                    color: white;
                    padding: 30px;
                    text-align: center;
                }}
                .content {{
                    padding: 30px;
                }}
                .button {{
                    display: inline-block;
                    background: #4CAF50;
                    color: white;
                    padding: 14px 28px;
                    text-decoration: none;
                    border-radius: 5px;
                    font-weight: bold;
                    margin: 20px 0;
                }}
                .footer {{
                    background: #f8f9fa;
                    padding: 20px;
                    text-align: center;
                    color: #666;
                    font-size: 12px;
                    border-top: 1px solid #e9ecef;
                }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="header">
                    <h1 style="margin: 0; font-size: 24px;">📋 Survey Invitation</h1>
                    <p style="margin: 10px 0 0 0; opacity: 0.9;">We value your feedback!</p>
                </div>
                
                <div class="content">
                    <h2 style="color: #2c5530; margin-bottom: 5px;">Hello {name}!</h2>
                    <p style="color: #666; margin-bottom: 25px;">
                        You've been invited to participate in our survey. Your feedback is incredibly valuable to us.
                    </p>
                    
                    <div style="background: #e8f5e8; padding: 15px; border-radius: 8px; margin: 20px 0;">
                        <h3 style="margin: 0; color: #2c5530;">{survey_title}</h3>
                    </div>
                    
                    <div style="margin: 25px 0;">
                        <h3 style="color: #2c5530; border-bottom: 2px solid #4CAF50; padding-bottom: 10px;">
                            Survey Questions:
                        </h3>
                        {questions_html}
                    </div>
                    
                    <div style="text-align: center; margin: 30px 0;">
                        <a href="{form_url}" 
                           class="button">
                           📝 Fill Response Form
                        </a>
                    </div>
                    
                    <div style="background: #fff3cd; padding: 15px; border-radius: 5px; border-left: 4px solid #ffc107;">
                        <p style="margin: 0; color: #856404; font-size: 14px;">
                            <strong>Note:</strong> Click the button above to fill out the response form. Your answers will be automatically recorded.
                        </p>
                    </div>
                </div>
                
                <div class="footer">
                    <p style="margin: 0;">
                        Survey ID: <strong>{survey_id}</strong><br>
                        Sent on: {datetime.now().strftime("%B %d, %Y at %I:%M %p")}
                    </p>
                </div>
            </div>
        </body>
        </html>
        """
        
        return subject, html

    @staticmethod
    def create_reminder_email(name: str, survey_title: str, questions: List[str], survey_id: str, participant_email: str, reminder_count: int) -> tuple[str, str]:
        """Create reminder email for non-responders"""
        
        form_url = f"http://localhost:8000/surveys/{survey_id}/respond-form/{participant_email}"
        
        questions_html = ""
        for i, question in enumerate(questions, 1):
            questions_html += f"""
            <div style="margin: 8px 0; padding: 10px; background: #f8f9fa; border-radius: 5px;">
                <strong>Q{i}:</strong> {question}
            </div>
            """
        
        subject = f"⏰ Reminder {reminder_count}: Please complete the survey - {survey_title}"
        
        html = f"""
        <html>
        <head>
            <meta charset="UTF-8">
            <style>
                body {{
                    font-family: Arial, sans-serif;
                    line-height: 1.6;
                    color: #333;
                    max-width: 600px;
                    margin: 0 auto;
                    padding: 20px;
                }}
                .container {{
                    background: white;
                    border-radius: 10px;
                    overflow: hidden;
                    box-shadow: 0 4px 6px rgba(0,0,0,0.1);
                }}
                .header {{
                    background: linear-gradient(135deg, #ff9800 0%, #ff5722 100%);
                    color: white;
                    padding: 25px;
                    text-align: center;
                }}
                .content {{
                    padding: 25px;
                }}
                .button {{
                    display: inline-block;
                    background: #ff9800;
                    color: white;
                    padding: 12px 24px;
                    text-decoration: none;
                    border-radius: 5px;
                    font-weight: bold;
                    margin: 15px 0;
                }}
                .urgent {{
                    background: #fff3cd;
                    border-left: 4px solid #ffc107;
                    padding: 15px;
                    margin: 15px 0;
                    border-radius: 5px;
                }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="header">
                    <h1 style="margin: 0; font-size: 22px;">⏰ Friendly Reminder</h1>
                    <p style="margin: 10px 0 0 0; opacity: 0.9;">Reminder #{reminder_count}</p>
                </div>
                
                <div class="content">
                    <h2 style="color: #d35400; margin-bottom: 5px;">Hello {name}!</h2>
                    
                    <div class="urgent">
                        <p style="margin: 0; color: #856404;">
                            <strong>This is a friendly reminder</strong> that we haven't received your response yet. 
                            Your feedback is very important to us!
                        </p>
                    </div>
                    
                    <div style="background: #fff8e1; padding: 15px; border-radius: 8px; margin: 15px 0;">
                        <h3 style="margin: 0; color: #d35400;">{survey_title}</h3>
                    </div>
                    
                    <div style="margin: 20px 0;">
                        <h4 style="color: #d35400; margin-bottom: 10px;">Survey Questions:</h4>
                        {questions_html}
                    </div>
                    
                    <div style="text-align: center; margin: 25px 0;">
                        <a href="{form_url}" 
                           class="button">
                           📝 Complete Survey Now
                        </a>
                    </div>
                    
                    <div style="background: #f8f9fa; padding: 12px; border-radius: 5px; text-align: center;">
                        <p style="margin: 0; font-size: 12px; color: #666;">
                            Survey ID: {survey_id} • Reminder #{reminder_count}
                        </p>
                    </div>
                </div>
            </div>
        </body>
        </html>
        """
        
        return subject, html

# ==================== Response Tracker ====================
class ResponseTracker:
    @staticmethod
    def record_response(survey_id: str, participant_email: str, answers: List[str]):
        """Record survey response"""
        response_key = f"{survey_id}:{participant_email}"
        responses_db[response_key] = {
            "survey_id": survey_id,
            "participant_email": participant_email,
            "answers": answers,
            "responded_at": datetime.now().isoformat()
        }
        print(f"✅ Response recorded for {participant_email}")
    
    @staticmethod
    def check_response(survey_id: str, participant_email: str) -> bool:
        """Check if participant has responded"""
        response_key = f"{survey_id}:{participant_email}"
        return response_key in responses_db
    
    @staticmethod
    def get_survey_responses(survey_id: str) -> List[Dict]:
        """Get all responses for a survey"""
        survey_responses = []
        for key, response in responses_db.items():
            if key.startswith(f"{survey_id}:"):
                survey_responses.append(response)
        return survey_responses

# ==================== Reminder System ====================
class ReminderSystem:
    @staticmethod
    async def check_and_send_reminders():
        """Check for non-responders and send reminders"""
        print("🔔 Checking for reminders...")
        
        for survey_id, survey in surveys_db.items():
            if not survey.get("reminder_enabled", True):
                continue
                
            for participant in survey["participants"]:
                participant_email = participant["email"]
                participant_key = f"{survey_id}:{participant_email}"
                
                # Skip if already responded
                if ResponseTracker.check_response(survey_id, participant_email):
                    continue
                
                # Check reminder count and timing
                reminder_key = f"{survey_id}:{participant_email}:reminders"
                reminder_data = reminders_db.get(reminder_key, {
                    "count": 0,
                    "last_sent": None
                })
                
                # Check if enough time has passed since last reminder
                should_send_reminder = False
                if reminder_data["last_sent"] is None:
                    # First reminder - check if invitation was sent more than 24 hours ago
                    invited_at = datetime.fromisoformat(participants_db[participant_key]["invited_at"])
                    if datetime.now() - invited_at > timedelta(hours=config.REMINDER_INTERVAL_HOURS):
                        should_send_reminder = True
                else:
                    # Subsequent reminders - check interval
                    last_sent = datetime.fromisoformat(reminder_data["last_sent"])
                    if datetime.now() - last_sent > timedelta(hours=config.REMINDER_INTERVAL_HOURS):
                        should_send_reminder = True
                
                # Check max reminders limit
                if reminder_data["count"] >= config.MAX_REMINDERS:
                    continue
                
                if should_send_reminder:
                    await ReminderSystem.send_reminder(survey_id, participant_email, reminder_data["count"] + 1)
    
    @staticmethod
    async def send_reminder(survey_id: str, participant_email: str, reminder_count: int):
        """Send reminder email to non-responder"""
        try:
            survey = surveys_db[survey_id]
            participant_key = f"{survey_id}:{participant_email}"
            participant = participants_db[participant_key]
            
            subject, html = EmailTemplates.create_reminder_email(
                participant["name"],
                survey["title"],
                survey["questions"],
                survey_id,
                participant_email,
                reminder_count
            )
            
            if EmailService.send_email(participant_email, subject, html):
                # Update reminder tracking
                reminder_key = f"{survey_id}:{participant_email}:reminders"
                reminders_db[reminder_key] = {
                    "count": reminder_count,
                    "last_sent": datetime.now().isoformat(),
                    "sent_at": datetime.now().isoformat()
                }
                
                print(f"🔔 Sent reminder #{reminder_count} to {participant_email}")
            
        except Exception as e:
            print(f"❌ Failed to send reminder to {participant_email}: {e}")

# ==================== Background Task ====================
async def reminder_background_task():
    """Background task to check for reminders every hour"""
    while True:
        await ReminderSystem.check_and_send_reminders()
        await asyncio.sleep(120)  # Check every hour

@app.on_event("startup")
async def startup_event():
    """Start background tasks on startup"""
    asyncio.create_task(reminder_background_task())
    print("✅ Reminder system started - checking every hour")

# ==================== API Routes ====================
@app.post("/surveys/create")
async def create_survey(survey: SurveyCreate, background_tasks: BackgroundTasks):
    """Create survey and send invitations with form links"""
    try:
        survey_id = f"survey_{uuid.uuid4().hex[:8]}"
        
        print(f"🎯 Creating survey: {survey.title}")
        print(f"👥 Participants: {len(survey.participants)}")
        print(f"🔔 Reminders: {'Enabled' if survey.reminder_enabled else 'Disabled'}")
        
        # Store survey data
        surveys_db[survey_id] = {
            "title": survey.title,
            "questions": survey.questions,
            "participants": [p.dict() for p in survey.participants],
            "created_at": datetime.now().isoformat(),
            "reminder_enabled": survey.reminder_enabled
        }
        
        # Send emails with form links
        sent_count = 0
        for participant in survey.participants:
            subject, html = EmailTemplates.create_survey_email(
                participant.name,
                survey.title,
                survey.questions,
                survey_id,
                participant.email
            )
            
            if EmailService.send_email(participant.email, subject, html):
                sent_count += 1
            
            # Store participant for tracking
            participant_key = f"{survey_id}:{participant.email}"
            participants_db[participant_key] = {
                "survey_id": survey_id,
                "email": participant.email,
                "name": participant.name,
                "department": participant.department,
                "invited_at": datetime.now().isoformat(),
                "has_responded": False
            }
        
        return {
            "message": "Survey created and invitations sent!",
            "survey_id": survey_id,
            "participants_count": len(survey.participants),
            "emails_sent": sent_count,
            "reminders_enabled": survey.reminder_enabled,
            "note": "Automatic reminders will be sent every 24 hours to non-responders"
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error: {str(e)}")

@app.get("/surveys/{survey_id}/respond-form/{participant_email}")
async def response_form(survey_id: str, participant_email: str):
    """Show response form for participants - FIXED ENDPOINT"""
    if survey_id not in surveys_db:
        return HTMLResponse("<h1>Survey not found</h1>")
    
    survey = surveys_db[survey_id]
    
    # Check if participant exists
    participant_key = f"{survey_id}:{participant_email}"
    if participant_key not in participants_db:
        return HTMLResponse("<h1>Participant not found in this survey</h1>")
    
    participant = participants_db[participant_key]
    
    # Create HTML form
    form_html = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="UTF-8">
        <title>Survey Response - {survey['title']}</title>
        <style>
            body {{
                font-family: Arial, sans-serif;
                max-width: 700px;
                margin: 0 auto;
                padding: 20px;
                background: #f5f5f5;
            }}
            .container {{
                background: white;
                padding: 30px;
                border-radius: 10px;
                box-shadow: 0 2px 10px rgba(0,0,0,0.1);
            }}
            .header {{
                background: linear-gradient(135deg, #667eea, #764ba2);
                color: white;
                padding: 20px;
                border-radius: 8px;
                margin-bottom: 25px;
                text-align: center;
            }}
            .question {{
                margin: 25px 0;
                padding: 20px;
                background: #f8f9fa;
                border-radius: 8px;
                border-left: 4px solid #4CAF50;
            }}
            textarea {{
                width: 100%;
                height: 100px;
                padding: 12px;
                border: 1px solid #ddd;
                border-radius: 5px;
                font-family: Arial;
                font-size: 14px;
                resize: vertical;
            }}
            button {{
                background: #4CAF50;
                color: white;
                padding: 15px 30px;
                border: none;
                border-radius: 5px;
                font-size: 16px;
                cursor: pointer;
                width: 100%;
                margin-top: 20px;
            }}
            button:hover {{
                background: #45a049;
            }}
            .participant-info {{
                background: #e7f3ff;
                padding: 15px;
                border-radius: 5px;
                margin-bottom: 20px;
            }}
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <h1>📋 {survey['title']}</h1>
                <p>Please provide your responses below</p>
            </div>
            
            <div class="participant-info">
                <strong>Participant:</strong> {participant['name']} ({participant_email})<br>
                <strong>Survey ID:</strong> {survey_id}
            </div>
            
            <form action="/surveys/{survey_id}/submit-form/{participant_email}" method="post">
    """
    
    for i, question in enumerate(survey['questions']):
        form_html += f"""
                <div class="question">
                    <h3>Question {i+1}:</h3>
                    <p><strong>{question}</strong></p>
                    <textarea name="answer_{i}" placeholder="Type your answer here..." required></textarea>
                </div>
        """
    
    form_html += """
                <button type="submit">Submit Responses</button>
            </form>
        </div>
    </body>
    </html>
    """
    
    return HTMLResponse(content=form_html)

@app.post("/surveys/{survey_id}/submit-form/{participant_email}")
async def submit_form_response(survey_id: str, participant_email: str, request: Request):
    """Handle form submission - FIXED ENDPOINT"""
    try:
        form_data = await request.form()
        answers = []
        
        # Extract answers from form
        for i in range(len(surveys_db[survey_id]["questions"])):
            answer_key = f"answer_{i}"
            if answer_key in form_data:
                answers.append(form_data[answer_key])
        
        # Record response (NO EMAIL NOTIFICATION)
        ResponseTracker.record_response(survey_id, participant_email, answers)
        
        # Update participant status
        participant_key = f"{survey_id}:{participant_email}"
        participants_db[participant_key]["has_responded"] = True
        participants_db[participant_key]["responded_at"] = datetime.now().isoformat()
        
        # Success page (NO EMAIL SENT)
        success_html = """
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="UTF-8">
            <title>Thank You!</title>
            <style>
                body {
                    font-family: Arial, sans-serif;
                    text-align: center;
                    padding: 50px;
                    background: #f5f5f5;
                }
                .success-box {
                    background: white;
                    padding: 40px;
                    border-radius: 10px;
                    box-shadow: 0 2px 10px rgba(0,0,0,0.1);
                    max-width: 500px;
                    margin: 0 auto;
                }
                .checkmark {
                    color: #4CAF50;
                    font-size: 48px;
                    margin-bottom: 20px;
                }
            </style>
        </head>
        <body>
            <div class="success-box">
                <div class="checkmark">✅</div>
                <h1 style="color: #4CAF50;">Thank You!</h1>
                <p>Your responses have been successfully recorded.</p>
                <p>We appreciate your valuable feedback!</p>
                <p><em>You can now close this window.</em></p>
            </div>
        </body>
        </html>
        """
        
        print(f"✅ Response recorded for {participant_email} (no email sent)")
        return HTMLResponse(content=success_html)
        
    except Exception as e:
        error_html = f"""
        <html>
        <body style="font-family: Arial; text-align: center; padding: 50px;">
            <h1 style="color: red;">Error</h1>
            <p>There was an error submitting your response: {str(e)}</p>
            <p>Please try again or contact support.</p>
        </body>
        </html>
        """
        return HTMLResponse(content=error_html)

@app.get("/surveys/{survey_id}/status")
async def get_survey_status(survey_id: str):
    """Check survey response status"""
    if survey_id not in surveys_db:
        raise HTTPException(status_code=404, detail="Survey not found")
    
    survey = surveys_db[survey_id]
    participants_with_status = []
    
    for participant in survey["participants"]:
        has_responded = ResponseTracker.check_response(survey_id, participant["email"])
        participants_with_status.append({
            **participant,
            "has_responded": has_responded,
            "response_status": "Responded" if has_responded else "Pending"
        })
    
    responded_count = len([p for p in participants_with_status if p["has_responded"]])
    total_count = len(participants_with_status)
    
    return {
        "survey_id": survey_id,
        "title": survey["title"],
        "created_at": survey["created_at"],
        "statistics": {
            "total_participants": total_count,
            "responded_count": responded_count,
            "pending_count": total_count - responded_count,
            "response_rate": f"{(responded_count/total_count*100):.1f}%"
        },
        "participants": participants_with_status
    }

@app.get("/surveys/{survey_id}/responses")
async def get_survey_responses(survey_id: str):
    """Get all responses for a survey"""
    if survey_id not in surveys_db:
        raise HTTPException(status_code=404, detail="Survey not found")
    
    responses = ResponseTracker.get_survey_responses(survey_id)
    
    return {
        "survey_id": survey_id,
        "title": surveys_db[survey_id]["title"],
        "total_responses": len(responses),
        "responses": responses
    }

@app.get("/check-response/{survey_id}/{participant_email}")
async def check_participant_response(survey_id: str, participant_email: str):
    """Check if specific participant has responded and see their answers"""
    has_responded = ResponseTracker.check_response(survey_id, participant_email)
    response_data = None
    
    if has_responded:
        response_key = f"{survey_id}:{participant_email}"
        response_data = responses_db.get(response_key)
    
    return {
        "survey_id": survey_id,
        "participant_email": participant_email,
        "has_responded": has_responded,
        "response_data": response_data if has_responded else None
    }

@app.get("/surveys/{survey_id}/reminder-status")
async def get_reminder_status(survey_id: str):
    """Get reminder status for a survey"""
    if survey_id not in surveys_db:
        raise HTTPException(status_code=404, detail="Survey not found")
    
    reminder_status = []
    for participant in surveys_db[survey_id]["participants"]:
        participant_email = participant["email"]
        reminder_key = f"{survey_id}:{participant_email}:reminders"
        reminder_data = reminders_db.get(reminder_key, {"count": 0, "last_sent": None})
        
        has_responded = ResponseTracker.check_response(survey_id, participant_email)
        
        reminder_status.append({
            "email": participant_email,
            "name": participant["name"],
            "has_responded": has_responded,
            "reminders_sent": reminder_data["count"],
            "last_reminder_sent": reminder_data.get("last_sent"),
            "status": "Responded" if has_responded else f"Pending ({reminder_data['count']} reminders sent)"
        })
    
    return {
        "survey_id": survey_id,
        "title": surveys_db[survey_id]["title"],
        "reminder_status": reminder_status
    }

@app.post("/surveys/send-reminders")
async def send_reminders_now():
    """Manually trigger reminder check"""
    await ReminderSystem.check_and_send_reminders()
    return {"message": "Reminder check completed"}

@app.get("/surveys")
async def list_surveys():
    """List all surveys"""
    surveys_list = []
    for survey_id, survey in surveys_db.items():
        responses = ResponseTracker.get_survey_responses(survey_id)
        responded_count = len(responses)
        total_count = len(survey["participants"])
        
        surveys_list.append({
            "id": survey_id,
            "title": survey["title"],
            "created_at": survey["created_at"],
            "participants_count": total_count,
            "responded_count": responded_count,
            "response_rate": f"{(responded_count/total_count*100):.1f}%" if total_count > 0 else "0%"
        })
    
    return {"surveys": surveys_list}

@app.get("/")
async def root():
    return {
        "message": "Survey Automation System with Form Responses",
        "version": "5.0.0",
        "endpoints": {
            "create_survey": "POST /surveys/create",
            "survey_status": "GET /surveys/{id}/status",
            "survey_responses": "GET /surveys/{id}/responses",
            "check_participant": "GET /check-response/{survey_id}/{email}",
            "list_surveys": "GET /surveys"
        }
    }

# ==================== Run Application ====================
if __name__ == "__main__":
    import uvicorn
    
    print("=" * 60)
    print("🚀 Survey System with Automatic Reminders")
    print("=" * 60)
    print("📧 Email:", "Configured" if config.EMAIL_ADDRESS and config.EMAIL_PASSWORD else "Demo Mode")
    print("🔔 Reminders: Every 24 hours")
    print("🔔 Max Reminders: 3 per participant")
    print("📊 Responses: Stored in database (no email notifications)")
    print("🌐 Server: http://localhost:8000")
    print("📚 Docs: http://localhost:8000/docs")
    print("=" * 60)
    
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=True)