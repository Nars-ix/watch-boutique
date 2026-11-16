import io
import os
from PIL import Image
from django.core.files.base import ContentFile
from django.core.validators import RegexValidator
from django.db import models
from django.utils.text import slugify


def resize_image_preserving_transparency(image_field, max_size=1200):
    """
    Redimensionne une image à max_size px max tout en préservant le canal alpha / transparence.
    """
    if not image_field:
        return
    try:
        img = Image.open(image_field)
        # Format d'origine ou PNG si transparence
        has_alpha = img.mode in ('RGBA', 'LA') or (img.mode == 'P' and 'transparency' in img.info)
        img_format = 'PNG' if has_alpha else (img.format or 'JPEG')

        if img.width > max_size or img.height > max_size:
            img.thumbnail((max_size, max_size), Image.Resampling.LANCZOS)
            output = io.BytesIO()
            if img_format == 'PNG':
                img.save(output, format='PNG', optimize=True)
            else:
                if img.mode != 'RGB':
                    img = img.convert('RGB')
                img.save(output, format=img_format, quality=90, optimize=True)
            output.seek(0)
            filename = os.path.basename(image_field.name)
            image_field.save(filename, ContentFile(output.read()), save=False)
    except Exception:
        pass


class ShopSettings(models.Model):
    """
    Réglages généraux de la boutique (ligne unique).
    """
    shop_name = models.CharField(
        max_length=100,
        default="Chrono Bénin",
        verbose_name="Nom de la boutique",
        help_text="Nom affiché publiquement sur le site et dans les messages."
    )
    logo = models.ImageField(
        upload_to="logo/",
        blank=True,
        null=True,
        verbose_name="Logo personnalisé",
        help_text="Facultatif. Format SVG ou PNG transparent recommandé."
    )
    whatsapp_number = models.CharField(
        max_length=15,
        default="2290140511967",
        validators=[
            RegexValidator(
                regex=r"^[0-9]{10,15}$",
                message="Le numéro WhatsApp doit comporter entre 10 et 15 chiffres sans espaces ni le signe +."
            )
        ],
        verbose_name="Numéro WhatsApp",
        help_text="Format international sans + (ex. 2290140511967 pour le Bénin)."
    )
    contact_email = models.EmailField(
        default="zomakpeezechiel@icloud.com",
        verbose_name="E-mail de contact",
        help_text="Adresse e-mail affichée et utilisée pour les notifications."
    )
    tiktok_url = models.URLField(
        default="https://www.tiktok.com/@brunozomakpe",
        verbose_name="Lien TikTok",
        help_text="Lien vers le compte TikTok de la boutique."
    )
    city = models.CharField(
        max_length=100,
        default="Cotonou",
        verbose_name="Ville",
        help_text="Ville principale de la boutique."
    )
    opening_hours = models.CharField(
        max_length=100,
        default="7j/7, de 8h à 20h",
        verbose_name="Horaires d'ouverture",
        help_text="Horaires de disponibilité de l'équipe."
    )
    delivery_fee = models.PositiveIntegerField(
        default=0,
        verbose_name="Frais de livraison (FCFA)",
        help_text="Montant en FCFA. 0 signifie livraison offerte."
    )
    order_prefix = models.CharField(
        max_length=10,
        default="CMD",
        verbose_name="Préfixe des commandes",
        help_text="Préfixe utilisé pour les numéros de commande (ex. CMD)."
    )

    class Meta:
        verbose_name = "Réglages de la boutique"
        verbose_name_plural = "Réglages de la boutique"

    def __str__(self):
        return self.shop_name

    @classmethod
    def get_settings(cls):
        obj, created = cls.objects.get_or_create(id=1)
        return obj

    @property
    def formatted_whatsapp(self):
        """Affiche le numéro avec des espaces : +229 01 40 51 19 67"""
        s = self.whatsapp_number
        if s.startswith("229") and len(s) == 13:
            return f"+229 {s[3:5]} {s[5:7]} {s[7:9]} {s[9:11]} {s[11:13]}"
        return f"+{s}"


