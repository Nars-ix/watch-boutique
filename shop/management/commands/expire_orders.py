from datetime import timedelta
from django.conf import settings
from django.core.management.base import BaseCommand
from django.utils import timezone
from shop.models import Order, OrderEvent, Payment

class Command(BaseCommand):
    help = "Vérifie et annule les commandes en ligne dont le délai de paiement a expiré."

    def handle(self, *args, **options):
        now = timezone.now()
        expiry_hours = getattr(settings, 'ORDER_EXPIRY_HOURS', 24)
        threshold = now - timedelta(hours=expiry_hours)

        # Commandes en attente de paiement en ligne expirées
        from django.db.models import Q
        expired_orders = Order.objects.filter(
            payment_method='en_ligne',
            payment_status='en_attente'
        ).filter(
            Q(expires_at__lte=now) |
            Q(expires_at__isnull=True, created_at__lte=threshold)
        )

        count = 0
        for order in expired_orders:
            order.order_status = 'annulee'
            order.payment_status = 'echoue'
            order.save()

            # Mettre à jour les paiements initiés en échoué
            order.payments.filter(status='initie').update(status='echoue')

            OrderEvent.objects.create(
                order=order,
                label=f"Commande annulée automatiquement (délai de paiement de {expiry_hours}h expiré)"
            )
            count += 1

        self.stdout.write(
            self.style.SUCCESS(f"{count} commande(s) expirée(s) annulée(s).")
        )
