from datetime import datetime
from .models import ShopSettings

def shop_context(request):
    """
    Fournit les réglages généraux de la boutique à tous les templates.
    Le nom de la boutique n'est jamais écrit en dur.
    """
    settings = ShopSettings.get_settings()
    return {
        'shop_settings': settings,
        'current_year': datetime.now().year,
    }
