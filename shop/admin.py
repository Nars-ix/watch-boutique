import urllib.parse
from django import forms
from django.contrib import admin, messages
from django.contrib.auth.models import Group
from django.http import HttpResponseRedirect
from django.shortcuts import redirect, render
from django.urls import path, reverse
from django.utils.html import format_html
from django.utils.safestring import mark_safe

from .importers.catalog import CatalogImporter
from .models import Order, OrderEvent, OrderItem, Payment, ShopSettings, Watch, WatchColor
from .services.cjdropshipping import CJDropshippingService, WATCH_CATEGORIES

# Désenregistrer Group comme demandé
admin.site.unregister(Group)

# Titre dynamique de l'administration
admin.site.site_header = "Administration — Boutique"
admin.site.site_title = "Gestion Boutique"
admin.site.index_title = "Tableau de bord"


# ==================== ACTIONS ET FILTRES COMMANDES ====================

class QuickOrderFilter(admin.SimpleListFilter):
    title = "Filtres rapides"
    parameter_name = "filtre_rapide"

    def lookups(self, request, model_admin):
        return [
            ("a_traiter", "À traiter"),
            ("payees_a_livrer", "Payées à livrer"),
            ("a_regler_wa", "À régler (WhatsApp)"),
            ("en_attente", "Paiement en attente"),
            ("annulees_echouees", "Annulées ou échouées"),
        ]

    def queryset(self, request, queryset):
        val = self.value()
        if val == "a_traiter":
            return queryset.filter(order_status="nouvelle")
        elif val == "payees_a_livrer":
            return queryset.filter(payment_status="paye", order_status__in=["nouvelle", "confirmee"])
        elif val == "a_regler_wa":
            return queryset.filter(payment_method="whatsapp", payment_status="a_regler")
        elif val == "en_attente":
            return queryset.filter(payment_status="en_attente")
        elif val == "annulees_echouees":
            return queryset.filter(models_condition := (
                queryset.filter(order_status="annulee") | queryset.filter(payment_status="echoue")
            ))
        return queryset


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    can_delete = False
    readonly_fields = ["watch_name", "color_name", "unit_price", "quantity", "line_total"]
    fields = ["watch_name", "color_name", "unit_price", "quantity", "line_total"]

    def has_add_permission(self, request, obj=None):
        return False


class PaymentInline(admin.TabularInline):
    model = Payment
    extra = 0
    can_delete = False
    readonly_fields = ["provider", "provider_ref", "amount", "status", "created_at"]
    fields = ["provider", "provider_ref", "amount", "status", "created_at"]

    def has_add_permission(self, request, obj=None):
        return False


