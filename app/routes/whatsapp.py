import hashlib
import hmac
import json
import logging
from datetime import datetime, timezone

from flask import Blueprint, current_app, request

from app.models import Product, WhatsAppMessage, WhatsAppSession, db
from app.services.order_service import (
    create_order_from_whatsapp,
    find_or_create_customer,
    get_recent_orders_for_customer,
)
from app.services.whatsapp import send_whatsapp_message

logger = logging.getLogger(__name__)

whatsapp_bp = Blueprint('whatsapp', __name__)

MENU_TEXT = (
    "🏪 *{business}* — Order Bot\n\n"
    "Welcome! How can I help?\n\n"
    "1️⃣ *ORDER* — Place a new order\n"
    "2️⃣ *STATUS* — Check order status\n"
    "3️⃣ *CATALOG* — Browse products\n"
    "4️⃣ *HELP* — Get help\n\n"
    "Just type the keyword or number!"
)


@whatsapp_bp.route('/webhook', methods=['GET'])
def verify():
    """Webhook verification for Meta WhatsApp Cloud API."""
    mode = request.args.get('hub.mode')
    token = request.args.get('hub.verify_token')
    challenge = request.args.get('hub.challenge')

    verify_token = current_app.config['WHATSAPP_VERIFY_TOKEN']

    if mode == 'subscribe' and token == verify_token:
        logger.info('WhatsApp webhook verified')
        return challenge, 200

    return 'Forbidden', 403


def _verify_signature():
    """Verify X-Hub-Signature-256 from Meta. Returns True if valid or if no app secret configured."""
    app_secret = current_app.config.get('WHATSAPP_APP_SECRET', '')
    if not app_secret:
        return True
    signature = request.headers.get('X-Hub-Signature-256', '')
    if not signature.startswith('sha256='):
        return False
    expected = hmac.new(
        app_secret.encode(), request.get_data(), hashlib.sha256
    ).hexdigest()
    return hmac.compare_digest(signature[7:], expected)


@whatsapp_bp.route('/webhook', methods=['POST'])
def receive():
    """Handle incoming WhatsApp messages."""
    if not _verify_signature():
        logger.warning('Invalid webhook signature — rejecting request')
        return 'Forbidden', 403

    data = request.get_json(silent=True) or {}

    entries = data.get('entry', [])
    for entry in entries:
        for change in entry.get('changes', []):
            value = change.get('value', {})
            messages = value.get('messages', [])
            for msg in messages:
                _handle_message(msg)

    return 'OK', 200


def _handle_message(msg):
    phone = msg.get('from', '')
    msg_type = msg.get('type', '')
    body = ''

    if msg_type == 'text':
        body = msg.get('text', {}).get('body', '').strip()
    elif msg_type == 'interactive':
        interactive = msg.get('interactive', {})
        if interactive.get('type') == 'button_reply':
            body = interactive['button_reply'].get('id', '')
        elif interactive.get('type') == 'list_reply':
            body = interactive['list_reply'].get('id', '')

    if not phone or not body:
        return

    # Log inbound message
    log_msg = WhatsAppMessage(
        phone=phone, direction='inbound',
        message_type=msg_type, body=body,
        wa_message_id=msg.get('id'),
    )
    db.session.add(log_msg)

    # Get or create session
    session = WhatsAppSession.query.filter_by(phone=phone).first()
    if not session:
        customer = find_or_create_customer(phone)
        session = WhatsAppSession(phone=phone, customer_id=customer.id)
        db.session.add(session)
        db.session.flush()

    session.last_message_at = datetime.now(timezone.utc)

    # Route based on state
    command = body.upper()

    if command in ('HI', 'HELLO', 'MENU', '0', 'START'):
        session.state = 'idle'
        session.context = {}
        _send_menu(phone)

    elif command in ('1', 'ORDER') or session.state == 'ordering':
        _handle_ordering(session, body)

    elif command in ('2', 'STATUS'):
        _handle_status(session)

    elif command in ('3', 'CATALOG'):
        _handle_catalog(session, body)

    elif command in ('4', 'HELP'):
        _send_help(phone)

    elif command == 'CANCEL':
        session.state = 'idle'
        session.context = {}
        _reply(phone, '❌ Cancelled. Type *MENU* to start over.')

    else:
        _send_menu(phone)

    db.session.commit()