class Watch(models.Model):
    GENDER_CHOICES = [
        ("Homme", "Homme"),
        ("Femme", "Femme"),
        ("Mixte", "Mixte"),
    ]

    name = models.CharField(
        max_length=100,
        unique=True,
        verbose_name="Nom de la montre",
        help_text="Nom unique du modèle (ex. Aventure, Nocturne)."
    )
    slug = models.SlugField(
        max_length=120,
        unique=True,
        blank=True,
        verbose_name="Identifiant URL (slug)",
        help_text="Généré automatiquement à partir du nom."
    )
    price = models.PositiveIntegerField(
        verbose_name="Prix (FCFA)",
        help_text="Prix entier en FCFA (ex. 25000)."
    )
    gender = models.CharField(
        max_length=10,
        choices=GENDER_CHOICES,
        default="Mixte",
        verbose_name="Catégorie",
        help_text="Homme, Femme ou Mixte."
    )
    is_available = models.BooleanField(
        default=True,
        verbose_name="Disponible",
        help_text="Cochez pour permettre l'achat de la montre."
    )
    is_new = models.BooleanField(
        default=False,
        verbose_name="Nouveauté",
        help_text="Affichée dans la section 'Nos nouveautés' de l'accueil (3 max)."
    )
    image = models.ImageField(
        upload_to="watches/",
        blank=True,
        null=True,
        verbose_name="Photo principale",
        help_text="PNG fond transparent conseillé, 600×840 px min, 2 Mo max."
    )
    description = models.CharField(
        max_length=90,
        blank=True,
        verbose_name="Description courte",
        help_text="90 caractères maximum (ex. Sobre, pour tous les jours)."
    )
    position = models.PositiveIntegerField(
        default=0,
        verbose_name="Position / Ordre",
        help_text="Ordre d'affichage (les plus petits en premier)."
    )

    class Meta:
        verbose_name = "Montre"
        verbose_name_plural = "Montres"
        ordering = ["position", "name"]

    def __str__(self):
        return f"{self.name} ({self.price} FCFA)"

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        # Supprimer l'ancienne photo si remplacée
        if self.pk:
            old_watch = Watch.objects.filter(pk=self.pk).first()
            if old_watch and old_watch.image and old_watch.image != self.image:
                try:
                    if os.path.isfile(old_watch.image.path):
                        os.remove(old_watch.image.path)
                except Exception:
                    pass
        super().save(*args, **kwargs)
        if self.image:
            resize_image_preserving_transparency(self.image)

    def delete(self, *args, **kwargs):
        if self.image:
            try:
                if os.path.isfile(self.image.path):
                    os.remove(self.image.path)
            except Exception:
                pass
        super().delete(*args, **kwargs)


class WatchColor(models.Model):
    watch = models.ForeignKey(
        Watch,
        on_delete=models.CASCADE,
        related_name="colors",
        verbose_name="Montre"
    )
    name = models.CharField(
        max_length=50,
        verbose_name="Nom de la couleur",
        help_text="Ex. Bleu nuit, Noir, Acier, Or."
    )
    hex_color = models.CharField(
        max_length=7,
        verbose_name="Code couleur hexadécimal",
        help_text="Ex. #14243D, #1A1A1A, #C9CDD1, #C9A96A."
    )
    image = models.ImageField(
        upload_to="watch_colors/",
        blank=True,
        null=True,
        verbose_name="Photo dans cette couleur",
        help_text="Photo de la montre dans cette déclinaison (PNG transparent conseillé)."
    )
    position = models.PositiveIntegerField(
        default=0,
        verbose_name="Position",
        help_text="Ordre d'affichage des couleurs."
    )

    class Meta:
        verbose_name = "Couleur de montre"
        verbose_name_plural = "Couleurs de montres"
        ordering = ["position", "id"]

    def __str__(self):
        return f"{self.watch.name} — {self.name}"

    def save(self, *args, **kwargs):
        if self.pk:
            old = WatchColor.objects.filter(pk=self.pk).first()
            if old and old.image and old.image != self.image:
                try:
                    if os.path.isfile(old.image.path):
                        os.remove(old.image.path)
                except Exception:
                    pass
        super().save(*args, **kwargs)
        if self.image:
            resize_image_preserving_transparency(self.image)

    def delete(self, *args, **kwargs):
        if self.image:
            try:
                if os.path.isfile(self.image.path):
                    os.remove(self.image.path)
            except Exception:
                pass
        super().delete(*args, **kwargs)


