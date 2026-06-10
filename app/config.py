import os

basedir = os.path.abspath(os.path.dirname(__file__))


class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY', 'dev-secret-key-change-in-production')
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        'DATABASE_URL',
        'sqlite:///' + os.path.join(os.path.dirname(basedir), 'instance', 'orders.db')
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # WhatsApp Cloud API
    WHATSAPP_API_URL = 'https://graph.facebook.com/v21.0'
    WHATSAPP_PHONE_NUMBER_ID = os.environ.get('WHATSAPP_PHONE_NUMBER_ID', '')
    WHATSAPP_ACCESS_TOKEN = os.environ.get('WHATSAPP_ACCESS_TOKEN', '')
    WHATSAPP_VERIFY_TOKEN = os.environ.get('WHATSAPP_VERIFY_TOKEN', 'order-mgmt-verify-token')
    WHATSAPP_APP_SECRET = os.environ.get('WHATSAPP_APP_SECRET', '')

    # Business settings
    BUSINESS_NAME = os.environ.get('BUSINESS_NAME', 'Navdurga Hardware')
    CURRENCY_SYMBOL = os.environ.get('CURRENCY_SYMBOL', '\u20b9')
    ORDERS_PER_PAGE = 20
    PRODUCTS_PER_PAGE = 50
    CUSTOMERS_PER_PAGE = 30