class OrderEventInline(admin.TabularInline):
    model = OrderEvent
    extra = 0
    can_delete = False
    readonly_fields = ["label", "created_at"]
    fields = ["label", "created_at"]

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = [
        "ref",
        "created_at_fmt",
        "customer_info",
        "total_fmt",
        "method_badge",
        "payment_badge",
        "order_badge",
        "actions_column",
    ]
    list_filter = [QuickOrderFilter, "order_status", "payment_status", "payment_method", "created_at"]
    search_fields = ["ref", "customer_name", "customer_phone", "district", "address"]
    readonly_fields = [
        "ref", "created_at", "updated_at", "customer_name", "customer_phone", "customer_email",
        "district", "address", "note", "subtotal", "delivery_fee", "total",
        "payment_method", "payment_status", "order_status", "expires_at",
        "whatsapp_contact_link"
    ]
    fieldsets = [
        ("État et Actions", {
            "fields": [("ref", "order_status", "payment_status"), ("payment_method", "expires_at"), "admin_note", "whatsapp_contact_link"]
        }),
        ("Client & Coordonnées", {
            "fields": [("customer_name", "customer_phone"), "customer_email", ("district", "address"), "note"]
        }),
        ("Montants", {
            "fields": [("subtotal", "delivery_fee", "total")]
        }),
        ("Dates", {
            "fields": [("created_at", "updated_at")],
            "classes": ["collapse"]
        }),
    ]
    inlines = [OrderItemInline, PaymentInline, OrderEventInline]
    actions = ["action_confirm_orders", "action_deliver_orders", "action_cancel_orders"]

    def changelist_view(self, request, extra_context=None):
        # Mettre à jour le titre du site avec le vrai nom de boutique
        settings = ShopSettings.get_settings()
        admin.site.site_header = f"Administration — {settings.shop_name}"
        return super().changelist_view(request, extra_context=extra_context)

    def change_view(self, request, object_id, form_url="", extra_context=None):
        extra_context = extra_context or {}
        order = self.get_object(request, object_id)
        if order:
            settings = ShopSettings.get_settings()
            # WhatsApp contact URL
            clean_phone = order.customer_phone.replace(" ", "").replace("+", "")
            if not clean_phone.startswith("229") and len(clean_phone) == 10:
                clean_phone = "229" + clean_phone
            msg = f"Bonjour {order.customer_name}, concernant votre commande {order.ref} sur {settings.shop_name} :"
            extra_context["whatsapp_url"] = f"https://wa.me/{clean_phone}?text={urllib.parse.quote(msg)}"
        return super().change_view(request, object_id, form_url=form_url, extra_context=extra_context)

    def created_at_fmt(self, obj):
        return obj.created_at.strftime("%d/%m/%Y %H:%M")
    created_at_fmt.short_description = "Date"

    def customer_info(self, obj):
        return format_html("<b>{}</b><br><span style='color:#666;'>{}</span>", obj.customer_name, obj.customer_phone)
    customer_info.short_description = "Client"

    def total_fmt(self, obj):
        return f"{obj.total:,}".replace(",", " ") + " FCFA"
    total_fmt.short_description = "Total"

    def method_badge(self, obj):
        if obj.payment_method == "en_ligne":
            return format_html("<span style='background:#E8EDF5;color:#1A365D;padding:3px 8px;border-radius:12px;font-size:11px;font-weight:600;'>En ligne</span>")
        return format_html("<span style='background:#E6F4EA;color:#137333;padding:3px 8px;border-radius:12px;font-size:11px;font-weight:600;'>WhatsApp</span>")
    method_badge.short_description = "Méthode"

    def payment_badge(self, obj):
        colors = {
            "paye": ("#E6F4EA", "#137333", "Payé"),
            "en_attente": ("#FEF7E0", "#B06000", "En attente"),
            "a_regler": ("#F1F3F4", "#5F6368", "À régler"),
            "echoue": ("#FCE8E6", "#C5221F", "Échoué"),
            "rembourse": ("#F3E8FD", "#8430CE", "Remboursé"),
        }
        bg, fg, label = colors.get(obj.payment_status, ("#eee", "#333", obj.payment_status))
        return format_html("<span style='background:{};color:{};padding:3px 8px;border-radius:12px;font-size:11px;font-weight:600;'>{}</span>", bg, fg, label)
    payment_badge.short_description = "Paiement"

    def order_badge(self, obj):
        colors = {
            "nouvelle": ("#E8F0FE", "#1A73E8", "Nouvelle"),
            "confirmee": ("#FEF7E0", "#B06000", "Confirmée"),
            "livree": ("#E6F4EA", "#137333", "Livrée"),
            "annulee": ("#FCE8E6", "#C5221F", "Annulée"),
        }
        bg, fg, label = colors.get(obj.order_status, ("#eee", "#333", obj.order_status))
        return format_html("<span style='background:{};color:{};padding:3px 8px;border-radius:12px;font-size:11px;font-weight:600;'>{}</span>", bg, fg, label)
    order_badge.short_description = "Statut"

    def actions_column(self, obj):
        clean_phone = obj.customer_phone.replace(" ", "").replace("+", "")
        if not clean_phone.startswith("229") and len(clean_phone) == 10:
            clean_phone = "229" + clean_phone
        wa_url = f"https://wa.me/{clean_phone}?text={urllib.parse.quote(f'Bonjour {obj.customer_name}, au sujet de votre commande {obj.ref} :')}"
        return format_html(
            "<a href='{}' class='button' style='padding:3px 8px;font-size:11px;'>Voir</a> "
            "<a href='{}' target='_blank' style='margin-left:4px;color:#137333;font-weight:600;font-size:11px;'>WhatsApp</a>",
            reverse("admin:shop_order_change", args=[obj.pk]),
            wa_url
        )
    actions_column.short_description = "Action"

    def whatsapp_contact_link(self, obj):
        clean_phone = obj.customer_phone.replace(" ", "").replace("+", "")
        if not clean_phone.startswith("229") and len(clean_phone) == 10:
            clean_phone = "229" + clean_phone
        settings = ShopSettings.get_settings()
        msg_confirm = f"Bonjour {obj.customer_name}, votre commande {obj.ref} chez {settings.shop_name} est bien confirmée !"
        msg_paid = f"Bonjour {obj.customer_name}, nous confirmons la bonne réception de votre paiement pour la commande {obj.ref} chez {settings.shop_name}. Nous préparons la livraison."
        msg_delivery = f"Bonjour {obj.customer_name}, votre commande {obj.ref} est en cours de livraison par notre coursier à {obj.district}."

        url_conf = f"https://wa.me/{clean_phone}?text={urllib.parse.quote(msg_confirm)}"
        url_paid = f"https://wa.me/{clean_phone}?text={urllib.parse.quote(msg_paid)}"
        url_deliv = f"https://wa.me/{clean_phone}?text={urllib.parse.quote(msg_delivery)}"

        return format_html(
            "<div style='margin-top:6px;'>"
            "<p><b>Contacter le client sur WhatsApp ({}) :</b></p>"
            "<a href='{}' target='_blank' style='display:inline-block;background:#25D366;color:#fff;padding:6px 12px;border-radius:4px;text-decoration:none;font-weight:600;margin-right:8px;'>Message : Confirmée</a> "
            "<a href='{}' target='_blank' style='display:inline-block;background:#128C7E;color:#fff;padding:6px 12px;border-radius:4px;text-decoration:none;font-weight:600;margin-right:8px;'>Message : Paiement reçu</a> "
            "<a href='{}' target='_blank' style='display:inline-block;background:#075E54;color:#fff;padding:6px 12px;border-radius:4px;text-decoration:none;font-weight:600;'>Message : En cours de livraison</a>"
            "</div>",
            obj.customer_phone, url_conf, url_paid, url_deliv
        )
    whatsapp_contact_link.short_description = "Écrire au client sur WhatsApp"

    # Actions groupées
    @admin.action(description="Confirmer les commandes sélectionnées")
    def action_confirm_orders(self, request, queryset):
        for o in queryset:
            o.order_status = "confirmee"
            o.save()
            OrderEvent.objects.create(order=o, label="Commande confirmée par le vendeur")
        self.message_user(request, f"{queryset.count()} commande(s) confirmée(s).", messages.SUCCESS)

    @admin.action(description="Marquer comme livrées les commandes sélectionnées")
    def action_deliver_orders(self, request, queryset):
        for o in queryset:
            o.order_status = "livree"
            o.save()
            OrderEvent.objects.create(order=o, label="Marquée livrée par le vendeur")
        self.message_user(request, f"{queryset.count()} commande(s) marquée(s) livrée(s).", messages.SUCCESS)

    @admin.action(description="Annuler les commandes sélectionnées")
    def action_cancel_orders(self, request, queryset):
        for o in queryset:
            o.order_status = "annulee"
            o.save()
            OrderEvent.objects.create(order=o, label="Commande annulée par le vendeur")
        self.message_user(request, f"{queryset.count()} commande(s) annulée(s).", messages.WARNING)

    def get_urls(self):
        urls = super().get_urls()
        custom_urls = [
            path("<int:order_id>/mark-paid/", self.admin_site.admin_view(self.view_mark_as_paid), name="shop_order_mark_paid"),
            path("<int:order_id>/mark-refunded/", self.admin_site.admin_view(self.view_mark_as_refunded), name="shop_order_mark_refunded"),
        ]
        return custom_urls + urls

    def view_mark_as_paid(self, request, order_id):
        order = self.get_object(request, order_id)
        if not order:
            return redirect("admin:shop_order_changelist")

        if request.method == "POST":
            note = request.POST.get("note", "").strip()
            if not note:
                messages.error(request, "Une note explicative est obligatoire (ex. Espèces remises en main propre, virement direct).")
                return redirect(request.path)
            order.payment_status = "paye"
            if order.order_status == "nouvelle":
                order.order_status = "confirmee"
            order.admin_note = (order.admin_note + "\n" if order.admin_note else "") + f"[Payé manuellement] : {note}"
            order.save()
            OrderEvent.objects.create(order=order, label=f"Paiement marqué manuellement par le vendeur ({note})")
            messages.success(request, f"La commande {order.ref} a été marquée comme payée.")
            return redirect("admin:shop_order_change", order.id)

        return render(request, "admin/shop/order/mark_paid.html", {"order": order, "title": f"Marquer la commande {order.ref} comme payée"})

    def view_mark_as_refunded(self, request, order_id):
        order = self.get_object(request, order_id)
        if not order:
            return redirect("admin:shop_order_changelist")

        if request.method == "POST":
            note = request.POST.get("note", "").strip()
            order.payment_status = "rembourse"
            order.admin_note = (order.admin_note + "\n" if order.admin_note else "") + f"[Remboursé] : {note}"
            order.save()
            OrderEvent.objects.create(order=order, label=f"Marquée comme remboursée ({note})")
            messages.success(request, f"La commande {order.ref} a été marquée comme remboursée.")
            return redirect("admin:shop_order_change", order.id)

        return render(request, "admin/shop/order/mark_refunded.html", {"order": order, "title": f"Marquer la commande {order.ref} comme remboursée"})


