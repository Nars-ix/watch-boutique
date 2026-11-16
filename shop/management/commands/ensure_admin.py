import os
from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model

class Command(BaseCommand):
    help = "Crée ou met à jour le superutilisateur admin à partir des variables d'environnement."

    def handle(self, *args, **options):
        User = get_user_model()
        username = os.environ.get("ADMIN_USERNAME", "admin")
        password = os.environ.get("ADMIN_PASSWORD", "admin12345")
        email = os.environ.get("ADMIN_EMAIL", "admin@chronobenin.bj")

        user, created = User.objects.get_or_create(username=username, defaults={"email": email, "is_staff": True, "is_superuser": True})
        user.set_password(password)
        user.is_staff = True
        user.is_superuser = True
        user.save()

        if created:
            self.stdout.write(self.style.SUCCESS(f"Superutilisateur '{username}' créé avec succès."))
        else:
            self.stdout.write(self.style.SUCCESS(f"Mot de passe mis à jour pour le superutilisateur '{username}'."))
