import pytest
from app import create_app, db
from app.models import User
from werkzeug.security import generate_password_hash

@pytest.fixture
def app():
    app = create_app()
    app.config.update(TESTING=True, WTF_CSRF_ENABLED=False)
    with app.app_context():
        db.drop_all()
        db.create_all()
        user = User(
            username="voter",
            email="v@test.com",
            hashed_password=generate_password_hash("Voter123"),
            role="voter",
            is_verified=True,
            two_factor_enabled=False
        )
        db.session.add(user)
        db.session.commit()
    return app

@pytest.fixture
def client(app):
    return app.test_client()

def login(client, username, password):
    return client.post("/login", data={"username": username, "password": password}, follow_redirects=False)

def test_login_requires_2fa_setup(client):
    r = login(client, "voter", "Voter123")
    assert r.status_code in (302, 303)
    assert "/setup-2fa" in r.headers.get("Location", "")

def test_dashboard_blocked_without_2fa(client, app):
    with app.app_context():
        u = User.query.filter_by(username="voter").first()
        u.two_factor_enabled = False
        db.session.commit()
    login_resp = login(client, "voter", "Voter123")
    assert login_resp.status_code in (302, 303)
    # After login without 2FA, access to dashboard should redirect to setup
    r = client.get("/dashboard", follow_redirects=False)
    assert r.status_code in (302, 303)
    assert "/setup-2fa" in r.headers.get("Location", "")