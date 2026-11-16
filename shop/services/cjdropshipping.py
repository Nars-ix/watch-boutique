import io
import os
import re
import json
import requests
from PIL import Image
from django.conf import settings
from django.core.cache import cache
from django.core.files.base import ContentFile
from django.db import transaction
from django.utils.text import slugify

from shop.models import Watch, WatchColor

CJ_API_BASE = "https://developers.cjdropshipping.com/api2.0/v1"

# Dictionnaire de traduction et détection de couleurs
COLOR_MAPPINGS = [
    (r"\b(rose\s*gold|rosegold)\b", "Or Rose", "#B76E79"),
    (r"\b(gold|dor[ée]|golden)\b", "Doré", "#C9A96A"),
    (r"\b(silver|argent[ée]?|steel|acier)\b", "Argenté", "#C0C0C0"),
    (r"\b(black|noir)\b", "Noir", "#1A1A1A"),
    (r"\b(brown|marron|caf[ée]|coffee|leather)\b", "Marron", "#795548"),
    (r"\b(blue|bleu|navy)\b", "Bleu", "#1E3A8A"),
    (r"\b(green|vert|emerald)\b", "Vert", "#1F8A4C"),
    (r"\b(white|blanc)\b", "Blanc", "#F8F9FA"),
    (r"\b(gr[ea]y|gris)\b", "Gris", "#6B7280"),
    (r"\b(red|rouge)\b", "Rouge", "#DC2626"),
]

WATCH_CATEGORIES = [
    {"id": "", "name": "Toutes les montres"},
    {"id": "369EB061-A5CD-4F1F-A105-6DAB1D520F49", "name": "Montres Mécaniques (Homme)"},
    {"id": "1987B0AD-8C6A-4D02-B5B2-5D94E83B069F", "name": "Montres Quartz (Homme)"},
    {"id": "BF68CA3E-F698-475E-A1AD-C8E4C44D7C8D", "name": "Montres Sport (Homme)"},
    {"id": "A044AC0D-BA3B-4967-8300-1BD57F00048E", "name": "Montres Élégance (Femme)"},
    {"id": "F40CB152-1391-4CA9-9BAE-0316DA2D3D2B", "name": "Montres Bracelets (Femme)"},
    {"id": "DC682F4C-BD7E-4DB0-93CB-33B4CD54BE87", "name": "Montres Couples & Duo"},
    {"id": "C83EF2A0-8FA3-4713-9901-2FD6E4554D97", "name": "Montres Connectées"},
]


