import random
from decimal import Decimal

from faker import Faker

from app import create_app
from models import Product
from db import db


def slugify(s: str) -> str:
    return "-".join("".join(ch.lower() if ch.isalnum() else "-" for ch in s).split())


def seed_products(app, count: int = 72):

    fake = Faker()
    categories = ["Headphones", "Audio", "Wearables", "Accessories", "Smart Home", "Gaming"]

    existing = Product.query.count()
    if existing > 0:
        return

    products = []
    for i in range(count):
        cat = random.choice(categories)
        name = f"{fake.unique.word().title()} {cat} Pro {random.randint(1, 9)}"
        base_price = Decimal(random.randint(25, 260))
        compare = base_price + Decimal(random.randint(5, 90))
        price = base_price

        products.append(
            Product(
                name=name,
                slug=slugify(name) + f"-{i}",
                description=fake.paragraph(nb_sentences=3),
                price=price,
                compare_at_price=compare if random.random() < 0.55 else None,
                category=cat,
                stock=random.randint(0, 120),
                rating=Decimal(str(round(random.uniform(3.8, 5.0), 1))),
                image_url=f"/static/img/{cat.lower().replace(' ','_')}/{i % 6 + 1}.svg",

            )
        )

    db.session.bulk_save_objects(products)
    db.session.commit()


if __name__ == "__main__":
    app = create_app()
    with app.app_context():
        seed_products(app)
        print("Seeded products.")

