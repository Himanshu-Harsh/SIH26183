"""
`make seed` / `make reset-demo` entrypoint. Creates demo users for each role
so the jury demo scripts (PRD section 55) can be run immediately after boot.
"""
from .database import SessionLocal, engine, Base
from . import models
from .security import hash_password

DEMO_USERS = [
    {"email": "admin@sih26183.demo", "password": "Admin@12345", "full_name": "System Admin", "role": models.UserRole.ADMIN},
    {"email": "investigator@sih26183.demo", "password": "Invest@12345", "full_name": "Investigator Rao", "role": models.UserRole.INVESTIGATOR},
    {"email": "supervisor@sih26183.demo", "password": "Super@12345", "full_name": "Supervisor Iyer", "role": models.UserRole.SUPERVISOR},
]


def seed():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        for u in DEMO_USERS:
            existing = db.query(models.User).filter_by(email=u["email"]).first()
            if existing:
                continue
            db.add(models.User(
                email=u["email"], hashed_password=hash_password(u["password"]),
                full_name=u["full_name"], role=u["role"],
            ))
        db.commit()
        print("Seed complete. Demo credentials:")
        for u in DEMO_USERS:
            print(f"  {u['role'].value:<13} {u['email']}  /  {u['password']}")
    finally:
        db.close()


if __name__ == "__main__":
    seed()
