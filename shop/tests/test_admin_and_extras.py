from django.test import TestCase, Client
from shop.templatetags.shop_extras import fcfa


class AdminAndExtrasTests(TestCase):
    def setUp(self):
        self.client = Client()

    def test_unauthenticated_visitor_redirected_to_login_on_admin(self):
        # /gestion/ renvoie un visiteur non connecté vers la page de connexion
        response = self.client.get("/gestion/")
        self.assertEqual(response.status_code, 302)
        self.assertIn("/gestion/login/", response.url)

    def test_fcfa_filter_formats_numbers_correctly(self):
        # 27000 -> 27 000 FCFA
        self.assertEqual(fcfa(27000), "27 000 FCFA")
        self.assertEqual(fcfa("27000"), "27 000 FCFA")
        self.assertEqual(fcfa(0), "0 FCFA")
        self.assertEqual(fcfa(1250000), "1 250 000 FCFA")
