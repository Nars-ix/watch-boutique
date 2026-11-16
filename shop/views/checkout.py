import json
import logging
from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_GET, require_http_methods, require_POST
from shop.models import Order, OrderEvent, ShopSettings
from shop.services.orders import create_order
from shop.services.payments import get_payment_provider

logger = logging.getLogger(__name__)


def get_client_ip(request):
    x_forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR")
    if x_forwarded_for:
        return x_forwarded_for.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR", "127.0.0.1")


@require_http_methods(["GET", "POST"])
def checkout_view(request):
    """
    Page de commande et traitement transactionnel de la création.
    """
    settings = ShopSettings.get_settings()

    if request.method == "GET":
        return render(request, "pages/checkout.html", {"shop_settings": settings})

    # Limitation de débit : 10 commandes par minute par IP
    ip = get_client_ip(request)
    cache_key = f"rate_limit_checkout_{ip}"
    request_count = cache.get(cache_key, 0)
    if request_count >= 10:
        return JsonResponse(
            {"success": False, "error": "Trop de tentatives de commande. Veuillez patienter une minute avant de réessayer."},
            status=429
        )
    cache.set(cache_key, request_count + 1, timeout=60)

    # Récupérer les données (JSON ou formulaire)
    is_json = request.content_type == "application/json"
    if is_json:
        try:
            data = json.loads(request.body.decode("utf-8"))
        except Exception:
            return JsonResponse({"success": False, "error": "Format JSON invalide."}, status=400)
    else:
        data = request.POST

    customer_name = data.get("name") or data.get("customer_name")
    customer_phone = data.get("phone") or data.get("customer_phone")
    customer_email = data.get("email") or data.get("customer_email") or ""
    district = data.get("district")
    address = data.get("address")
    note = data.get("note") or ""
    method = (data.get("method") or "pay").lower()
    payment_method = "whatsapp" if method == "whatsapp" else "en_ligne"

    raw_items = data.get("items")
    if isinstance(raw_items, str):
        try:
            items_data = json.loads(raw_items)
        except Exception:
            items_data = []
    else:
        items_data = raw_items or []

    try:
        order = create_order(
            customer_name=customer_name,
            customer_phone=customer_phone,
            district=district,
            address=address,
            items_data=items_data,
            customer_email=customer_email,
            note=note,
            payment_method=payment_method,
        )
    except ValidationError as e:
        error_msg = e.message if hasattr(e, "message") else ", ".join(e.messages)
        if is_json:
            return JsonResponse({"success": False, "error": error_msg}, status=400)
        return render(request, "pages/checkout.html", {"shop_settings": settings, "error": error_msg})
    except Exception as e:
        logger.exception("Erreur lors de la création de la commande : %s", e)
        if is_json:
            return JsonResponse({"success": False, "error": f"Erreur lors de la commande : {str(e)}"}, status=400)
        return render(request, "pages/checkout.html", {"shop_settings": settings, "error": str(e)})

    # Parcours en ligne
    if payment_method == "en_ligne":
        return_url = request.build_absolute_uri(reverse("order_status", args=[order.ref]))
        try:
            provider = get_payment_provider()
            payment, checkout_url = provider.initiate(order, return_url)
            if is_json:
                return JsonResponse({"success": True, "redirect_url": checkout_url, "order_ref": order.ref})
            return redirect(checkout_url)
        except Exception as e:
            logger.exception("Erreur lors de l'initiation du paiement : %s", e)
            order.payment_status = "echoue"
            order.save()
            OrderEvent.objects.create(order=order, label=f"Échec initiation paiement ({str(e)})")
            status_url = reverse("order_status", args=[order.ref])
            if is_json:
                return JsonResponse({"success": True, "redirect_url": status_url, "order_ref": order.ref})
            return redirect(status_url)

    # Parcours WhatsApp
    status_url = reverse("order_status", args=[order.ref])
    if is_json:
        return JsonResponse({"success": True, "redirect_url": status_url, "order_ref": order.ref})
    return redirect(status_url)


def order_status_view(request, ref):
    """
    Page d'état de la commande :
    4 états : paye, en_attente, echoue, whatsapp (à régler à la livraison).
    """
    settings = ShopSettings.get_settings()
    order = get_object_or_404(Order.objects.prefetch_related("items"), ref=ref)

    # Déterminer l'état affiché
    if order.payment_status == "paye":
        state_key = "paye"
    elif order.payment_method == "whatsapp" or order.payment_status == "a_regler":
        state_key = "whatsapp"
    elif order.payment_status == "echoue" or order.order_status == "annulee":
        state_key = "echec"
    else:
        state_key = "attente"

    # Message WhatsApp prérempli
    wa_message = f"Bonjour, je souhaite finaliser ma commande {order.ref} sur WhatsApp."
    clean_wa_number = settings.whatsapp_number

    context = {
        "shop_settings": settings,
        "order": order,
        "state_key": state_key,
        "wa_message": wa_message,
        "wa_url": f"https://wa.me/{clean_wa_number}?text={wa_message}",
    }
    return render(request, "pages/order_status.html", context)


@require_GET
def order_status_api(request, ref):
    """
    API JSON interrogée par la page de confirmation tant que l'état est en attente.
    """
    order = get_object_or_404(Order, ref=ref)
    return JsonResponse({
        "ref": order.ref,
        "payment_status": order.payment_status,
        "order_status": order.order_status,
        "payment_method": order.payment_method,
    })


@require_http_methods(["GET", "POST"])
def retry_payment_view(request, ref):
    """
    Réessayer le paiement en ligne sur la même commande sans créer de doublon.
    """
    order = get_object_or_404(Order, ref=ref)
    if order.payment_status == "paye":
        return redirect("order_status", ref=order.ref)

    order.payment_method = "en_ligne"
    order.payment_status = "en_attente"
    order.save()

    return_url = request.build_absolute_uri(reverse("order_status", args=[order.ref]))
    try:
        provider = get_payment_provider()
        payment, checkout_url = provider.initiate(order, return_url)
        OrderEvent.objects.create(order=order, label="Nouvelle tentative de paiement en ligne initiée")
        return redirect(checkout_url)
    except Exception as e:
        logger.exception("Erreur lors de la réitération du paiement : %s", e)
        order.payment_status = "echoue"
        order.save()
        return redirect("order_status", ref=order.ref)


@require_http_methods(["GET", "POST"])
def switch_to_whatsapp_view(request, ref):
    """
    Bascule la commande vers WhatsApp (paiement à la livraison) sans créer de doublon.
    """
    order = get_object_or_404(Order, ref=ref)
    if order.payment_status != "paye":
        order.payment_method = "whatsapp"
        order.payment_status = "a_regler"
        order.save()
        OrderEvent.objects.create(order=order, label="Bascule vers la commande WhatsApp (à régler à la livraison)")
    return redirect("order_status", ref=order.ref)
