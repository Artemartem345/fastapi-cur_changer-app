from app.db.session import SessionLocal
from app.models.currency import Currency


def main():
    db = SessionLocal()
    try:
        if db.query(Currency).count() == 0:
            db.add_all(
                [
                    Currency(code="USD", name="US Dollar"),
                    Currency(code="EUR", name="Euro"),
                    Currency(code="RUB", name="Russian Ruble"),
                ]
            )
            db.commit()
            print("Seeded 3 currencies")
        else:
            print("Currencies already exist")
    finally:
        db.close()


if __name__ == "__main__":
    main()
