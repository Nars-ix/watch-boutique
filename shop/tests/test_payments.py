import json
from unittest.mock import patch
from django.test import TestCase, Client
from shop.models import Order, Payment, ShopSettings, Watch
from shop.services.orders import create_order


class PaymentWebhookTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.settings = ShopSettings.get_settings()
        self.settings.delivery_fee = 0
        self.settings.save()

        self.watch = Watch.objects.create(
            name="Nocturne",
            slug="nocturne",
            price=27000,
            gender="Homme",
            is_available=True,
        )

        self.order = create_order(
            customer_name="Koffi Mensah",
            customer_phone="01 40 51 19 67",
            district="Placodji",
            address="Face lagune",
            items_data=[{"slug": "nocturne", "name": "Nocturne", "qty": 1}],
            payment_method="en_ligne"
        )

        self.payment = Payment.objects.create(
            order=self.order,
            provider="fedapay",
            provider_ref="tx_test_12345",
            amount=27000,
            status="initie"
        )

    @patch("shop.services.payments.fedapay.FedaPayProvider.parse_webhook")
    @patch("shop.services.payments.fedapay.FedaPayProvider.verify")
    def test_valid_webhook_marks_order_as_paid_and_idempotence(self, mock_verify, mock_parse):
        # 1er passage : webhook valide
        mock_parse.return_value = (True, "tx_test_12345", {"id": "tx_test_12345"})
        mock_verify.return_value = {
            "status": "reussi",
            "amount": 27000,
            "currency": "XOF",
            "ref": self.order.ref,
        }

        resp = self.client.post(
            "/paiement/webhook/fedapay/",
            data=json.dumps({"id": "tx_test_12345"}),
            content_type="application/json"
        )
        self.assertEqual(resp.status_code, 200)

        self.order.refresh_from_db()
        self.payment.refresh_from_db()
        self.assertEqual(self.order.payment_status, "paye")
        self.assertEqual(self.order.order_status, "confirmee")
        self.assertEqual(self.payment.status, "reussi")
        initial_events_count = self.order.events.count()

        # 2e passage : rejoué (idempotence)
        resp2 = self.client.post(
            "/paiement/webhook/fedapay/",
            data=json.dumps({"id": "tx_test_12345"}),
            content_type="application/json"
        )
        self.assertEqual(resp2.status_code, 200)
        self.order.refresh_from_db()
        self.assertEqual(self.order.payment_status, "paye")
        # Aucun nouvel événement n'est créé lors du rejeu
        self.assertEqual(self.order.events.count(), initial_events_count)

    @patch("shop.services.payments.fedapay.FedaPayProvider.parse_webhook")
    @patch("shop.services.payments.fedapay.FedaPayProvider.verify")
    def test_webhook_different_amount_does_not_validate_order(self, mock_verify, mock_parse):
        mock_parse.return_value = (True, "tx_test_12345", {"id": "tx_test_12345"})
        # Montant renvoyé différent (ex. 15 000 au lieu de 27 000)
        mock_verify.return_value = {
            "status": "reussi",
            "amount": 15000,
            "currency": "XOF",
            "ref": self.order.ref,
        }

        resp = self.client.post(
            "/paiement/webhook/fedapay/",
            data=json.dumps({"id": "tx_test_12345"}),
            content_type="application/json"
        )
        self.assertEqual(resp.status_code, 400)

        self.order.refresh_from_db()
        self.payment.refresh_from_db()
        # La commande NE DOIT PAS être validée
        self.assertNotEqual(self.order.payment_status, "paye")
        self.assertEqual(self.payment.status, "echoue")

    @patch("shop.services.payments.fedapay.FedaPayProvider.parse_webhook")
    def test_invalid_signature_rejected(self, mock_parse):
        # Signature invalide
        mock_parse.return_value = (False, None, {})

        resp = self.client.post(
            "/paiement/webhook/fedapay/",
            data=json.dumps({"id": "tx_pirate"}),
            content_type="application/json"
        )
        self.assertEqual(resp.status_code, 400)
        self.order.refresh_from_db()
        self.assertNotEqual(self.order.payment_status, "paye")
