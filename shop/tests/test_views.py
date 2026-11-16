from django.test import TestCase, Client
from django.urls import reverse
from shop.models import Watch, WatchColor, ShopSettings


class ViewTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.settings = ShopSettings.get_settings()
        self.settings.shop_name = "Chrono Bénin"
        self.settings.save()

        self.watch1 = Watch.objects.create(
            name="Aventure",
            slug="aventure",
            price=25000,
            gender="Homme",
            description="Pour le sport.",
            is_available=True,
            is_new=True,
            position=1
        )
        self.watch2 = Watch.objects.create(
            name="Chronographe",
            slug="chronographe",
            price=32000,
            gender="Femme",
            description="Compteurs cadran.",
            is_available=False,  # Indisponible
            is_new=True,
            position=2
        )

    def test_home_page_status_200(self):
        response = self.client.get(reverse("home"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.settings.shop_name)
        self.assertContains(response, "Aventure")

    def test_shop_page_status_200(self):
        response = self.client.get(reverse("shop"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Aventure")
        self.assertContains(response, "Chronographe")

    def test_shop_filters_category(self):
        # Filtre Homme
        response = self.client.get(reverse("shop") + "?cat=Homme")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Aventure")
        self.assertNotContains(response, "Chronographe")

    def test_shop_filters_dispo(self):
        # Filtre Disponibles seulement
        response = self.client.get(reverse("shop") + "?dispo=1")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Aventure")
        self.assertNotContains(response, "Chronographe")

    def test_shop_filters_query(self):
        # Recherche par mot clé
        response = self.client.get(reverse("shop") + "?q=sport")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Aventure")
        self.assertNotContains(response, "Chronographe")

    def test_shop_filters_sort(self):
        # Tri prix croissant
        response = self.client.get(reverse("shop") + "?tri=prix_asc")
        self.assertEqual(response.status_code, 200)
        watches = list(response.context["page_obj"].object_list)
        self.assertEqual(watches[0], self.watch1)
        self.assertEqual(watches[1], self.watch2)

    def test_product_page_200(self):
        response = self.client.get(reverse("product", kwargs={"slug": "aventure"}))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Aventure")
        self.assertContains(response, "Payer maintenant")

    def test_product_page_404_unknown_slug(self):
        response = self.client.get(reverse("product", kwargs={"slug": "inconnu-999"}))
        self.assertEqual(response.status_code, 404)

    def test_unavailable_watch_has_no_add_button(self):
        # Sur la fiche d'une montre indisponible
        response = self.client.get(reverse("product", kwargs={"slug": "chronographe"}))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Modèle actuellement indisponible")
        self.assertNotContains(response, "Payer maintenant")
        self.assertNotContains(response, 'data-add data-name="Chronographe"')
