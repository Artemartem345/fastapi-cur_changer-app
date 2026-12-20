from app.db.session import SessionLocal
from app.services.rates_sync import sync_rates


def main(base_code: str = "USD"):
    db = SessionLocal()
    try:
        result = sync_rates(db, base_code)
        print(f"Synced: {result}")
    finally:
        db.close()


if __name__ == "__main__":
    import sys

    base = sys.argv[1] if len(sys.argv) > 1 else "USD"
    main(base)
