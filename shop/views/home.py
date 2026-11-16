from django.shortcuts import render
from shop.data.brands import BRAND_ROWS, ALL_BRANDS
from shop.models import Watch, WatchColor, ShopSettings

def home_view(request):
    """
    Page d'accueil : Hero, Marques défilantes, Nouveautés, Mosaïque couleurs, Atouts, 8 premières montres.
    """
    settings = ShopSettings.get_settings()

    # Nouveautés : montres is_new=True (3 max)
    new_arrivals = Watch.objects.filter(is_new=True).order_by("position", "name")[:3]

    # Boutique accueil : 8 premières montres
    featured_watches = Watch.objects.all().order_by("position", "name")[:8]

    # Mosaïque couleurs : extraire des couleurs de WatchColor avec photos réelles
    colors_qs = WatchColor.objects.select_related("watch").exclude(image="").order_by("position", "id")
    unique_colors = []
    seen_hex = set()
    for c in colors_qs:
        if c.hex_color not in seen_hex:
            unique_colors.append(c)
            seen_hex.add(c.hex_color)

    # Chiffres réels calculés
    brands_count = len(ALL_BRANDS)
    categories_count = 3  # Homme, Femme, Mixte

    context = {
        "shop_settings": settings,
        "brand_rows": BRAND_ROWS,
        "new_arrivals": new_arrivals,
        "featured_watches": featured_watches,
        "colors": unique_colors,
        "brands_count": brands_count,
        "categories_count": categories_count,
    }
    return render(request, "pages/home.html", context)
