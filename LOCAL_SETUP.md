# Local Setup Guide - Secure Online Voting System

This guide will help you set up and run the Secure Online Voting System locally for testing.

---

## Prerequisites

- **Python 3.8 or higher** (Check with `python --version`)
- **pip** (Python package manager - usually comes with Python)
- **Git** (if cloning from repository)

---

## Step-by-Step Setup

### Step 1: Navigate to Project Directory

```bash
cd "C:\Users\zohai\Desktop\University\7th Semester\SSD\Project\Secure Online Voting System"
```

### Step 2: Create Virtual Environment

**Windows:**
```bash
python -m venv venv
venv\Scripts\activate
```

**Linux/Mac:**
```bash
python3 -m venv venv
source venv/bin/activate
```

You should see `(venv)` in your terminal prompt.

### Step 3: Install Dependencies

```bash
pip install -r requirements.txt
```

This will install all required packages including:
- Flask and extensions
- Security libraries (cryptography, pycryptodome)
- 2FA libraries (pyotp, qrcode)
- Rate limiting (Flask-Limiter)

### Step 4: Set Up Environment Variables

Create a `.env` file in the project root (or copy from `.env.example` if it exists):

**Windows (PowerShell):**
```powershell
New-Item -Path .env -ItemType File
```

**Windows (CMD):**
```cmd
type nul > .env
```

**Linux/Mac:**
```bash
touch .env
```

Add the following to your `.env` file:

```env
# Flask Configuration
SECRET_KEY=dev-secret-key-change-in-production-12345
FLASK_ENV=development
FLASK_DEBUG=True

# Database (SQLite for local development)
DATABASE_URL=sqlite:///voting.db

# Rate Limiting (enabled for testing)
RATELIMIT_ENABLED=True

# Session Security (False for local HTTP)
SESSION_COOKIE_SECURE=False
```

**Note:** For local testing, you don't need to set `VOTE_ENCRYPTION_KEY` - it will be auto-generated from SECRET_KEY.

### Step 5: Initialize Database

Run the application once to create the database:

```bash
python run.py
```

You should see:
```
Database tables created successfully.
 * Running on http://0.0.0.0:5000
```

Press `Ctrl+C` to stop the server.

### Step 6: Run the Application

```bash
python run.py
```

The application will start on **http://localhost:5000** or **http://127.0.0.1:5000**

---

## Testing the Features

### 1. Create Test Accounts

1. Open http://localhost:5000 in your browser
2. Click **Register**
3. Create an **Admin** account:
   - Username: `admin`
   - Email: `admin@test.com`
   - Password: `Admin123` (must have uppercase, lowercase, digit)
   - Role: **Admin**
4. Create a **Voter** account:
   - Username: `voter1`
   - Email: `voter1@test.com`
   - Password: `Voter123`
   - Role: **Voter**

**Note:** For local testing, email verification is logged but not actually sent. Check the console/terminal for verification URLs.

### 2. Email Verification (Local Testing)

After registration, you'll see a message to verify your email. In the terminal/console, you'll see a log like:

```
Registration for admin@test.com. Verification URL: http://localhost:5000/verify-email/TOKEN_HERE
```

Copy the URL and open it in your browser to verify the account.

### 3. Login

1. Go to http://localhost:5000/login
2. Enter your credentials
3. You should be redirected to your dashboard

### 4. Test Admin Features

**As Admin:**
1. Create an Election:
   - Click "Create New Election"
   - Fill in title, description, start/end times
   - Submit

2. Add Candidates:
   - Click "Candidates" on an election
   - Click "Add New Candidate"
   - Fill in candidate details (CNIC format: `12345-1234567-1`)
   - Submit

3. View Results:
   - Click "View Results" on an election
   - See vote counts and percentages

4. View Audit Trails:
   - Navigate to `/admin/audit_trails` (add link if needed)
   - See all logged actions with IP addresses

### 5. Test Voter Features

**As Voter:**
1. View Active Elections:
   - Login as voter
   - See active elections on dashboard

2. Cast Vote:
   - Click "Vote Now" on an election
   - Select a candidate
   - Click "Cast Vote"
   - Try voting again (should show "Already Voted")

