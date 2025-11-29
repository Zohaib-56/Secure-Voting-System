# Secure Online Voting System

## Overview
A secure web-based voting system built with Flask that allows admins to manage elections and candidates, and voters to securely cast votes. The system implements industry-standard security practices including vote encryption, role-based access control, audit logging, and comprehensive input validation.

---

## Features

### Core Functionality
- **Admin Dashboard**: Create, edit, delete elections; manage candidates; view results; view audit trails
- **Voter Dashboard**: View active elections and cast encrypted votes
- **Election Management**: Time-based election windows with automatic activation/deactivation
- **Candidate Management**: Full CRUD operations for candidates with search functionality
- **Results Viewing**: Real-time vote counts and percentages

### Security Features
- **Vote Encryption**: AES-128 encryption for all votes
- **Role-Based Access Control (RBAC)**: Separate permissions for admins and voters
- **CSRF Protection**: All forms protected with Flask-WTF CSRF tokens
- **Password Security**: PBKDF2 hashing with strength requirements
- **Input Validation**: Comprehensive validation and sanitization
- **Security Headers**: XSS, clickjacking, and MIME-sniffing protection
- **Audit Logging**: Complete audit trail of all system actions
- **Session Security**: Secure session management with configurable timeouts
- **Duplicate Vote Prevention**: One vote per user per election

### User Experience
- **Responsive UI**: Built with Bootstrap 5
- **Flash Messages**: User-friendly feedback for all actions
- **Error Handling**: Graceful error pages (404, 500)
- **Search Functionality**: Search candidates by name, email, or CNIC

---

## Installation

### Prerequisites
- Python 3.8 or higher
- pip (Python package manager)

### Step 1: Clone the Repository

```bash
git clone https://github.com/yourusername/secure-voting-system.git
cd secure-voting-system
```

### Step 2: Create Virtual Environment

```bash
# Windows
python -m venv venv
venv\Scripts\activate

# Linux/Mac
python3 -m venv venv
source venv/bin/activate
```

### Step 3: Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 4: Configure Environment Variables

Copy `.env.example` to `.env` and update with your values:

```bash
# Windows
copy .env.example .env

# Linux/Mac
cp .env.example .env
```

Edit `.env` and set:
- `SECRET_KEY`: Generate a strong random key
- `VOTE_ENCRYPTION_KEY`: Generate a base64-encoded 16-byte key (optional for development)

### Step 5: Initialize Database

```bash
python run.py
```

This will create the database and all necessary tables. Press `Ctrl+C` to stop after initialization.

### Step 6: Run the Application

```bash
python run.py
```

The application will be available at `http://localhost:5000`

**For detailed local testing instructions, see [LOCAL_SETUP.md](LOCAL_SETUP.md)**

---

## Usage

### Creating an Admin Account

1. Navigate to `/register`
2. Fill in the registration form
3. Select "Admin" as your role
4. Log in with your credentials

### Creating Elections

1. Log in as an admin
2. Navigate to Admin Dashboard
3. Click "Create New Election"
4. Fill in election details:
   - Title
   - Description (optional)
   - Start time
   - End time
5. Click "Create Election"

### Adding Candidates

1. From Admin Dashboard, click "Candidates" on an election
2. Click "Add New Candidate"
3. Fill in candidate details:
   - Full Name
   - Email
   - CNIC (Pakistani format: XXXXX-XXXXXXX-X)
   - Phone
   - Position
4. Click "Add Candidate"

### Voting

1. Log in as a voter
2. View active elections on the dashboard
3. Click "Vote Now" on an election
4. Select a candidate
5. Click "Cast Vote"

### Viewing Results

1. Log in as an admin
2. Navigate to Admin Dashboard
3. Click "View Results" on an election
4. View vote counts and percentages

---

## Project Structure

```
secure-voting-system/
├── app/
│   ├── __init__.py          # Application factory
│   ├── models.py            # Database models
│   ├── forms.py             # WTForms definitions
│   ├── routes.py            # Route handlers
│   ├── utils.py             # Utility functions
│   ├── security.py          # Security utilities
│   └── templates/           # HTML templates
│       ├── base.html
│       ├── errors/
│       └── ...
├── config.py                # Configuration management
├── run.py                   # Application entry point
├── requirements.txt         # Python dependencies
├── README.md               # This file
├── SECURITY.md             # Security documentation
└── .env.example            # Environment variables template
```

