import csv
import io
import os
import re
import zipfile
from PIL import Image
from django.core.files.base import ContentFile
from django.utils.text import slugify
from shop.models import Watch, WatchColor, resize_image_preserving_transparency

VALID_GENDERS = ["Homme", "Femme", "Mixte"]
HEX_COLOR_REGEX = re.compile(r"^#(?:[0-9a-fA-F]{3}){1,2}$")


class CatalogImporter:
    """
    Gestionnaire d'importation de catalogue via archive ZIP contenant catalogue.csv et photos/.
    """

    def __init__(self, zip_file):
        self.zip_file = zip_file
        self.errors = []
        self.warnings = []
        self.parsed_data = {}  # nom -> dict(watch_info, colors: [...])

    def parse_and_validate(self):
        """
        Lit et valide le contenu du ZIP sans enregistrer dans la base.
        Renvoie (success, preview_info, errors).
        """
        try:
            with zipfile.ZipFile(self.zip_file, "r") as z:
                names = z.namelist()

                # Trouver catalogue.csv (direct ou dans un sous-dossier)
                csv_entry = None
                for n in names:
                    if os.path.basename(n) == "catalogue.csv":
                        csv_entry = n
                        break

                if not csv_entry:
                    self.errors.append("Le fichier 'catalogue.csv' est introuvable à la racine de l'archive ZIP.")
                    return False, None, self.errors

                # Lire catalogue.csv
                raw_bytes = z.read(csv_entry)
                try:
                    content = raw_bytes.decode("utf-8-sig")
                except UnicodeDecodeError:
                    content = raw_bytes.decode("latin-1")

                f = io.StringIO(content)
                reader = csv.reader(f, delimiter=";")
                rows = list(reader)

                if not rows:
                    self.errors.append("Le fichier 'catalogue.csv' est vide.")
                    return False, None, self.errors

                header = [h.strip().lower() for h in rows[0]]
                expected_headers = [
                    "nom", "prix", "categorie", "description", "nouveaute",
                    "disponible", "couleur", "code_couleur", "photo"
                ]

                # Vérifier présence des colonnes requises
                missing_cols = [col for col in expected_headers if col not in header]
                if missing_cols:
                    self.errors.append(f"Colonnes manquantes dans catalogue.csv : {', '.join(missing_cols)}")
                    return False, None, self.errors

                col_idx = {col: header.index(col) for col in expected_headers}

                for row_num, row in enumerate(rows[1:], start=2):
                    if not row or all(c.strip() == "" for c in row):
                        continue

                    if len(row) < len(expected_headers):
                        self.errors.append(f"Ligne {row_num} : nombre de colonnes insuffisant ({len(row)} au lieu de {len(expected_headers)}).")
                        continue

                    nom = row[col_idx["nom"]].strip()
                    prix_str = row[col_idx["prix"]].strip()
                    cat = row[col_idx["categorie"]].strip().capitalize()
                    desc = row[col_idx["description"]].strip()
                    nouveaute_str = row[col_idx["nouveaute"]].strip().lower()
                    dispo_str = row[col_idx["disponible"]].strip().lower()
                    couleur = row[col_idx["couleur"]].strip()
                    code_couleur = row[col_idx["code_couleur"]].strip()
                    photo_name = row[col_idx["photo"]].strip()

                    # Validations ligne par ligne
                    if not nom:
                        self.errors.append(f"Ligne {row_num} : le nom du modèle est obligatoire.")
                    if not prix_str:
                        self.errors.append(f"Ligne {row_num} : le prix est obligatoire pour '{nom}'.")
                    else:
                        try:
                            prix = int(prix_str.replace(" ", ""))
                            if prix <= 0:
                                self.errors.append(f"Ligne {row_num} : le prix doit être strictement positif ({prix_str}).")
                        except ValueError:
                            self.errors.append(f"Ligne {row_num} : prix invalide '{prix_str}'.")

                    if cat not in VALID_GENDERS:
                        self.errors.append(f"Ligne {row_num} : catégorie inconnue '{cat}'. Valeurs autorisées : Homme, Femme, Mixte.")

                    if len(desc) > 90:
                        self.errors.append(f"Ligne {row_num} : description trop longue ({len(desc)} caractères, max 90).")

                    nouveaute = nouveaute_str in ("oui", "true", "1", "o")
                    dispo = dispo_str in ("oui", "true", "1", "o")

                    if not couleur:
                        self.errors.append(f"Ligne {row_num} : le nom de la couleur est obligatoire.")

                    if not HEX_COLOR_REGEX.match(code_couleur):
                        self.errors.append(f"Ligne {row_num} : code couleur invalide '{code_couleur}' (format attendu : #RRGGBB).")

                    # Vérifier photo dans l'archive si spécifiée
                    photo_entry = None
                    if photo_name:
                        # Chercher photos/<photo_name> ou n'importe quel dossier se terminant par photo_name
                        for n in names:
                            if os.path.basename(n).lower() == photo_name.lower() and not n.endswith("/"):
                                photo_entry = n
                                break

                        if not photo_entry:
                            self.errors.append(f"Ligne {row_num} : photo introuvable dans le dossier photos/ : '{photo_name}'.")
                        else:
                            # Vérifier taille max 2 Mo
                            info = z.getinfo(photo_entry)
                            if info.file_size > 2 * 1024 * 1024:
                                self.errors.append(f"Ligne {row_num} : la photo '{photo_name}' dépasse 2 Mo ({info.file_size // 1024} Ko).")

                    # Regrouper par nom de montre
                    if nom not in self.parsed_data:
                        self.parsed_data[nom] = {
                            "nom": nom,
                            "slug": slugify(nom),
                            "prix": int(prix_str.replace(" ", "")) if prix_str.replace(" ", "").isdigit() else 0,
                            "categorie": cat,
                            "description": desc,
                            "nouveaute": nouveaute,
                            "disponible": dispo,
                            "photo_name": photo_name,
                            "photo_entry": photo_entry,
                            "colors": [],
                        }

                    self.parsed_data[nom]["colors"].append({
                        "name": couleur,
                        "hex_color": code_couleur,
                        "photo_name": photo_name,
                        "photo_entry": photo_entry,
                        "position": len(self.parsed_data[nom]["colors"]) + 1,
                    })

                if self.errors:
                    return False, None, self.errors

                # Calculer l'aperçu
                total_watches = len(self.parsed_data)
                total_colors = sum(len(w["colors"]) for w in self.parsed_data.values())
                existing_slugs = set(Watch.objects.values_list("slug", flat=True))

                new_watches = 0
                updated_watches = 0
                for w in self.parsed_data.values():
                    if w["slug"] in existing_slugs:
                        updated_watches += 1
                    else:
                        new_watches += 1

                preview = {
                    "total_watches": total_watches,
                    "total_colors": total_colors,
                    "new_watches": new_watches,
                    "updated_watches": updated_watches,
                    "watches": list(self.parsed_data.values()),
                }
                return True, preview, []

        except zipfile.BadZipFile:
            self.errors.append("Le fichier téléversé n'est pas une archive ZIP valide.")
            return False, None, self.errors
        except Exception as e:
            self.errors.append(f"Erreur inattendue lors de la lecture du ZIP : {str(e)}")
            return False, None, self.errors

    def execute_import(self):
        """
        Enregistre toutes les montres et leurs couleurs dans la base de données.
        Une erreur bloque tout l'import : exécuté dans une transaction.
        """
        from django.db import transaction

        with zipfile.ZipFile(self.zip_file, "r") as z:
            with transaction.atomic():
                pos = 1
                for nom, data in self.parsed_data.items():
                    slug = data["slug"]
                    watch, created = Watch.objects.update_or_create(
                        slug=slug,
                        defaults={
                            "name": data["nom"],
                            "price": data["prix"],
                            "gender": data["categorie"],
                            "description": data["description"],
                            "is_new": data["nouveaute"],
                            "is_available": data["disponible"],
                            "position": pos,
                        }
                    )
                    pos += 1

                    # Si photo principale présente dans l'archive
                    if data["photo_entry"]:
                        raw_img = z.read(data["photo_entry"])
                        filename = os.path.basename(data["photo_entry"])
                        watch.image.save(filename, ContentFile(raw_img), save=False)
                        watch.save()
                        if watch.image:
                            resize_image_preserving_transparency(watch.image)

                    # Gestion des couleurs
                    existing_colors = {c.name.lower(): c for c in watch.colors.all()}
                    for color_info in data["colors"]:
                        c_name = color_info["name"]
                        c_hex = color_info["hex_color"]
                        c_pos = color_info["position"]

                        color_obj, _ = WatchColor.objects.update_or_create(
                            watch=watch,
                            name=c_name,
                            defaults={
                                "hex_color": c_hex,
                                "position": c_pos,
                            }
                        )

                        if color_info["photo_entry"]:
                            raw_img = z.read(color_info["photo_entry"])
                            filename = os.path.basename(color_info["photo_entry"])
                            color_obj.image.save(filename, ContentFile(raw_img), save=False)
                            color_obj.save()
                            if color_obj.image:
                                resize_image_preserving_transparency(color_obj.image)

        return True
