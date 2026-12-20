from app.core.security import hash_password
from app.db.session import SessionLocal
from app.models.user_create import User


def main():
    db = SessionLocal()
    try:
        existing = db.query(User).filter_by(email="admin").first()
        if existing:
            print("Admin already exists")
            return

        admin = User(
            email="admin",
            hashed_password=hash_password("admin"),
            role="admin",
            is_active=True,
        )
        db.add(admin)
        db.commit()
        print("Admin created: admin / admin")
    finally:
        db.close()


if __name__ == "__main__":
    main()