# ==================== MONTRES ET COULEURS ====================

class WatchColorInline(admin.TabularInline):
    model = WatchColor
    extra = 1
    fields = ["name", "hex_color", "color_preview", "image", "position"]
    readonly_fields = ["color_preview"]

    def color_preview(self, obj):
        if obj.hex_color:
            return format_html(
                "<span style='display:inline-block;width:24px;height:24px;background:{};border-radius:50%;border:1px solid #ccc;vertical-align:middle;'></span>",
                obj.hex_color
            )
        return ""
    color_preview.short_description = "Pastille"


@admin.register(Watch)
class WatchAdmin(admin.ModelAdmin):
    list_display = ["photo_thumb", "name_link", "price_fmt", "gender", "is_available", "is_new", "position"]
    list_editable = ["is_available", "is_new", "position"]
    list_filter = ["is_available", "is_new", "gender"]
    search_fields = ["name", "description"]
    prepopulated_fields = {"slug": ("name",)}
    inlines = [WatchColorInline]
    actions = ["action_make_available", "action_make_unavailable"]

    def photo_thumb(self, obj):
        if obj.image:
            return format_html("<img src='{}' style='width:40px;height:40px;object-fit:contain;background:#f5f5f5;border-radius:4px;' />", obj.image.url)
        return format_html("<div style='width:40px;height:40px;background:#eee;border-radius:4px;display:grid;place-items:center;color:#999;font-size:10px;'>Sans photo</div>")
    photo_thumb.short_description = "Miniature"

    def name_link(self, obj):
        return format_html("<b>{}</b>", obj.name)
    name_link.short_description = "Modèle"

    def price_fmt(self, obj):
        return f"{obj.price:,}".replace(",", " ") + " FCFA"
    price_fmt.short_description = "Prix"

    @admin.action(description="Marquer comme disponible")
    def action_make_available(self, request, queryset):
        count = queryset.update(is_available=True)
        self.message_user(request, f"{count} montre(s) passée(s) en disponible.", messages.SUCCESS)

    @admin.action(description="Marquer comme indisponible")
    def action_make_unavailable(self, request, queryset):
        count = queryset.update(is_available=False)
        self.message_user(request, f"{count} montre(s) passée(s) en indisponible.", messages.WARNING)


