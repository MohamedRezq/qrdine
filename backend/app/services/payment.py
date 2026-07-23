"""Paymob payment integration for Egypt (card, Meeza, mobile wallets)."""
import hashlib
import hmac
import logging

import httpx

from app.core.config import settings

logger = logging.getLogger(__name__)

PAYMOB_BASE = 'https://accept.paymob.com/api'


async def create_payment_intention(
    order_id: str,
    amount_egp: float,
    customer_name: str | None,
    customer_phone: str | None,
    customer_email: str | None = None,
    payment_method: str = 'card',
) -> dict:
    """Create a Paymob payment intention and return iframe URL + payment key."""
    if not settings.PAYMOB_API_KEY:
        logger.warning('Paymob not configured, skipping payment')
        return {'payment_url': None, 'payment_key': None, 'order_id_paymob': None}

    async with httpx.AsyncClient() as client:
        # 1. Auth token
        auth_resp = await client.post(f'{PAYMOB_BASE}/auth/tokens', json={
            'api_key': settings.PAYMOB_API_KEY,
        })
        auth_resp.raise_for_status()
        token = auth_resp.json()['token']

        # 2. Create order
        amount_cents = int(round(amount_egp * 100))
        order_resp = await client.post(f'{PAYMOB_BASE}/ecommerce/orders', json={
            'auth_token': token,
            'delivery_needed': 'false',
            'amount_cents': amount_cents,
            'currency': 'EGP',
            'merchant_order_id': order_id,
            'items': [],
        })
        order_resp.raise_for_status()
        paymob_order_id = order_resp.json()['id']

        # 3. Payment key
        integration_id = settings.PAYMOB_INTEGRATION_ID_CARD
        if payment_method == 'meeza':
            integration_id = settings.PAYMOB_INTEGRATION_ID_MEEZA

        key_resp = await client.post(f'{PAYMOB_BASE}/acceptance/payment_keys', json={
            'auth_token': token,
            'amount_cents': amount_cents,
            'expiration': 3600,
            'order_id': paymob_order_id,
            'billing_data': {
                'first_name': (customer_name or 'Guest').split()[0],
                'last_name': (customer_name or 'Guest').split()[-1] if customer_name and ' ' in customer_name else 'N/A',
                'email': customer_email or 'na@qrdine.app',
                'phone_number': customer_phone or '+201000000000',
                'apartment': 'N/A',
                'floor': 'N/A',
                'street': 'N/A',
                'building': 'N/A',
                'shipping_method': 'N/A',
                'postal_code': 'N/A',
                'city': 'Cairo',
                'country': 'EG',
                'state': 'Cairo',
            },
            'currency': 'EGP',
            'integration_id': int(integration_id),
        })
        key_resp.raise_for_status()
        payment_key = key_resp.json()['token']

        iframe_url = f'https://accept.paymob.com/api/acceptance/iframes/{settings.PAYMOB_IFRAME_ID}?payment_token={payment_key}'

        return {
            'payment_url': iframe_url,
            'payment_key': payment_key,
            'order_id_paymob': paymob_order_id,
        }


def verify_paymob_callback(data: dict) -> bool:
    """Verify HMAC signature from Paymob callback."""
    if not settings.PAYMOB_HMAC_SECRET:
        return True  # Skip verification in dev

    hmac_secret = settings.PAYMOB_HMAC_SECRET
    # Paymob sends specific fields in a defined order for HMAC
    fields = [
        'amount_cents', 'created_at', 'currency', 'error_occured',
        'has_parent_transaction', 'id', 'integration_id', 'is_3d_secure',
        'is_auth', 'is_capture', 'is_refunded', 'is_standalone_payment',
        'is_voided', 'order.id', 'owner', 'pending',
        'source_data.pan', 'source_data.sub_type', 'source_data.type', 'success',
    ]

    concatenated = ''
    obj = data.get('obj', data)
    for field in fields:
        keys = field.split('.')
        val = obj
        for k in keys:
            val = val.get(k, '') if isinstance(val, dict) else ''
        concatenated += str(val)

    calculated = hmac.new(
        hmac_secret.encode(),
        concatenated.encode(),
        hashlib.sha512,
    ).hexdigest()

    received = data.get('hmac', '')
    return hmac.compare_digest(calculated, received)
