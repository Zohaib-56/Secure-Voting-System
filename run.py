from app import create_app, db

app = create_app()

# Create database tables if they don't exist
with app.app_context():
    #db.drop_all()
    db.create_all()
    print("Database tables created successfully.")

if __name__ == '__main__':
    app.run(debug=True)
