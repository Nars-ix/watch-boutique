from django.conf import settings
from .fake import FakePaymentProvider
from .fedapay import FedaPayProvider

def get_payment_provider(provider_name=None):
    """
    Renvoie l'instance du fournisseur de paiement configuré.
    """
    name = (provider_name or getattr(settings, 'PAYMENT_PROVIDER', 'fedapay')).lower()
    if name == 'fake':
        return FakePaymentProvider()
    return FedaPayProvider()
