from django.core.paginator import Paginator
from django.db.models import Q
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, render
from shop.models import Watch, WatchColor, ShopSettings

def shop_view(request):
    """
    Page boutique : filtrage, recherche, tri côté serveur, pagination de 24.
    Paramètres GET : cat (Homme, Femme, Mixte), q (recherche), dispo (1), tri (prix_asc, prix_desc, nouveaute, nom_asc).
    """
    settings = ShopSettings.get_settings()
    queryset = Watch.objects.all().prefetch_related("colors")

    cat = request.GET.get("cat", "").strip()
    if cat in ("Homme", "Femme", "Mixte"):
        queryset = queryset.filter(gender=cat)

    q = request.GET.get("q", "").strip()
    if q:
        queryset = queryset.filter(Q(name__icontains=q) | Q(description__icontains=q))

    dispo = request.GET.get("dispo", "").strip()
    if dispo in ("1", "true", "on", "oui"):
        queryset = queryset.filter(is_available=True)

    tri = request.GET.get("tri", "").strip()
    if tri == "prix_asc":
        queryset = queryset.order_by("price", "position")
    elif tri == "prix_desc":
        queryset = queryset.order_by("-price", "position")
    elif tri == "nouveaute":
        queryset = queryset.order_by("-is_new", "position", "name")
    elif tri == "nom_asc":
        queryset = queryset.order_by("name")
    else:
        queryset = queryset.order_by("position", "name")

    total_count = queryset.count()

    paginator = Paginator(queryset, 24)
    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)

    context = {
        "shop_settings": settings,
        "page_obj": page_obj,
        "watches": page_obj.object_list,
        "total_count": total_count,
        "current_cat": cat or "Tous",
        "current_q": q,
        "current_dispo": dispo in ("1", "true", "on", "oui"),
        "current_tri": tri,
    }
    return render(request, "pages/shop.html", context)


def product_detail_view(request, slug):
    """
    Page produit : grande carte blanche arrondie, photo principale, déclinaisons couleurs, volets dépliables.
    """
    settings = ShopSettings.get_settings()
    watch = get_object_or_404(Watch.objects.prefetch_related("colors"), slug=slug)

    # Couleurs du modèle
    colors = list(watch.colors.all().order_by("position", "id"))

    # Autres modèles (4 max)
    other_watches = Watch.objects.exclude(id=watch.id).order_by("position", "name")[:4]

    context = {
        "shop_settings": settings,
        "watch": watch,
        "colors": colors,
        "other_watches": other_watches,
    }
    return render(request, "pages/product.html", context)


def catalog_api_view(request):
    """
    Endpoint JSON léger pour alimenter le front React (Boutique & Galerie d'accueil).
    """
    if request.method == "OPTIONS":
        resp = HttpResponse(status=204)
        resp["Access-Control-Allow-Origin"] = "*"
        resp["Access-Control-Allow-Methods"] = "GET, OPTIONS"
        resp["Access-Control-Allow-Headers"] = "Content-Type"
        return resp

    watches = Watch.objects.all().prefetch_related("colors").order_by("position", "name")
    data = []
    for w in watches:
        colors_data = [
            {
                "id": c.id,
                "watch_id": w.id,
                "name": c.name,
                "hex_color": c.hex_color,
                "image": c.image.url if c.image else None,
                "position": c.position,
            }
            for c in w.colors.all().order_by("position", "id")
        ]
        data.append(
            {
                "id": w.id,
                "name": w.name,
                "slug": w.slug,
                "price": w.price,
                "gender": w.gender,
                "is_available": w.is_available,
                "is_new": w.is_new,
                "image": w.image.url if w.image else None,
                "description": w.description,
                "position": w.position,
                "colors": colors_data,
            }
        )

    resp = JsonResponse({"watches": data}, json_dumps_params={"ensure_ascii": False})
    resp["Access-Control-Allow-Origin"] = "*"
    return resp