---

## Objectives & Problem Statement

- Build a secure, role-based online voting system for admins and voters.
- Protect vote integrity and confidentiality; enforce strong authentication and auditing.
- Mitigate common web threats (XSS, CSRF, SQLi) and ensure accountable operations.

## Architecture

```
[Browser]
  | HTTP(S)
  v
[Flask App]
  ├─ Auth: Flask-Login, Email Verify, 2FA (TOTP)
  ├─ Security: CSRF (Flask-WTF), CSP headers, Input Sanitization
  ├─ Elections/Candidates/Votes (Blueprint routes)
  ├─ Audit Trails (DB)
  v
[SQLAlchemy ORM]
  v
[SQLite/PostgreSQL]
```
- AES-128 EAX for vote encryption; keys via `VOTE_ENCRYPTION_KEY`.
- RBAC guards admin/voter routes; dashboards require 2FA.
- CSP, secure cookies, and rate limiting strengthen runtime security.

## SDLC & Security Integration

- Requirements: Security goals captured (authn, integrity, audit, least privilege).
- Design: Threat modeling (STRIDE) informs mitigations; secure architecture defined.
- Coding: Input validation, CSRF, RBAC, encryption, secure headers; no secrets in code.
- Testing: Pytest for functionality; security tests for CSRF, auth flows, rate limiting.
- Deployment: Env-based secrets, HTTPS, HSTS, logging/monitoring, backups.

## Testing & SAST

- Functional tests: `pytest` in `tests/` cover auth, elections, voting.
- Security tests: CSRF tokens on forms; 2FA enforced for dashboards.
- SAST: `bandit -r app` to scan for insecure patterns; CI runs on every push.

Windows commands:

```powershell
# Run unit tests
venv\Scripts\activate
pytest -q

# Run SAST
bandit -r app -q
```

## Version Control

```powershell
# Initialize and push
git init
git add -A
git commit -m "Initial secure voting system"
git branch -M main
git remote add origin <your_repo_url>
git push -u origin main
```

## Security

This application implements comprehensive security measures. See [SECURITY.md](SECURITY.md) for detailed documentation.

### Key Security Features

- **CSRF Protection**: All forms protected
- **Password Hashing**: PBKDF2 with salt
- **Vote Encryption**: AES-128 encryption
- **Input Validation**: Comprehensive validation
- **Security Headers**: XSS and clickjacking protection
- **Audit Logging**: Complete action logging
- **Role-Based Access**: Admin and voter roles

---

## Development

### Running in Development Mode

```bash
export FLASK_ENV=development
export FLASK_DEBUG=True
python run.py
```

### Running Tests

```bash
# Add test configuration
export FLASK_ENV=testing
pytest
```

---

## Production Deployment

### Using Gunicorn

```bash
pip install gunicorn
gunicorn -w 4 -b 0.0.0.0:5000 run:app
```

### Environment Variables for Production

Set the following environment variables:

```bash
FLASK_ENV=production
SECRET_KEY=<strong-random-key>
DATABASE_URL=<production-database-url>
VOTE_ENCRYPTION_KEY=<base64-encoded-key>
SESSION_COOKIE_SECURE=True
```

### Security Checklist

- [ ] Change default `SECRET_KEY`
- [ ] Set `VOTE_ENCRYPTION_KEY`
- [ ] Enable HTTPS
- [ ] Use production database (PostgreSQL recommended)
- [ ] Set `SESSION_COOKIE_SECURE=True`
- [ ] Configure firewall rules
- [ ] Set up monitoring
- [ ] Regular security audits

See [SECURITY.md](SECURITY.md) for complete security documentation.

---

## Dependencies

- **Flask 2.3.5**: Web framework
- **Flask-Login 0.6.2**: User session management
- **Flask-WTF 1.1.1**: CSRF protection and form handling
- **Flask-SQLAlchemy 3.0.5**: Database ORM
- **Werkzeug 2.3.8**: Password hashing and utilities
- **cryptography 41.0.3**: Cryptographic functions
- **pycryptodome 3.19.0**: AES encryption
- **WTForms 3.0.1**: Form validation

---

## License

This project is licensed under the MIT License.

---

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Submit a pull request

---

## Support

For issues and questions, please open an issue on GitHub.

---

## Acknowledgments

- Flask community for excellent documentation
- Bootstrap for the UI framework
- All contributors to the open-source libraries used