# ==================== RÉGLAGES DE LA BOUTIQUE ====================

@admin.register(ShopSettings)
class ShopSettingsAdmin(admin.ModelAdmin):
    fieldsets = [
        ("Identité de la boutique", {
            "fields": ["shop_name", "logo", "order_prefix"]
        }),
        ("Coordonnées & Réseaux", {
            "fields": ["whatsapp_number", "contact_email", "tiktok_url"]
        }),
        ("Localisation & Livraison", {
            "fields": ["city", "opening_hours", "delivery_fee"]
        }),
    ]

    def has_add_permission(self, request):
        # Empêche la création d'une deuxième ligne
        if ShopSettings.objects.exists():
            return False
        return True

    def has_delete_permission(self, request, obj=None):
        return False

    def changelist_view(self, request, extra_context=None):
        # Redirige directement vers la fiche unique
        settings = ShopSettings.get_settings()
        return redirect("admin:shop_shopsettings_change", settings.id)


# ==================== PAGE D'IMPORT CATALOGUE ====================

class CatalogImportAdminView:
    @classmethod
    def get_urls(cls):
        return [
            path("import-catalogue/", admin.site.admin_view(cls.view_import), name="shop_catalog_import"),
        ]

    @classmethod
    def view_import(cls, request):
        settings = ShopSettings.get_settings()
        context = {
            "title": "Importer un catalogue",
            "shop_settings": settings,
            "errors": [],
            "preview": None,
        }

        if request.method == "POST":
            # Étape 2 : Confirmation de l'import
            if "confirm_import" in request.POST:
                zip_path = request.session.get("pending_import_zip")
                if not zip_path or not os.path.exists(zip_path):
                    context["errors"] = ["L'archive temporaire a expiré. Veuillez téléverser à nouveau votre fichier ZIP."]
                else:
                    try:
                        with open(zip_path, "rb") as f:
                            importer = CatalogImporter(f)
                            success, _, errors = importer.parse_and_validate()
                            if success:
                                importer.execute_import()
                                messages.success(request, "Catalogue importé avec succès dans la base de données !")
                                try:
                                    os.remove(zip_path)
                                    del request.session["pending_import_zip"]
                                except Exception:
                                    pass
                                return redirect("admin:shop_watch_changelist")
                            else:
                                context["errors"] = errors
                    except Exception as e:
                        context["errors"] = [f"Erreur lors de l'enregistrement : {str(e)}"]

            # Étape 1 : Téléversement du ZIP et contrôle / aperçu
            elif "zip_file" in request.FILES:
                uploaded_zip = request.FILES["zip_file"]
                if not uploaded_zip.name.endswith(".zip"):
                    context["errors"] = ["Le fichier doit être une archive ZIP (.zip)."]
                else:
                    # Enregistrer temporairement le ZIP pour la confirmation
                    tmp_dir = os.path.join(settings_dir := os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "media", "tmp")
                    os.makedirs(tmp_dir, exist_ok=True)
                    tmp_path = os.path.join(tmp_dir, f"import_{request.user.id}.zip")
                    with open(tmp_path, "wb") as f:
                        for chunk in uploaded_zip.chunks():
                            f.write(chunk)

                    importer = CatalogImporter(uploaded_zip)
                    success, preview, errors = importer.parse_and_validate()
                    if success:
                        request.session["pending_import_zip"] = tmp_path
                        context["preview"] = preview
                    else:
                        context["errors"] = errors
                        if os.path.exists(tmp_path):
                            os.remove(tmp_path)

        return render(request, "admin/shop/import_catalogue.html", context)


