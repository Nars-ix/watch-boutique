import json
import logging
from django.core.mail import send_mail
from django.db import transaction
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods, require_POST
from shop.models import Order, OrderEvent, Payment, ShopSettings
from shop.services.payments import get_payment_provider

logger = logging.getLogger(__name__)


def send_seller_notification(order, subject_prefix="Paiement reçu"):
    """
    Envoie un e-mail au vendeur si SMTP est configuré.
    Ne bloque jamais le flux si l'envoi échoue.
    """
    settings = ShopSettings.get_settings()
    recipient = settings.contact_email
    if not recipient:
        return

    subject = f"[{settings.shop_name}] {subject_prefix} — Commande {order.ref}"
    items_text = "\n".join([f"- {it.quantity} × {it.watch_name} ({it.color_name}) : {it.line_total} FCFA" for it in order.items.all()])
    message = (
        f"Nouvelle notification de commande pour {settings.shop_name} !\n\n"
        f"Référence : {order.ref}\n"
        f"Statut paiement : {order.get_payment_status_display()}\n"
        f"Statut commande : {order.get_order_status_display()}\n"
        f"Total : {order.total} FCFA\n\n"
        f"Client : {order.customer_name}\n"
        f"Téléphone : {order.customer_phone}\n"
        f"E-mail : {order.customer_email or 'Non renseigné'}\n"
        f"Livraison : {order.district}, {order.address}\n"
        f"Note : {order.note or 'Aucune'}\n\n"
        f"Articles :\n{items_text}\n\n"
        f"Accéder à l'espace vendeur : /gestion/shop/order/{order.id}/change/\n"
    )

    try:
        send_mail(
            subject,
            message,
            settings.contact_email,
            [recipient],
            fail_silently=True
        )
    except Exception as e:
        logger.warning("Échec envoi e-mail notification vendeur : %s", e)


@csrf_exempt
@require_POST
def payment_webhook_view(request, provider):
    """
    Webhook universel de paiement :
    1. Parse & vérifie la signature/secret
    2. Revérifie la transaction par l'API du fournisseur (statut, montant, devise XOF, référence)
    3. Idempotent via select_for_update()
    4. Ignore si déjà payée
    5. Refuse si montant différent
    6. Met à jour Payment et Order, crée OrderEvent
    7. Répond vite 200 OK
    """
    payment_provider = get_payment_provider(provider)

    is_valid, transaction_id, raw_payload = payment_provider.parse_webhook(request)
    if not is_valid or not transaction_id:
        logger.warning(f"Webhook {provider} : signature ou payload invalide.")
        return HttpResponse("Signature invalide", status=400)

    # REVÉRIFICATION PAR L'API DU FOURNISSEUR
    verified_data = payment_provider.verify(transaction_id)
    if not verified_data:
        logger.error(f"Impossible de vérifier la transaction {transaction_id} auprès de l'API {provider}.")
        return HttpResponse("Vérification échouée", status=400)

    verified_status = verified_data.get("status")
    verified_amount = verified_data.get("amount")
    verified_currency = verified_data.get("currency")
    order_ref = verified_data.get("ref")

    if verified_currency != "XOF":
        logger.warning(f"Devise non reconnue : {verified_currency} pour transaction {transaction_id}")
        return HttpResponse("Devise invalide", status=400)

    # Retrouver le Payment ou la commande
    with transaction.atomic():
        payment = Payment.objects.select_for_update().filter(
            provider=provider,
            provider_ref=transaction_id
        ).first()

        if not payment and order_ref:
            order = Order.objects.select_for_update().filter(ref=order_ref).first()
            if order:
                payment = Payment.objects.create(
                    order=order,
                    provider=provider,
                    provider_ref=transaction_id,
                    amount=verified_amount,
                    status="initie",
                    raw=raw_payload,
                )

        if not payment:
            logger.error(f"Aucun paiement ni commande trouvée pour transaction {transaction_id} (ref={order_ref})")
            return HttpResponse("Commande introuvable", status=404)

        order = Order.objects.select_for_update().filter(id=payment.order_id).first()

        # Idempotence : ignorer gentiment si déjà payée
        if order.payment_status == "paye":
            return JsonResponse({"status": "already_paid"}, status=200)

        # Vérification stricte du montant
        if verified_amount != order.total:
            logger.error(
                f"Fraude ou incohérence de montant détectée pour commande {order.ref} : attendu {order.total}, reçu {verified_amount}"
            )
            payment.status = "echoue"
            payment.raw = raw_payload
            payment.save()
            OrderEvent.objects.create(
                order=order,
                label=f"Paiement rejeté : montant reçu {verified_amount} FCFA différent du total attendu ({order.total} FCFA)"
            )
            return HttpResponse("Montant incorrect", status=400)

        # Mettre à jour selon statut vérifié
        if verified_status == "reussi":
            payment.status = "reussi"
            payment.raw = raw_payload
            payment.save()

            order.payment_status = "paye"
            order.order_status = "confirmee"
            order.save()

            OrderEvent.objects.create(order=order, label=f"Paiement validé par webhook {provider} ({payment.provider_ref})")
            send_seller_notification(order, subject_prefix="Paiement en ligne validé")

        elif verified_status in ("echoue", "annule"):
            payment.status = verified_status
            payment.raw = raw_payload
            payment.save()

            order.payment_status = "echoue"
            order.save()

            OrderEvent.objects.create(order=order, label=f"Échec de paiement notifié par {provider} ({payment.provider_ref})")

    return JsonResponse({"status": "ok"}, status=200)


@require_http_methods(["GET", "POST"])
def fake_payment_simulation_view(request, payment_id):
    """
    Interface locale de simulation de paiement pour tests et développement.
    """
    payment = get_object_or_404(Payment, id=payment_id)
    order = payment.order

    if request.method == "POST":
        action = request.POST.get("action")
        if action == "success":
            payment.status = "reussi"
            payment.save()

            order.payment_status = "paye"
            order.order_status = "confirmee"
            order.save()

            OrderEvent.objects.create(order=order, label=f"Paiement simulé avec succès (FakeProvider)")
            send_seller_notification(order, subject_prefix="Paiement test réussi")
        else:
            payment.status = "echoue"
            payment.save()

            order.payment_status = "echoue"
            order.save()

            OrderEvent.objects.create(order=order, label="Paiement simulé échoué (FakeProvider)")

        return redirect("order_status", ref=order.ref)

    return render(request, "pages/fake_payment.html", {
        "payment": payment,
        "order": order,
    })
