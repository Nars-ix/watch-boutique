import uuid
from django.urls import reverse
from shop.models import Payment
from .base import BasePaymentProvider


class FakePaymentProvider(BasePaymentProvider):
    """
    Fournisseur de test / bac à sable local sans dépendance externe.
    Permet de simuler un paiement réussi ou échoué.
    """

    def initiate(self, order, return_url):
        tx_id = f"fake_{uuid.uuid4().hex[:12]}"
        payment = Payment.objects.create(
            order=order,
            provider="fake",
            provider_ref=tx_id,
            amount=order.total,
            status="initie",
            raw={"order_ref": order.ref, "return_url": return_url}
        )
        checkout_url = reverse("fake_payment_checkout", kwargs={"payment_id": payment.id})
        return payment, checkout_url

    def verify(self, transaction_id):
        payment = Payment.objects.filter(provider="fake", provider_ref=transaction_id).first()
        if not payment:
            return None
        return {
            "status": payment.status,
            "amount": payment.amount,
            "currency": "XOF",
            "ref": payment.order.ref,
        }

    def parse_webhook(self, request):
        import json
        try:
            data = json.loads(request.body.decode("utf-8"))
            tx_id = data.get("transaction_id") or data.get("id")
            return True, tx_id, data
        except Exception:
            return False, None, {}
