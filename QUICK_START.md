# Quick Start Guide

Get the Secure Online Voting System running in 5 minutes!

## Prerequisites
- Python 3.8+
- pip

## Setup (One-Time)

```bash
# 1. Create virtual environment
python -m venv venv

# 2. Activate virtual environment
# Windows:
venv\Scripts\activate
# Linux/Mac:
source venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Create .env file (optional - defaults work for local testing)
# Create .env file with:
# FLASK_ENV=development
# FLASK_DEBUG=True
# SECRET_KEY=your-secret-key-here
```

## Run Application

```bash
python run.py
```

Open browser: **http://localhost:5000**

## Quick Test Accounts

After first run, create accounts via the web interface:

**Admin Account:**
- Username: `admin`
- Email: `admin@test.com`
- Password: `Admin123`
- Role: Admin

**Voter Account:**
- Username: `voter1`
- Email: `voter1@test.com`
- Password: `Voter123`
- Role: Voter

## Important Notes for Local Testing

1. **Email Verification:** URLs are logged in terminal - copy and paste them
2. **Password Reset:** Reset URLs are logged in terminal
3. **2FA:** QR codes are displayed in browser - scan with authenticator app
4. **Rate Limiting:** Enabled by default - test with multiple failed login attempts

## Testing Features

1. ✅ **Registration** - Create accounts with email verification
2. ✅ **Login** - Test authentication
3. ✅ **Elections** - Create and manage elections (Admin)
4. ✅ **Candidates** - Add candidates to elections (Admin)
5. ✅ **Voting** - Cast votes (Voter)
6. ✅ **Results** - View election results (Admin)
7. ✅ **2FA** - Setup and test two-factor authentication
8. ✅ **Password Reset** - Test password reset flow
9. ✅ **Rate Limiting** - Try 6+ failed logins quickly
10. ✅ **Audit Trails** - Check logged actions with IP addresses

For detailed instructions, see [LOCAL_SETUP.md](LOCAL_SETUP.md)