# ==================== PAGE CJ DROPSHIPPING ====================

class CJDropshippingAdminView:
    @classmethod
    def get_urls(cls):
        return [
            path("cjdropshipping/", admin.site.admin_view(cls.view_list), name="shop_cjdropshipping"),
            path("cjdropshipping/detail/<str:pid>/", admin.site.admin_view(cls.view_detail), name="shop_cjdropshipping_detail"),
            path("cjdropshipping/import/", admin.site.admin_view(cls.view_import), name="shop_cjdropshipping_import"),
        ]

    @classmethod
    def view_list(cls, request):
        settings = ShopSettings.get_settings()
        service = CJDropshippingService()

        q = request.GET.get("q", "watch").strip()
        cat = request.GET.get("category", "").strip()
        page = request.GET.get("page", 1)
        try:
            page = int(page)
        except ValueError:
            page = 1

        result = service.search_products(keyword=q, category_id=cat if cat else None, page=page, page_size=20)

        context = {
            "title": "Montres CJ Dropshipping",
            "shop_settings": settings,
            "search_query": q,
            "selected_category": cat,
            "categories": WATCH_CATEGORIES,
            "products": result.get("products", []),
            "total_items": result.get("total", 0),
            "current_page": result.get("page", 1),
            "total_pages": result.get("total_pages", 1),
            "points_remaining": result.get("points_info", {}).get("remaining", 50000),
            "usd_rate": int(service.usd_to_fcfa),
            "margin_rate": service.default_margin,
            "error": result.get("error") if not result.get("success") else None,
        }
        return render(request, "admin/shop/cj_dropshipping.html", context)

    @classmethod
    def view_detail(cls, request, pid):
        settings = ShopSettings.get_settings()
        service = CJDropshippingService()

        detail = service.get_product_detail(pid)
        if not detail.get("success"):
            messages.error(request, detail.get("error", "Impossible de charger cette montre depuis CJ Dropshipping."))
            return redirect("admin:shop_cjdropshipping")

        context = {
            "title": f"Importer : {detail.get('name', 'Montre')}",
            "shop_settings": settings,
            "product": detail,
            "usd_rate": int(service.usd_to_fcfa),
            "margin_rate": service.default_margin,
        }
        return render(request, "admin/shop/cj_detail.html", context)

    @classmethod
    def view_import(cls, request):
        if request.method != "POST":
            return redirect("admin:shop_cjdropshipping")

        pid = request.POST.get("pid")
        if not pid:
            messages.error(request, "Identifiant de montre manquant.")
            return redirect("admin:shop_cjdropshipping")

        custom_name = request.POST.get("name")
        price_fcfa = request.POST.get("price")
        gender = request.POST.get("gender", "Mixte")
        description = request.POST.get("description", "")
        is_available = bool(request.POST.get("is_available"))
        is_new = bool(request.POST.get("is_new"))
        selected_variants = request.POST.getlist("selected_variants")

        service = CJDropshippingService()
        try:
            watch = service.import_product_to_shop(
                pid=pid,
                custom_name=custom_name,
                price_fcfa=price_fcfa,
                gender=gender,
                description=description,
                is_available=is_available,
                is_new=is_new,
                selected_variants_ids=selected_variants,
            )
            messages.success(
                request,
                f"La montre « {watch.name} » a été importée avec succès avec ses photos réelles et ses déclinaisons !"
            )
            return redirect("admin:shop_watch_change", watch.id)
        except Exception as e:
            messages.error(request, f"Erreur lors de l'importation : {str(e)}")
            return redirect("admin:shop_cjdropshipping_detail", pid)