class CJDropshippingService:
    """
    Client de l'API CJ Dropshipping v2.0
    Gère l'authentification avec cache de jeton, la recherche de montres,
    la récupération des détails et l'import direct avec téléchargement des photos.
    """

    def __init__(self, email=None, api_key=None):
        self.email = email or getattr(settings, "CJ_EMAIL", "")
        self.api_key = api_key or getattr(settings, "CJ_API_KEY", "")
        self.usd_to_fcfa = getattr(settings, "CJ_USD_TO_FCFA", 650.0)
        self.default_margin = getattr(settings, "CJ_DEFAULT_MARGIN", 1.8)

    def get_access_token(self, force_refresh=False):
        """
        Récupère le jeton d'accès CJ, mis en cache pour éviter de consommer des points API.
        """
        cache_key = "cj_dropshipping_access_token"
        if not force_refresh:
            token = cache.get(cache_key)
            if token:
                return token

        if not self.email or not self.api_key:
            raise ValueError("Identifiants CJ Dropshipping manquants (CJ_EMAIL, CJ_API_KEY).")

        url = f"{CJ_API_BASE}/authentication/getAccessToken"
        payload = {"email": self.email, "apiKey": self.api_key}
        
        try:
            resp = requests.post(url, json=payload, timeout=15)
            data = resp.json()
        except Exception as e:
            raise ConnectionError(f"Erreur de connexion à l'API CJ Dropshipping : {str(e)}")

        if not data.get("result") or data.get("code") != 200:
            error_msg = data.get("message") or "Échec d'authentification CJ Dropshipping"
            raise PermissionError(f"{error_msg} (code {data.get('code')})")

        token_data = data.get("data", {})
        access_token = token_data.get("accessToken")
        if not access_token:
            raise ValueError("Jeton d'accès introuvable dans la réponse CJ Dropshipping.")

        # Le jeton CJ est valide plusieurs mois, on le cache 7 jours dans Django
        cache.set(cache_key, access_token, timeout=7 * 24 * 3600)
        return access_token

    def _get_headers(self):
        token = self.get_access_token()
        return {
            "CJ-Access-Token": token,
            "Content-Type": "application/json",
            "User-Agent": "ChronoBoutique/1.0",
        }

    def convert_usd_to_fcfa(self, usd_price, margin=None):
        """
        Convertit un prix USD en FCFA avec marge et arrondi élégant aux 500 ou 1000 FCFA.
        """
        if margin is None:
            margin = self.default_margin
        try:
            val = float(usd_price)
        except (ValueError, TypeError):
            val = 10.0
        
        fcfa_raw = val * self.usd_to_fcfa * margin
        # Arrondir au millier le plus proche (ex. 13 400 -> 13 500 ou 14 000)
        rounded = round(fcfa_raw / 500) * 500
        return max(5000, int(rounded))

    def detect_color_info(self, text):
        """
        Analyse un libellé de variante (ex: 'Black With Gold Shell') et extrait :
        - Nom de couleur en français (ex: 'Noir & Doré')
        - Code hexadécimal (ex: '#C9A96A')
        """
        if not text:
            return "Classique", "#1A1A1A"

        found_names = []
        found_hex = "#1A1A1A"

        for pattern, fr_name, hex_code in COLOR_MAPPINGS:
            if re.search(pattern, text, re.IGNORECASE):
                if fr_name not in found_names:
                    found_names.append(fr_name)
                    if len(found_names) == 1:
                        found_hex = hex_code

        if not found_names:
            # Nettoyer un peu le texte anglais pour en faire un nom lisible
            clean_name = re.sub(r"[^\w\s-]", "", text).strip()
            return clean_name[:30] or "Unique", "#1A1A1A"

        color_str = " & ".join(found_names[:2])
        return color_str, found_hex

    def search_products(self, keyword="watch", category_id=None, page=1, page_size=20):
        """
        Recherche des produits montres sur CJ Dropshipping.
        """
        url = f"{CJ_API_BASE}/product/list"
        params = {
            "pageNum": int(page),
            "pageSize": int(page_size),
        }
        if keyword:
            params["productName"] = str(keyword).strip()
        if category_id:
            params["categoryId"] = str(category_id).strip()

        try:
            resp = requests.get(url, headers=self._get_headers(), params=params, timeout=15)
            data = resp.json()
        except Exception as e:
            return {"success": False, "error": f"Erreur de connexion : {str(e)}", "products": []}

        if data.get("code") != 200:
            return {"success": False, "error": data.get("message", "Erreur lors de la recherche"), "products": []}

        result_data = data.get("data", {})
        raw_list = result_data.get("list", []) or []

        products = []
        for item in raw_list:
            pid = item.get("pid")
            name_en = item.get("productNameEn") or item.get("productName") or "Montre"
            sell_price = item.get("sellPrice") or "0"

            # Parse prix USD (parfois '0.50 -- 4.50' ou '8.50')
            first_price = sell_price.split("-")[0].replace("-", "").strip()
            try:
                usd_val = float(first_price)
            except ValueError:
                usd_val = 10.0

            fcfa_est = self.convert_usd_to_fcfa(usd_val)

            # Image
            img_url = item.get("productImage")
            if isinstance(img_url, str) and img_url.startswith("["):
                try:
                    parsed = json.loads(img_url)
                    img_url = parsed[0] if parsed else ""
                except Exception:
                    pass

            # Vérifier si déjà importée
            slug_guess = slugify(name_en[:80])
            already_imported = Watch.objects.filter(slug=slug_guess).exists()

            products.append({
                "pid": pid,
                "name": name_en,
                "sell_price_usd": sell_price,
                "estimated_fcfa": fcfa_est,
                "image_url": img_url,
                "category_name": item.get("categoryName", "Montres"),
                "already_imported": already_imported,
            })

        total = result_data.get("total", len(products))
        total_pages = (total + page_size - 1) // page_size if page_size else 1

        return {
            "success": True,
            "page": int(page),
            "page_size": int(page_size),
            "total": total,
            "total_pages": total_pages,
            "products": products,
            "points_info": data.get("pointsInfo", {}),
        }

    def get_product_detail(self, pid):
        """
        Récupère les informations complètes d'une montre (photos, variantes, descriptions).
        """
        url = f"{CJ_API_BASE}/product/query"
        params = {"pid": str(pid)}

        try:
            resp = requests.get(url, headers=self._get_headers(), params=params, timeout=15)
            data = resp.json()
        except Exception as e:
            return {"success": False, "error": f"Erreur de connexion : {str(e)}"}

        if data.get("code") != 200:
            return {"success": False, "error": data.get("message", "Produit introuvable")}

        pdata = data.get("data", {})
        if not pdata:
            return {"success": False, "error": "Données produit vides"}

        # Images principales
        images = []
        raw_imgs = pdata.get("productImage")
        if isinstance(raw_imgs, str):
            if raw_imgs.startswith("["):
                try:
                    images = json.loads(raw_imgs)
                except Exception:
                    images = [raw_imgs]
            else:
                images = [raw_imgs]
        elif isinstance(raw_imgs, list):
            images = raw_imgs

        # Description textuelle
        raw_desc = pdata.get("description") or ""
        clean_desc = re.sub(r"<[^>]+>", " ", raw_desc)
        clean_desc = re.sub(r"\s+", " ", clean_desc).strip()
        short_desc = clean_desc[:90] if clean_desc else "Modèle élégant et soigné pour toutes les occasions."

        # Prix
        sell_price = str(pdata.get("sellPrice") or "0")
        first_price = sell_price.split("-")[0].replace("-", "").strip()
        try:
            usd_val = float(first_price)
        except ValueError:
            usd_val = 10.0
        fcfa_est = self.convert_usd_to_fcfa(usd_val)

        # Variantes (couleurs)
        raw_variants = pdata.get("variants") or []
        variants = []
        seen_colors = set()

        for v in raw_variants:
            vid = v.get("vid")
            vkey = v.get("variantKey") or v.get("variantName") or "Modèle standard"
            vimg = v.get("variantImage") or (images[0] if images else None)
            vprice = v.get("variantSellPrice") or usd_val

            color_name, hex_code = self.detect_color_info(vkey)
            
            # Éviter doublons exacts de nom de couleur si possible
            unique_color_name = color_name
            count = 2
            while unique_color_name in seen_colors:
                unique_color_name = f"{color_name} {count}"
                count += 1
            seen_colors.add(unique_color_name)

            variants.append({
                "vid": vid,
                "key": vkey,
                "color_name": unique_color_name,
                "hex_color": hex_code,
                "sell_price_usd": vprice,
                "image_url": vimg,
                "sku": v.get("variantSku"),
            })

        # Déduire le genre selon la catégorie ou le nom
        name_en = pdata.get("productNameEn") or pdata.get("productName") or "Montre Élégance"
        cat_name = pdata.get("categoryName") or ""
        text_full = f"{name_en} {cat_name}".lower()

        if "women" in text_full or "femme" in text_full or "lady" in text_full:
            suggested_gender = "Femme"
        elif "men" in text_full or "homme" in text_full:
            suggested_gender = "Homme"
        else:
            suggested_gender = "Mixte"

        return {
            "success": True,
            "pid": pdata.get("pid"),
            "name": name_en,
            "short_desc": short_desc,
            "category_name": cat_name,
            "sell_price_usd": sell_price,
            "estimated_fcfa": fcfa_est,
            "images": images,
            "variants": variants,
            "suggested_gender": suggested_gender,
        }

    def _download_image_as_content_file(self, url, filename_prefix="watch"):
        """
        Télécharge une image depuis son URL et la retourne sous forme de ContentFile Django.
        """
        if not url:
            return None
        try:
            resp = requests.get(url, timeout=20)
            if resp.status_code == 200 and len(resp.content) > 500:
                # Extension
                ext = ".jpg"
                if url.endswith(".png"):
                    ext = ".png"
                elif url.endswith(".webp"):
                    ext = ".webp"
                
                filename = f"{filename_prefix}_{slugify(os.path.basename(url)[:30])}{ext}"
                return ContentFile(resp.content, name=filename)
        except Exception:
            pass
        return None

    def import_product_to_shop(
        self,
        pid,
        custom_name=None,
        price_fcfa=None,
        gender="Mixte",
        description=None,
        is_available=True,
        is_new=False,
        selected_variants_ids=None,
    ):
        """
        Importe complètement un produit CJ Dropshipping dans les modèles Watch et WatchColor.
        Télécharge les photos réelles de l'article pour respecter AGENTS.md.
        """
        detail = self.get_product_detail(pid)
        if not detail.get("success"):
            raise ValueError(detail.get("error", "Impossible de récupérer les détails de la montre."))

        name = (custom_name or detail["name"]).strip()
        # Assurer longueur max 100
        name = name[:100]

        # Prix
        if not price_fcfa:
            price_fcfa = detail["estimated_fcfa"]
        try:
            price_fcfa = int(price_fcfa)
        except (ValueError, TypeError):
            price_fcfa = 25000

        # Description
        desc = (description or detail["short_desc"]).strip()[:90]

        # Téléchargement de la photo principale
        main_img_url = detail["images"][0] if detail.get("images") else None
        all_variants = detail.get("variants", [])
        if not main_img_url and all_variants:
            main_img_url = all_variants[0].get("image_url")

        with transaction.atomic():
            slug_candidate = slugify(name)[:100]
            existing_watch = Watch.objects.filter(slug=slug_candidate).first()

            if existing_watch:
                watch = existing_watch
                watch.name = name
                watch.price = price_fcfa
                watch.gender = gender
                watch.description = desc
                watch.is_available = is_available
                watch.is_new = is_new
            else:
                # Gérer unicité du nom si collision
                base_name = name
                suffix = 1
                while Watch.objects.filter(name=name).exists():
                    suffix += 1
                    name = f"{base_name[:90]} {suffix}"
                
                watch = Watch(
                    name=name,
                    slug=slugify(name),
                    price=price_fcfa,
                    gender=gender,
                    description=desc,
                    is_available=is_available,
                    is_new=is_new,
                )

            # Télécharger la photo principale si non existante ou nouvelle
            if main_img_url:
                img_file = self._download_image_as_content_file(main_img_url, filename_prefix=f"watch_{pid[:8]}")
                if img_file:
                    watch.image.save(img_file.name, img_file, save=False)

            watch.save()

            # Variantes (couleurs)
            selected_set = set(selected_variants_ids) if selected_variants_ids else None
            
            for idx, var in enumerate(all_variants):
                vid = str(var.get("vid"))
                if selected_set is not None and vid not in selected_set:
                    continue

                c_name = var["color_name"]
                c_hex = var["hex_color"]
                c_img_url = var.get("image_url")

                # Vérifier si la couleur existe déjà pour cette montre
                color_obj, _ = WatchColor.objects.get_or_create(
                    watch=watch,
                    name=c_name,
                    defaults={"hex_color": c_hex, "position": idx},
                )
                color_obj.hex_color = c_hex
                color_obj.position = idx

                if c_img_url and not color_obj.image:
                    v_img_file = self._download_image_as_content_file(
                        c_img_url,
                        filename_prefix=f"color_{slugify(c_name)}_{pid[:6]}"
                    )
                    if v_img_file:
                        color_obj.image.save(v_img_file.name, v_img_file, save=False)

                color_obj.save()

        return watch
