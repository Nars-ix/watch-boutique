from datetime import timedelta
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.test import TestCase, Client, override_settings
from django.utils import timezone
from shop.models import Order, OrderItem, ShopSettings, Watch
from shop.services.orders import create_order, normalize_phone_number


@override_settings(PAYMENT_PROVIDER="fake")
class OrderTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.settings = ShopSettings.get_settings()
        self.settings.delivery_fee = 1000
        self.settings.save()

        self.watch_available = Watch.objects.create(
            name="Nocturne",
            slug="nocturne",
            price=27000,
            gender="Homme",
            is_available=True,
        )
        self.watch_unavailable = Watch.objects.create(
            name="Océane",
            slug="oceane",
            price=24000,
            gender="Femme",
            is_available=False,
        )

    def test_phone_normalization_valid(self):
        # 10 chiffres directs
        self.assertEqual(normalize_phone_number("0140511967"), "01 40 51 19 67")
        # Format international +229
        self.assertEqual(normalize_phone_number("+229 01 40 51 19 67"), "01 40 51 19 67")
        self.assertEqual(normalize_phone_number("2290140511967"), "01 40 51 19 67")

    def test_phone_normalization_rejects_8_digits(self):
        # Format à 8 chiffres refusé avec message clair
        with self.assertRaises(ValidationError) as ctx:
            normalize_phone_number("40511967")
        self.assertIn("Depuis le 30 novembre 2024", str(ctx.exception))

    def test_browser_prices_ignored_and_order_created_with_db_prices(self):
        # Le client envoie un faux prix à 50 FCFA
        client_items = [
            {
                "slug": "nocturne",
                "name": "Nocturne",
                "color": "Noir",
                "qty": 2,
                "price": 50,  # Faux prix envoyé par le navigateur
            }
        ]

        order = create_order(
            customer_name="Ablawa Dossou",
            customer_phone="01 40 51 19 67",
            district="Cadjehoun",
            address="Face Pharmacie",
            items_data=client_items,
            payment_method="en_ligne"
        )

        # Le vrai prix en base est 27 000 FCFA
        item = order.items.first()
        self.assertEqual(item.unit_price, 27000)
        self.assertEqual(item.line_total, 54000)
        self.assertEqual(order.subtotal, 54000)
        self.assertEqual(order.delivery_fee, 1000)
        self.assertEqual(order.total, 55000)

        # Vérifier la copie des données
        self.assertEqual(item.watch_name, "Nocturne")
        self.assertEqual(item.color_name, "Noir")

    def test_unavailable_watch_rejected_at_checkout(self):
        client_items = [
            {"slug": "oceane", "name": "Océane", "qty": 1}
        ]
        with self.assertRaises(ValidationError) as ctx:
            create_order(
                customer_name="Ablawa Dossou",
                customer_phone="01 40 51 19 67",
                district="Cadjehoun",
                address="Face Pharmacie",
                items_data=client_items,
                payment_method="en_ligne"
            )
        self.assertIn("plus disponible", str(ctx.exception))

    def test_retry_and_switch_to_whatsapp_on_same_order(self):
        client_items = [{"slug": "nocturne", "name": "Nocturne", "qty": 1}]
        order = create_order(
            customer_name="Marc Houngbo",
            customer_phone="01 40 51 19 67",
            district="Akpakpa",
            address="Carrefour PK3",
            items_data=client_items,
            payment_method="en_ligne"
        )
        initial_order_id = order.id
        initial_order_ref = order.ref
        self.assertEqual(order.payment_method, "en_ligne")
        self.assertEqual(order.payment_status, "en_attente")

        # Bascule vers WhatsApp sur la même commande
        resp = self.client.get(f"/commande/{order.ref}/whatsapp/")
        self.assertEqual(resp.status_code, 302)

        order.refresh_from_db()
        self.assertEqual(order.id, initial_order_id)
        self.assertEqual(order.ref, initial_order_ref)
        self.assertEqual(order.payment_method, "whatsapp")
        self.assertEqual(order.payment_status, "a_regler")

        # Réessayer en ligne sur la même commande
        resp2 = self.client.get(f"/commande/{order.ref}/reessayer/")
        self.assertEqual(resp2.status_code, 302)

        order.refresh_from_db()
        self.assertEqual(order.id, initial_order_id)
        self.assertEqual(order.payment_method, "en_ligne")
        self.assertEqual(order.payment_status, "en_attente")

    def test_order_expiration_command(self):
        # Créer une commande expirée
        client_items = [{"slug": "nocturne", "name": "Nocturne", "qty": 1}]
        order = create_order(
            customer_name="Client Retard",
            customer_phone="01 40 51 19 67",
            district="Cotonou",
            address="Rue 12",
            items_data=client_items,
            payment_method="en_ligne"
        )
        # Forcer la date d'expiration dans le passé
        order.expires_at = timezone.now() - timedelta(hours=1)
        order.save()

        # Exécuter la commande de gestion expire_orders
        call_command("expire_orders")

        order.refresh_from_db()
        self.assertEqual(order.order_status, "annulee")
        self.assertEqual(order.payment_status, "echoue")