# ==================== INDEX PERSONNALISÉ TABLEAU DE BORD ====================

orig_index = admin.site.index

def custom_admin_index(request, extra_context=None):
    from .models import Order, Watch, ShopSettings
    settings = ShopSettings.get_settings()
    admin.site.site_header = f"Administration — {settings.shop_name}"

    total_watches = Watch.objects.count()
    available_watches = Watch.objects.filter(is_available=True).count()
    unavailable_watches = total_watches - available_watches
    new_watches = Watch.objects.filter(is_new=True).count()

    orders_to_process = Order.objects.filter(order_status="nouvelle").count()
    total_orders = Order.objects.count()
    paid_orders = Order.objects.filter(payment_status="paye")
    paid_orders_count = paid_orders.count()
    total_revenue = sum(o.total for o in paid_orders)

    recent_orders = Order.objects.order_by("-created_at")[:8]
    recent_watches = Watch.objects.order_by("-id")[:6]

    extra = {
        "shop_settings": settings,
        "total_watches": total_watches,
        "available_watches": available_watches,
        "unavailable_watches": unavailable_watches,
        "new_watches": new_watches,
        "orders_to_process": orders_to_process,
        "total_orders": total_orders,
        "paid_orders_count": paid_orders_count,
        "total_revenue": total_revenue,
        "recent_orders": recent_orders,
        "recent_watches": recent_watches,
    }
    if extra_context:
        extra.update(extra_context)
    return orig_index(request, extra_context=extra)

admin.site.index = custom_admin_index

# Brancher les URLs personnalisées dans l'admin
orig_get_urls = admin.site.get_urls
def custom_get_urls():
    return CJDropshippingAdminView.get_urls() + CatalogImportAdminView.get_urls() + orig_get_urls()
admin.site.get_urls = custom_get_urls

