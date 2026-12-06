import stripe
from django.conf import settings

from .base import PaymentAdapter


class StripeAdapter(PaymentAdapter):
    def __init__(self):
        stripe.api_key = settings.STRIPE_SECRET_KEY

    def create_payment(self, order):
        # Creates a Stripe Checkout Session
        session = stripe.checkout.Session.create(
            payment_method_types=['card'],
            line_items=[{
                'price_data': {
                    'currency': 'kes',
                    'product_data': {'name': f'Order {order.number}'},
                    'unit_amount': int(order.total * 100), # Stripe uses cents
                },
                'quantity': 1,
            }],
            mode='payment',
            success_url='http://localhost:8000/api/v1/orders/success/',
            cancel_url='http://localhost:8000/api/v1/orders/cancel/',
            client_reference_id=str(order.id)
        )
        return {"redirect_url": session.url, "reference": session.id}

    def verify_webhook(self, payload, signature):
        try:
            event = stripe.Webhook.construct_event(
                payload, signature, settings.STRIPE_WEBHOOK_SECRET
            )
            return True, event
        except ValueError:
            return False, "Invalid payload"
        except stripe.error.SignatureVerificationError:
            return False, "Invalid signature"