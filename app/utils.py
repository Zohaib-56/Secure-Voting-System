from app.models import AuditTrail, db
from flask_login import current_user
from datetime import datetime

def log_action(action_desc):
    """Log an action performed by the current user"""
    if current_user.is_authenticated:
        log = AuditTrail(user_id=current_user.id, action=action_desc, timestamp=datetime.utcnow())
        db.session.add(log)
        db.session.commit()
