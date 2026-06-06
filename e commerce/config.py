import os


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-change-me")

    # Use a writable relative SQLite file to avoid missing-directory errors.
    # (instance/ folder might not exist.)
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL",
        "sqlite:///app.db",
    )

    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Session/cart
    CART_SHIPPING_FLAT = 6.99
    CART_TAX_RATE = 0.07

    # Pagination
    PRODUCTS_PER_PAGE = 12

