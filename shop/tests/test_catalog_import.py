import io
import zipfile
from django.test import TestCase
from shop.importers.catalog import CatalogImporter
from shop.models import Watch, WatchColor


class CatalogImportTests(TestCase):
    def create_zip(self, csv_content, files=None):
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr("catalogue.csv", csv_content.encode("utf-8"))
            if files:
                for fname, fcontent in files.items():
                    z.writestr(fname, fcontent)
        buf.seek(0)
        return buf

    def test_valid_catalog_import_and_reimport_without_duplicates(self):
        csv_data = (
            "nom;prix;categorie;description;nouveaute;disponible;couleur;code_couleur;photo\n"
            "Aventure;25000;Homme;Pour le sport.;oui;oui;Bleu nuit;#14243D;\n"
            "Aventure;25000;Homme;Pour le sport.;oui;oui;Noir;#1A1A1A;\n"
        )
        zip_buf = self.create_zip(csv_data)

        importer = CatalogImporter(zip_buf)
        success, preview, errors = importer.parse_and_validate()
        self.assertTrue(success)
        self.assertEqual(len(errors), 0)
        self.assertEqual(preview["total_watches"], 1)
        self.assertEqual(preview["total_colors"], 2)

        importer.execute_import()
        self.assertEqual(Watch.objects.count(), 1)
        watch = Watch.objects.first()
        self.assertEqual(watch.name, "Aventure")
        self.assertEqual(watch.price, 25000)
        self.assertEqual(watch.colors.count(), 2)

        # Réimport (mise à jour sans doublon)
        csv_update = (
            "nom;prix;categorie;description;nouveaute;disponible;couleur;code_couleur;photo\n"
            "Aventure;26000;Homme;Pour le sport et loisirs.;oui;oui;Bleu nuit;#14243D;\n"
            "Aventure;26000;Homme;Pour le sport et loisirs.;oui;oui;Noir;#1A1A1A;\n"
            "Aventure;26000;Homme;Pour le sport et loisirs.;oui;oui;Or;#C9A96A;\n"
        )
        zip_update = self.create_zip(csv_update)
        importer2 = CatalogImporter(zip_update)
        success2, preview2, errors2 = importer2.parse_and_validate()
        self.assertTrue(success2)
        self.assertEqual(preview2["updated_watches"], 1)

        importer2.execute_import()
        self.assertEqual(Watch.objects.count(), 1)  # Pas de doublon !
        watch.refresh_from_db()
        self.assertEqual(watch.price, 26000)
        self.assertEqual(watch.colors.count(), 3)

    def test_invalid_catalog_row_reported_line_by_line(self):
        # Ligne 2 : prix invalide
        # Ligne 3 : catégorie inconnue
        # Ligne 4 : code couleur hexadécimal invalide
        csv_bad = (
            "nom;prix;categorie;description;nouveaute;disponible;couleur;code_couleur;photo\n"
            "MauvaisPrix;abc;Homme;Desc;oui;oui;Bleu;#14243D;\n"
            "MauvaiseCat;25000;Alien;Desc;oui;oui;Bleu;#14243D;\n"
            "MauvaiseCouleur;25000;Homme;Desc;oui;oui;Bleu;ROUGE_NON_HEX;\n"
        )
        zip_bad = self.create_zip(csv_bad)
        importer = CatalogImporter(zip_bad)
        success, preview, errors = importer.parse_and_validate()

        self.assertFalse(success)
        self.assertGreaterEqual(len(errors), 3)
        self.assertTrue(any("Ligne 2" in err for err in errors))
        self.assertTrue(any("Ligne 3" in err for err in errors))
        self.assertTrue(any("Ligne 4" in err for err in errors))
        # Rien n'a été inséré en base
        self.assertEqual(Watch.objects.filter(name="MauvaisPrix").count(), 0)
