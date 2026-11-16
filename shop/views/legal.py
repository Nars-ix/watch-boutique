from django.shortcuts import render
from django.contrib import messages
from shop.models import ShopSettings, Watch
from shop.data.brands import ALL_BRANDS

def terms_view(request):
    """Conditions générales de vente (modèle provisoire à faire valider par le client)."""
    settings = ShopSettings.get_settings()
    return render(request, "pages/legal/terms.html", {
        "shop_settings": settings,
        "title": "Conditions Générales de Vente",
    })

def privacy_view(request):
    """Politique de confidentialité (modèle provisoire à faire valider par le client)."""
    settings = ShopSettings.get_settings()
    return render(request, "pages/legal/privacy.html", {
        "shop_settings": settings,
        "title": "Politique de Confidentialité",
    })

def returns_view(request):
    """Politique de retours et remboursements (modèle provisoire à faire valider par le client)."""
    settings = ShopSettings.get_settings()
    return render(request, "pages/legal/returns.html", {
        "shop_settings": settings,
        "title": "Retours et Remboursements",
    })

def contact_view(request):
    """Page de contact dédiée."""
    settings = ShopSettings.get_settings()
    success = False
    if request.method == "POST":
        name = request.POST.get("name", "").strip()
        phone = request.POST.get("phone", "").strip()
        message = request.POST.get("message", "").strip()
        if name and (phone or message):
            success = True
            messages.success(request, f"Merci {name}, votre message a bien été transmis. Notre équipe vous recontactera rapidement.")
    
    return render(request, "pages/contact.html", {
        "shop_settings": settings,
        "title": "Contactez-nous",
        "success": success,
    })

def about_view(request):
    """Page À propos / Nos Atouts."""
    settings = ShopSettings.get_settings()
    total_watches = Watch.objects.count()
    return render(request, "pages/about.html", {
        "shop_settings": settings,
        "title": "Notre Maison & Nos Atouts",
        "brands": ALL_BRANDS,
        "brands_count": len(ALL_BRANDS),
        "total_watches": total_watches,
    })

def faq_view(request):
    """Page Foire aux Questions."""
    settings = ShopSettings.get_settings()
    return render(request, "pages/faq.html", {
        "shop_settings": settings,
        "title": "Foire Aux Questions (FAQ)",
    })
