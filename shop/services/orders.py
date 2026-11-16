import re
from datetime import timedelta
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from shop.models import Order, OrderEvent, OrderItem, ShopSettings, Watch, WatchColor


def normalize_phone_number(raw_phone):
    """
    Normalise le numéro de téléphone béninois :
    - Accepte '01 40 51 19 67', '+229 01 40 51 19 67', '2290140511967'
    - Refuse l'ancien format à 8 chiffres avec message clair
    - Renvoie un numéro à 10 chiffres (ex. 0140511967)
    """
    if not raw_phone:
        raise ValidationError("Le numéro de téléphone est obligatoire.")

    cleaned = re.sub(r"[\s\-\.\(\)]", "", str(raw_phone))
    if cleaned.startswith("+229"):
        cleaned = cleaned[4:]
    elif cleaned.startswith("229"):
        cleaned = cleaned[3:]

    # Vérification ancien format à 8 chiffres
    if len(cleaned) == 8:
        raise ValidationError(
            "Depuis le 30 novembre 2024, les numéros béninois comportent 10 chiffres. "
            "Veuillez ajouter le préfixe 01 devant votre ancien numéro (ex. 01 40 51 19 67)."
        )

    if len(cleaned) != 10 or not cleaned.isdigit():
        raise ValidationError(
            "Numéro de téléphone invalide. Il doit comporter 10 chiffres (ex. 01 40 51 19 67)."
        )

    if not cleaned.startswith("01"):
        raise ValidationError(
            "Le numéro doit débuter par l'indicatif 01 (ex. 01 40 51 19 67)."
        )

    # Stocker sous forme lisible 10 chiffres : 01 40 51 19 67
    return f"{cleaned[:2]} {cleaned[2:4]} {cleaned[4:6]} {cleaned[6:8]} {cleaned[8:10]}"


def generate_order_ref():
    """
    Génère une référence unique de commande : CMD-26-000123
    """
    shop_settings = ShopSettings.get_settings()
    prefix = shop_settings.order_prefix or "CMD"
    year_short = timezone.now().strftime("%y")

    # Compter les commandes de l'année pour le compteur séquentiel
    count = Order.objects.filter(ref__startswith=f"{prefix}-{year_short}-").count() + 1
    ref = f"{prefix}-{year_short}-{count:06d}"
    # Sécurité en cas de collision rare
    while Order.objects.filter(ref=ref).exists():
        count += 1
        ref = f"{prefix}-{year_short}-{count:06d}"
    return ref


def create_order(
    customer_name,
    customer_phone,
    district,
    address,
    items_data,
    customer_email="",
    note="",
    payment_method="en_ligne"
):
    """
    Crée une commande de manière transactionnelle.
    LE SERVEUR EST LA SOURCE DE VÉRITÉ :
    - Les prix envoyés par le client sont ignorés
    - Les montres indisponibles sont formellement refusées
    - Noms et prix unitaires sont copiés sur OrderItem
    """
    customer_name = (customer_name or "").strip()
    if not customer_name:
        raise ValidationError("Le nom complet est obligatoire.")

    formatted_phone = normalize_phone_number(customer_phone)

    district = (district or "").strip()
    if not district:
        raise ValidationError("Le quartier ou la ville est obligatoire.")

    address = (address or "").strip()
    if not address:
        raise ValidationError("L'adresse ou repère de livraison est obligatoire.")

    if not items_data or not isinstance(items_data, list):
        raise ValidationError("Votre panier est vide.")

    shop_settings = ShopSettings.get_settings()
    delivery_fee = shop_settings.delivery_fee

    with transaction.atomic():
        subtotal = 0
        validated_items = []

        for item in items_data:
            # item contient: watch_id ou slug ou name, color_name, quantity
            watch_id = item.get("watch_id")
            watch_slug = item.get("slug")
            watch_name = item.get("name")
            color_name = item.get("color") or ""
            try:
                qty = int(item.get("qty", 1))
            except (ValueError, TypeError):
                qty = 1

            if qty < 1:
                continue
            if qty > 5:
                qty = 5

            watch = None
            if watch_id:
                watch = Watch.objects.filter(id=watch_id).first()
            elif watch_slug:
                watch = Watch.objects.filter(slug=watch_slug).first()
            elif watch_name:
                watch = Watch.objects.filter(name__iexact=watch_name.strip()).first()

            if not watch:
                raise ValidationError(f"L'article demandé '{watch_name or watch_slug}' n'existe plus.")

            if not watch.is_available:
                raise ValidationError(f"Le modèle '{watch.name}' n'est actuellement plus disponible.")

            unit_price = watch.price  # Prix officiel en base de données
            line_total = unit_price * qty
            subtotal += line_total

            validated_items.append({
                "watch": watch,
                "watch_name": watch.name,
                "color_name": color_name,
                "unit_price": unit_price,
                "quantity": qty,
                "line_total": line_total,
            })

        if not validated_items:
            raise ValidationError("Aucun article valide dans la commande.")

        total = subtotal + delivery_fee
        ref = generate_order_ref()

        expiry_hours = getattr(settings, 'ORDER_EXPIRY_HOURS', 24)
        expires_at = timezone.now() + timedelta(hours=expiry_hours) if payment_method == "en_ligne" else None

        payment_status = "en_attente" if payment_method == "en_ligne" else "a_regler"

        order = Order.objects.create(
            ref=ref,
            customer_name=customer_name,
            customer_phone=formatted_phone,
            customer_email=(customer_email or "").strip(),
            district=district,
            address=address,
            note=(note or "").strip(),
            subtotal=subtotal,
            delivery_fee=delivery_fee,
            total=total,
            payment_method=payment_method,
            payment_status=payment_status,
            order_status="nouvelle",
            expires_at=expires_at,
        )

        for v_item in validated_items:
            OrderItem.objects.create(
                order=order,
                watch=v_item["watch"],
                watch_name=v_item["watch_name"],
                color_name=v_item["color_name"],
                unit_price=v_item["unit_price"],
                quantity=v_item["quantity"],
                line_total=v_item["line_total"],
            )

        OrderEvent.objects.create(
            order=order,
            label=f"Commande créée ({'Paiement en ligne' if payment_method == 'en_ligne' else 'Commande WhatsApp'})"
        )

        return order
