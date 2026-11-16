import hashlib
import hmac
import json
import logging
import requests
from django.conf import settings
from shop.models import Payment
from .base import BasePaymentProvider

logger = logging.getLogger(__name__)


class FedaPayProvider(BasePaymentProvider):
    """
    Implémentation officielle du fournisseur de paiement FedaPay.
    Gère l'environnement Sandbox et Live.
    """

    def __init__(self):
        self.secret_key = getattr(settings, 'FEDAPAY_SECRET_KEY', '')
        self.environment = getattr(settings, 'FEDAPAY_ENVIRONMENT', 'sandbox')
        self.webhook_secret = getattr(settings, 'FEDAPAY_WEBHOOK_SECRET', '')

        if self.environment == 'live':
            self.base_url = "https://api.fedapay.com/v1"
        else:
            self.base_url = "https://sandbox-api.fedapay.com/v1"

    def _headers(self):
        return {
            "Authorization": f"Bearer {self.secret_key}",
            "Content-Type": "application/json",
        }

    def initiate(self, order, return_url):
        clean_phone = order.customer_phone.replace(" ", "").replace("+", "")
        if clean_phone.startswith("229"):
            clean_phone = clean_phone[3:]

        names = order.customer_name.strip().split(" ", 1)
        firstname = names[0]
        lastname = names[1] if len(names) > 1 else ""

        payload = {
            "description": f"Commande {order.ref}",
            "amount": order.total,
            "currency": {"iso": "XOF"},
            "callback_url": return_url,
            "custom_metadata": {
                "order_ref": order.ref,
            },
            "customer": {
                "firstname": firstname,
                "lastname": lastname,
                "email": order.customer_email or "client@chronobenin.bj",
                "phone_number": {
                    "number": clean_phone,
                    "country": "bj",
                },
            },
        }

        # 1. Créer la transaction FedaPay
        resp = requests.post(
            f"{self.base_url}/transactions",
            headers=self._headers(),
            json=payload,
            timeout=20
        )
        resp.raise_for_status()
        data = resp.json()
        tx = data.get("v1/transaction") or data.get("transaction") or data
        tx_id = str(tx.get("id"))

        # 2. Générer le jeton de paiement pour la redirection
        token_resp = requests.post(
            f"{self.base_url}/transactions/{tx_id}/token",
            headers=self._headers(),
            timeout=20
        )
        token_resp.raise_for_status()
        token_data = token_resp.json()
        token = token_data.get("token")
        checkout_url = token_data.get("url")
        if not checkout_url and token:
            prefix = "sandbox-checkout" if self.environment == "sandbox" else "checkout"
            checkout_url = f"https://{prefix}.fedapay.com/{token}"

        # 3. Créer l'enregistrement Payment
        payment = Payment.objects.create(
            order=order,
            provider="fedapay",
            provider_ref=tx_id,
            amount=order.total,
            status="initie",
            raw={"tx": tx, "token": token_data, "return_url": return_url}
        )

        return payment, checkout_url

    def verify(self, transaction_id):
        """
        Interroge l'API FedaPay pour vérifier le statut réel, le montant et la devise.
        """
        try:
            resp = requests.get(
                f"{self.base_url}/transactions/{transaction_id}",
                headers=self._headers(),
                timeout=15
            )
            if resp.status_code != 200:
                logger.error(f"FedaPay verify error: {resp.status_code} - {resp.text}")
                return None

            data = resp.json()
            tx = data.get("v1/transaction") or data.get("transaction") or data

            fedapay_status = tx.get("status", "").lower()
            amount = int(tx.get("amount", 0))
            currency_obj = tx.get("currency") or {}
            currency = currency_obj.get("iso", "XOF") if isinstance(currency_obj, dict) else "XOF"

            custom_meta = tx.get("custom_metadata") or {}
            order_ref = custom_meta.get("order_ref", "")

            # Mapping statut
            if fedapay_status == "approved":
                internal_status = "reussi"
            elif fedapay_status in ("declined", "canceled", "failed"):
                internal_status = "echoue"
            else:
                internal_status = "en_attente"

            return {
                "status": internal_status,
                "amount": amount,
                "currency": currency,
                "ref": order_ref,
                "raw": tx,
            }
        except Exception as e:
            logger.exception(f"FedaPay verify exception: {e}")
            return None

    def parse_webhook(self, request):
        """
        Valide l'authenticité de la requête webhook FedaPay et extrait l'ID de transaction.
        """
        raw_body = request.body
        signature = request.headers.get("X-FEDAPAY-SIGNATURE") or request.META.get("HTTP_X_FEDAPAY_SIGNATURE")

        if self.webhook_secret and signature:
            # Vérification HMAC-SHA256 de la signature FedaPay
            expected = hmac.new(
                self.webhook_secret.encode("utf-8"),
                raw_body,
                hashlib.sha256
            ).hexdigest()
            if not hmac.compare_digest(signature, expected):
                # Également vérifier format t=timestamp,v1=signature
                valid = False
                for part in signature.split(","):
                    if part.startswith("v1="):
                        sig_val = part.split("=", 1)[1]
                        if hmac.compare_digest(sig_val, expected):
                            valid = True
                            break
                if not valid:
                    logger.warning("FedaPay webhook signature mismatch")
                    return False, None, {}

        try:
            payload = json.loads(raw_body.decode("utf-8"))
            # Le payload FedaPay peut contenir { "name": "transaction.approved", "entity": { ... } }
            entity = payload.get("entity") or payload.get("data") or payload
            tx_id = entity.get("id") or entity.get("transaction_id")
            if not tx_id:
                tx_id = payload.get("transaction_id") or payload.get("id")

            return True, str(tx_id), payload
        except Exception as e:
            logger.error(f"Failed to parse FedaPay webhook: {e}")
            return False, None, {}
