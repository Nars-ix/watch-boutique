from django.core.management.base import BaseCommand
from shop.models import Watch, WatchColor, ShopSettings

class Command(BaseCommand):
    help = "Initialise les réglages et les 7 montres de démonstration sans photo (conforme aux règles du projet)."

    def handle(self, *args, **options):
        # Initialisation des réglages
        settings = ShopSettings.get_settings()
        settings.shop_name = "Chrono Bénin"
        settings.whatsapp_number = "2290140511967"
        settings.contact_email = "zomakpeezechiel@icloud.com"
        settings.tiktok_url = "https://www.tiktok.com/@brunozomakpe"
        settings.city = "Cotonou"
        settings.opening_hours = "7j/7, de 8h à 20h"
        settings.delivery_fee = 0
        settings.order_prefix = "CMD"
        settings.save()

        # Liste des 7 montres de démonstration
        watches_data = [
            {
                "name": "Aventure",
                "price": 25000,
                "gender": "Homme",
                "description": "Pour le sport et les sorties.",
                "is_new": True,
                "is_available": True,
                "position": 1,
            },
            {
                "name": "Classique",
                "price": 28000,
                "gender": "Mixte",
                "description": "Sobre, pour tous les jours.",
                "is_new": True,
                "is_available": True,
                "position": 2,
            },
            {
                "name": "Chronographe",
                "price": 32000,
                "gender": "Femme",
                "description": "Avec compteurs sur le cadran.",
                "is_new": True,
                "is_available": False,  # Indisponible
                "position": 3,
            },
            {
                "name": "L'Essentielle",
                "price": 22000,
                "gender": "Femme",
                "description": "Modèle féminin sobre et polyvalent.",
                "is_new": False,
                "is_available": True,
                "position": 4,
            },
            {
                "name": "Nocturne",
                "price": 27000,
                "gender": "Homme",
                "description": "Modèle masculin sobre et polyvalent.",
                "is_new": False,
                "is_available": True,
                "position": 5,
            },
            {
                "name": "Héritage",
                "price": 30000,
                "gender": "Mixte",
                "description": "Modèle mixte sobre et polyvalent.",
                "is_new": False,
                "is_available": True,
                "position": 6,
            },
            {
                "name": "Océane",
                "price": 24000,
                "gender": "Femme",
                "description": "Modèle féminin sobre et polyvalent.",
                "is_new": False,
                "is_available": False,  # Indisponible
                "position": 7,
            },
        ]

        colors_data = [
            ("Bleu nuit", "#14243D", 1),
            ("Noir", "#1A1A1A", 2),
            ("Acier", "#C9CDD1", 3),
            ("Or", "#C9A96A", 4),
        ]

        created_count = 0
        updated_count = 0

        for w_data in watches_data:
            watch, created = Watch.objects.update_or_create(
                name=w_data["name"],
                defaults={
                    "price": w_data["price"],
                    "gender": w_data["gender"],
                    "description": w_data["description"],
                    "is_new": w_data["is_new"],
                    "is_available": w_data["is_available"],
                    "position": w_data["position"],
                    "image": None,  # STRICTEMENT SANS AUCUNE PHOTO
                }
            )
            if created:
                created_count += 1
            else:
                updated_count += 1

            # Couleurs (4 par montre, sans photo)
            for c_name, c_hex, c_pos in colors_data:
                WatchColor.objects.update_or_create(
                    watch=watch,
                    name=c_name,
                    defaults={
                        "hex_color": c_hex,
                        "position": c_pos,
                        "image": None,  # STRICTEMENT SANS AUCUNE PHOTO
                    }
                )

        self.stdout.write(
            self.style.SUCCESS(
                f"Démo initialisée avec succès : {created_count} créées, {updated_count} mises à jour (7 montres au total, 4 couleurs chacune, 0 photo)."
            )
        )
