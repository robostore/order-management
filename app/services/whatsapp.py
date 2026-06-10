import logging

import requests
from flask import current_app

logger = logging.getLogger(__name__)


def send_whatsapp_message(to_phone, text):
    """Send a text message via WhatsApp Cloud API."""
    phone_id = current_app.config['WHATSAPP_PHONE_NUMBER_ID']
    token = current_app.config['WHATSAPP_ACCESS_TOKEN']

    if not phone_id or not token:
        logger.warning('WhatsApp not configured — skipping send to %s', to_phone)
        return None

    url = f"{current_app.config['WHATSAPP_API_URL']}/{phone_id}/messages"
    headers = {
        'Authorization': f'Bearer {token}',
        'Content-Type': 'application/json',
    }
    payload = {
        'messaging_product': 'whatsapp',
        'to': to_phone,
        'type': 'text',
        'text': {'body': text},
    }

    try:
        resp = requests.post(url, json=payload, headers=headers, timeout=10)
        resp.raise_for_status()
        data = resp.json()
        return data.get('messages', [{}])[0].get('id')
    except requests.RequestException as e:
        logger.error('WhatsApp send failed: %s', e)
        return None


def send_order_confirmation(phone, order):
    """Send order confirmation message to customer."""
    items_text = '\n'.join(
        f"  • {item.product.name} ({item.product.sku}) × {item.quantity}"
        for item in order.items
    )
    currency = current_app.config['CURRENCY_SYMBOL']
    text = (
        f"✅ *Order Confirmed!*\n\n"
        f"Order: *{order.order_number}*\n"
        f"Items:\n{items_text}\n\n"
        f"Total: {currency}{order.total_amount:,.2f}\n\n"
        f"We'll update you when it's dispatched. "
        f"Reply *STATUS* anytime to check your order."
    )
    return send_whatsapp_message(phone, text)


def send_status_update(phone, order):
    """Send order status update to customer."""
    status_emoji = {
        'confirmed': '✅', 'processing': '🔧',
        'dispatched': '🚚', 'delivered': '📦', 'cancelled': '❌'
    }
    emoji = status_emoji.get(order.status, 'ℹ️')
    text = (
        f"{emoji} *Order Update*\n\n"
        f"Order *{order.order_number}* is now: *{order.status.upper()}*\n\n"
        f"Reply *STATUS* to see full details."
    )
    return send_whatsapp_message(phone, text)