class Order(models.Model):
    PAYMENT_METHOD_CHOICES = [
        ("en_ligne", "En ligne"),
        ("whatsapp", "WhatsApp"),
    ]

    PAYMENT_STATUS_CHOICES = [
        ("a_regler", "À régler"),
        ("en_attente", "En attente"),
        ("paye", "Payé"),
        ("echoue", "Échoué"),
        ("rembourse", "Remboursé"),
    ]

    ORDER_STATUS_CHOICES = [
        ("nouvelle", "Nouvelle"),
        ("confirmee", "Confirmée"),
        ("livree", "Livrée"),
        ("annulee", "Annulée"),
    ]

    ref = models.CharField(
        max_length=30,
        unique=True,
        verbose_name="Référence",
        help_text="Ex. CMD-26-000123"
    )
    customer_name = models.CharField(max_length=150, verbose_name="Nom complet")
    customer_phone = models.CharField(
        max_length=20,
        verbose_name="Téléphone",
        help_text="10 chiffres au format béninois (01...)."
    )
    customer_email = models.EmailField(blank=True, verbose_name="E-mail")
    district = models.CharField(max_length=100, verbose_name="Quartier ou ville")
    address = models.TextField(verbose_name="Adresse ou repère")
    note = models.TextField(blank=True, verbose_name="Précision livraison")

    subtotal = models.PositiveIntegerField(default=0, verbose_name="Sous-total (FCFA)")
    delivery_fee = models.PositiveIntegerField(default=0, verbose_name="Frais de livraison (FCFA)")
    total = models.PositiveIntegerField(default=0, verbose_name="Total (FCFA)")

    payment_method = models.CharField(
        max_length=20,
        choices=PAYMENT_METHOD_CHOICES,
        default="en_ligne",
        verbose_name="Méthode de paiement"
    )
    payment_status = models.CharField(
        max_length=20,
        choices=PAYMENT_STATUS_CHOICES,
        default="a_regler",
        verbose_name="Statut du paiement"
    )
    order_status = models.CharField(
        max_length=20,
        choices=ORDER_STATUS_CHOICES,
        default="nouvelle",
        verbose_name="Statut de la commande"
    )

    expires_at = models.DateTimeField(null=True, blank=True, verbose_name="Expire à")
    admin_note = models.TextField(blank=True, verbose_name="Note administrateur")

    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Date de création")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Dernière modification")

    class Meta:
        verbose_name = "Commande"
        verbose_name_plural = "Commandes"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.ref} — {self.customer_name} ({self.total} FCFA)"


class OrderItem(models.Model):
    order = models.ForeignKey(
        Order,
        on_delete=models.CASCADE,
        related_name="items",
        verbose_name="Commande"
    )
    watch = models.ForeignKey(
        Watch,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="order_items",
        verbose_name="Montre"
    )
    watch_name = models.CharField(max_length=100, verbose_name="Nom de la montre")
    color_name = models.CharField(max_length=50, blank=True, verbose_name="Couleur")
    unit_price = models.PositiveIntegerField(verbose_name="Prix unitaire (FCFA)")
    quantity = models.PositiveSmallIntegerField(default=1, verbose_name="Quantité")
    line_total = models.PositiveIntegerField(verbose_name="Total ligne (FCFA)")

    class Meta:
        verbose_name = "Ligne de commande"
        verbose_name_plural = "Lignes de commande"

    def __str__(self):
        return f"{self.quantity} × {self.watch_name} ({self.color_name}) - {self.line_total} FCFA"


class Payment(models.Model):
    STATUS_CHOICES = [
        ("initie", "Initié"),
        ("reussi", "Réussi"),
        ("echoue", "Échoué"),
        ("annule", "Annulé"),
    ]

    order = models.ForeignKey(
        Order,
        on_delete=models.CASCADE,
        related_name="payments",
        verbose_name="Commande"
    )
    provider = models.CharField(max_length=50, verbose_name="Fournisseur")
    provider_ref = models.CharField(max_length=100, verbose_name="Réf. fournisseur")
    amount = models.PositiveIntegerField(verbose_name="Montant (FCFA)")
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="initie",
        verbose_name="Statut"
    )
    raw = models.JSONField(default=dict, blank=True, verbose_name="Données brutes")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Date")

    class Meta:
        verbose_name = "Paiement"
        verbose_name_plural = "Paiements"
        unique_together = ("provider", "provider_ref")
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.provider} ({self.provider_ref}) : {self.status}"


class OrderEvent(models.Model):
    order = models.ForeignKey(
        Order,
        on_delete=models.CASCADE,
        related_name="events",
        verbose_name="Commande"
    )
    label = models.CharField(max_length=255, verbose_name="Événement")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Date")

    class Meta:
        verbose_name = "Événement de commande"
        verbose_name_plural = "Événements de commande"
        ordering = ["created_at"]

    def __str__(self):
        return f"{self.order.ref} - {self.label} ({self.created_at.strftime('%d/%m/%Y %H:%M')})"