### 6. Test Security Features

**Rate Limiting:**
1. Try logging in with wrong password 6 times quickly
2. You should see rate limit error after 5 attempts

**Password Reset:**
1. Go to `/reset-password`
2. Enter your email
3. Check terminal for reset URL
4. Use the URL to reset password

**2FA Setup:**
1. Login as any user
2. Navigate to `/setup-2fa`
3. Scan QR code with authenticator app (Google Authenticator, Authy, etc.)
4. Enter verification code
5. Logout and login again - you'll be prompted for 2FA code

**IP Logging:**
1. Perform various actions (login, vote, create election)
2. Check audit trails - all actions should have IP addresses logged

---

## Quick Test Script

Create a file `test_features.py` to quickly test features:

```python
from app import create_app, db
from app.models import User, Election, Candidate
from werkzeug.security import generate_password_hash
from datetime import datetime, timezone, timedelta

app = create_app()

with app.app_context():
    # Create test admin
    admin = User(
        username='testadmin',
        email='admin@test.com',
        hashed_password=generate_password_hash('Admin123'),
        role='admin',
        is_verified=True
    )
    
    # Create test voter
    voter = User(
        username='testvoter',
        email='voter@test.com',
        hashed_password=generate_password_hash('Voter123'),
        role='voter',
        is_verified=True
    )
    
    db.session.add(admin)
    db.session.add(voter)
    
    # Create test election
    election = Election(
        title='Test Election',
        description='A test election for development',
        start_time=datetime.now(timezone.utc),
        end_time=datetime.now(timezone.utc) + timedelta(days=7)
    )
    
    db.session.add(election)
    db.session.commit()
    
    # Create test candidates
    candidate1 = Candidate(
        name='Candidate One',
        email='candidate1@test.com',
        cnic='12345-1234567-1',
        phone='1234567890',
        position='President',
        election_id=election.id
    )
    
    candidate2 = Candidate(
        name='Candidate Two',
        email='candidate2@test.com',
        cnic='12345-1234567-2',
        phone='1234567891',
        position='President',
        election_id=election.id
    )
    
    db.session.add(candidate1)
    db.session.add(candidate2)
    db.session.commit()
    
    print("Test data created!")
    print("Admin: testadmin / Admin123")
    print("Voter: testvoter / Voter123")
```

Run with: `python test_features.py`

---

## Troubleshooting

### Issue: "Module not found" errors
**Solution:** Make sure virtual environment is activated and dependencies are installed:
```bash
pip install -r requirements.txt
```

### Issue: "Database locked" error
**Solution:** Close any other instances of the application or database viewers

### Issue: Port 5000 already in use
**Solution:** Change port in `run.py` or set environment variable:
```bash
set PORT=5001  # Windows
export PORT=5001  # Linux/Mac
```

### Issue: Rate limiting not working
**Solution:** Check that `RATELIMIT_ENABLED=True` in `.env` file

### Issue: Email verification URLs not working
**Solution:** For local testing, URLs are logged in console. Copy and paste them directly.

### Issue: 2FA QR code not showing
**Solution:** Make sure `qrcode` and `Pillow` are installed:
```bash
pip install qrcode[pil]
```

---

## Development Tips

1. **Enable Debug Mode:** Set `FLASK_DEBUG=True` in `.env` for auto-reload on code changes

2. **View Database:** Use SQLite browser tools like DB Browser for SQLite to inspect the database

3. **Check Logs:** All actions are logged in the `AuditTrail` table - query it to see activity

4. **Reset Database:** Uncomment `db.drop_all()` in `run.py` (line 21) to reset database

5. **Test Rate Limits:** Use multiple browser windows or incognito mode to test rate limiting

---

## Next Steps

After local testing:
1. Test all security features
2. Verify email verification flow
3. Test 2FA setup and login
4. Test password reset
5. Check audit trails for IP logging
6. Test rate limiting on various endpoints

---

## Support

If you encounter issues:
1. Check the terminal/console for error messages
2. Verify all dependencies are installed
3. Ensure virtual environment is activated
4. Check that database file is writable
5. Review the SECURITY.md for security feature documentation