def _handle_ordering(session, body):
    phone = session.phone
    ctx = session.context or {}
    items = ctx.get('items', [])

    if session.state != 'ordering':
        # Start new order
        session.state = 'ordering'
        session.context = {'items': [], 'step': 'awaiting_sku'}
        _reply(phone,
               "📝 *New Order*\n\n"
               "Send products one by one:\n"
               "`SKU QTY` (e.g. `CH-001 50`)\n\n"
               "When done, type *DONE*.\n"
               "Type *CANCEL* to abort.")
        return

    command = body.upper().strip()

    if command == 'CANCEL':
        session.state = 'idle'
        session.context = {}
        _reply(phone, '❌ Order cancelled. Type *MENU* to start over.')
        return

    if command in ('STATUS', '2'):
        _handle_status(session)
        return

    if command in ('CATALOG', '3'):
        _handle_catalog(session, body)
        return

    if command in ('HELP', '4'):
        _send_help(phone)
        return

    if command == 'DONE':
        if not items:
            _reply(phone, "Your order is empty. Send a product first or type *CANCEL*.")
            return
        _show_order_summary(session)
        return

    if command == 'CONFIRM' and ctx.get('step') == 'confirming':
        customer = find_or_create_customer(phone)
        order = create_order_from_whatsapp(customer, items)
        if order:
            currency = current_app.config['CURRENCY_SYMBOL']
            _reply(phone,
                   f"✅ *Order Placed!*\n\n"
                   f"Order #: *{order.order_number}*\n"
                   f"Items: {order.item_count}\n"
                   f"Total: {currency}{order.total_amount:,.2f}\n\n"
                   f"We'll confirm shortly. Reply *STATUS* anytime.")
        else:
            _reply(phone, "❌ Could not create order. Please try again.")
        session.state = 'idle'
        session.context = {}
        return

    # Parse SKU + quantity
    parts = body.strip().split()
    if len(parts) >= 2:
        sku = parts[0].upper()
        try:
            qty = int(parts[1])
        except ValueError:
            _reply(phone, "⚠️ Invalid format. Use: `SKU QTY` (e.g. `CH-001 50`)")
            return
    elif len(parts) == 1:
        sku = parts[0].upper()
        qty = 1
    else:
        _reply(phone, "⚠️ Send: `SKU QTY` (e.g. `CH-001 50`)")
        return

    product = Product.query.filter_by(sku=sku, is_active=True).first()
    if not product:
        # Try partial match
        matches = Product.query.filter(
            Product.sku.ilike(f'%{sku}%'),
            Product.is_active.is_(True)
        ).limit(5).all()
        if matches:
            suggestions = '\n'.join(f"  • `{p.sku}` — {p.name}" for p in matches)
            _reply(phone, f"⚠️ SKU *{sku}* not found. Did you mean:\n{suggestions}")
        else:
            _reply(phone, f"⚠️ SKU *{sku}* not found. Type *CATALOG* to browse products.")
        return

    items.append({'sku': product.sku, 'quantity': qty, 'name': product.name,
                  'price': product.price})
    ctx['items'] = items
    ctx['step'] = 'awaiting_sku'
    session.context = ctx

    currency = current_app.config['CURRENCY_SYMBOL']
    _reply(phone,
           f"➕ Added: *{product.name}* ({product.sku}) × {qty}\n"
           f"   Price: {currency}{product.price * qty:,.2f}\n\n"
           f"Cart: {len(items)} item(s). Send more or type *DONE*.")


def _show_order_summary(session):
    phone = session.phone
    ctx = session.context or {}
    items = ctx.get('items', [])
    currency = current_app.config['CURRENCY_SYMBOL']

    lines = []
    total = 0
    for item in items:
        line_total = item['price'] * item['quantity']
        total += line_total
        lines.append(f"  • {item['name']} ({item['sku']}) × {item['quantity']} "
                      f"= {currency}{line_total:,.2f}")

    text = (
        f"🛒 *Order Summary*\n\n"
        f"{chr(10).join(lines)}\n\n"
        f"*Total: {currency}{total:,.2f}*\n\n"
        f"Type *CONFIRM* to place order\n"
        f"Type *CANCEL* to discard"
    )
    _reply(phone, text)
    ctx['step'] = 'confirming'
    session.context = ctx


def _handle_status(session):
    phone = session.phone
    if not session.customer_id:
        _reply(phone, "No orders found for your number.")
        return

    orders = get_recent_orders_for_customer(session.customer_id)
    if not orders:
        _reply(phone, "No recent orders found.")
        return

    currency = current_app.config['CURRENCY_SYMBOL']
    lines = []
    for o in orders:
        status_emoji = {
            'new': '🆕', 'confirmed': '✅', 'processing': '🔧',
            'dispatched': '🚚', 'delivered': '📦', 'cancelled': '❌'
        }.get(o.status, '❓')
        lines.append(f"{status_emoji} *{o.order_number}* — {o.status.upper()} "
                      f"— {currency}{o.total_amount:,.2f}")

    _reply(phone, f"📋 *Your Recent Orders*\n\n" + '\n'.join(lines))
    session.state = 'idle'


def _handle_catalog(session, body):
    phone = session.phone
    from app.models import Category

    categories = Category.query.order_by(Category.name).all()
    if not categories:
        _reply(phone, "No products available yet.")
        return

    lines = [f"📦 *Product Categories*\n"]
    for cat in categories:
        count = cat.products.filter_by(is_active=True).count()
        lines.append(f"  • *{cat.name}* ({count} items)")

    lines.append(f"\nTo search, type: `SEARCH keyword`\n"
                 f"Example: `SEARCH cabinet handle`")

    _reply(phone, '\n'.join(lines))
    session.state = 'idle'


def _send_menu(phone):
    business = current_app.config['BUSINESS_NAME']
    _reply(phone, MENU_TEXT.format(business=business))


def _send_help(phone):
    _reply(phone,
           "ℹ️ *Help*\n\n"
           "• Type *ORDER* to start a new order\n"
           "• Type *STATUS* to check order status\n"
           "• Type *CATALOG* to browse products\n"
           "• Type *MENU* to see the main menu\n"
           "• Type *CANCEL* to cancel current action\n\n"
           "For order items, use: `SKU QTY`\n"
           "Example: `CH-001 50`")


def _reply(phone, text):
    """Send reply and log it."""
    wa_id = send_whatsapp_message(phone, text)
    log = WhatsAppMessage(
        phone=phone, direction='outbound',
        message_type='text', body=text,
        wa_message_id=wa_id,
    )
    db.session.add(log)
