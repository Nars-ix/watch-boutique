# AGENTS.md — Boutique de montres : site complet (Python / Django)

## Mission
Construire, de zéro et proprement, le site d'une boutique de montres : pages publiques, paiement en ligne (en priorité) avec commande WhatsApp en option secondaire, et espace d'administration simple pour le vendeur. Aucun ancien code n'existe. **Pas de PHP.**

## Fichiers de référence (à lire en premier)
Le dossier `reference/` contient six maquettes statiques : `index.html` (accueil), `boutique.html`, `produit.html`, `commande.html`, `confirmation.html`, plus `logo/` et `catalogue-modele.csv`. Les maquettes montrent **le rendu et le comportement attendus**, rien d'autre.
- Elles servent à **regarder** : couleurs, polices, espacements, ordre des sections, textes français, animations, interactions.
- Elles ne servent **pas** de code de départ. Il est **interdit** de copier une maquette dans `templates/`, de la garder comme base et d'y insérer des balises dynamiques (`{{ }}`, `{% %}`). Un site fabriqué ainsi est refusé : c'est l'erreur d'une tentative précédente.
- Les vues sont **reconstruites de zéro** : balisage propre, composants réutilisables, CSS et JavaScript dans leurs propres fichiers, données venant de la base.
- À ne **pas** reprendre des maquettes : le CDN Tailwind, les `<script>` et `<style>` en ligne, les données de démonstration écrites en dur, les commentaires `📷 PHOTO`, les attributs `data-slot` et `data-ph`, la fonction `slotFallback`, la simulation de commande et de paiement, le bandeau « Aperçu des états », et toute classe ou id qui n'existe que pour la maquette.
- Le rendu final reste fidèle à la référence : comparer côte à côte, sur ordinateur et à 360 px.

## Nom de la boutique et logo
- Le nom « Chrono Bénin » des maquettes est **provisoire**. Le vrai nom sera donné plus tard : il ne doit **jamais** être écrit en dur (templates, CSS, JavaScript, messages WhatsApp, e-mails, `<title>`, Open Graph). Il vient de `ShopSettings.shop_name` (valeur initiale « Chrono Bénin », modifiable dans l'admin).
- Le logo est un **symbole sans nom** : `reference/logo/` (`logo_horloge.svg` encre, `logo-white.svg`, `logo-gold.svg`, `logo-currentColor.svg`, `favicon.svg`, `logo-512.png`). Le vendeur peut téléverser son propre logo dans les Réglages (`ShopSettings.logo`, facultatif) ; sans cela, le symbole fourni s'affiche. Le nom s'écrit en texte à côté du logo.

## Photos : usage strict
Les photos du dossier du projet (`photos/`, `images/` et leurs équivalents dans `static/img/`) servent **uniquement aux visuels du site** (hero, atouts, bandeaux, décors). Elles ne servent **jamais** de photos d'articles : ni dans `seed_demo`, ni en image de secours, ni dans les tests, ni comme exemple dans l'admin. Les photos des montres viennent seulement de ce que le vendeur téléverse (admin ou import). Une montre sans photo affiche un bloc neutre. Dans les maquettes, les fichiers `images/…` utilisés sur les cartes étaient des emplacements provisoires : à ignorer.

## Règles absolues
1. **Rester simple** : pas de comptes clients, pas d'API publique, pas de framework JavaScript, pas de stock.
2. **Le paiement en ligne est l'action principale** (bouton plein, mis en avant) ; WhatsApp est une option secondaire (lien ou bouton discret). Partout : panier, page produit, commande.
3. **Tout en français** : admin, messages, validations, dates, format `27 000 FCFA`.
4. **Code professionnel** : un composant = un fichier, aucune duplication de balisage, noms clairs, pas de code mort.
5. **En cas de doute, choisir le plus simple** et noter le choix dans `NOTES.md`.
6. **Retouche demandée = modifier uniquement ce qui est demandé.**

## Stack
- Python 3.12+, **Django (dernière version LTS)**, SQLite par défaut.
- Paquets autorisés, versions fixées dans `requirements.txt` : `django`, `pillow`, `gunicorn`, `whitenoise`, `django-axes`, `requests`. Rien d'autre.
- Templates Django ; admin intégré de Django, personnalisé.
- Tailwind 3.4 compilé avec la **CLI autonome** (sans Node). Jetons dans `tailwind.config.js` : couleurs `paper #FCFCFB`, `ink #1A1A1A`, `gold #C9A96A`, `ecru #EFEBE2` ; polices Newsreader (titres) et Hanken Grotesk (texte), servies en local. Les motifs répétés (`.cta`, bouton d'ajout, rangée de marques, tuile de mosaïque) deviennent des classes de composant dans `@layer components`.
- GSAP, ScrollTrigger et Lenis servis depuis `static/vendor/`.
- `LANGUAGE_CODE = 'fr'`, `TIME_ZONE = 'Africa/Porto-Novo'`. Secrets et réglages lus dans les variables d'environnement : `SECRET_KEY`, `DEBUG`, `ALLOWED_HOSTS`, `PAYMENT_PROVIDER`, `FEDAPAY_SECRET_KEY`, `FEDAPAY_ENVIRONMENT` (`sandbox` ou `live`), `FEDAPAY_WEBHOOK_SECRET`, `ORDER_EXPIRY_HOURS` (défaut 24), réglages SMTP.
- Documenter `pip list --outdated` dans `README.md`.

## Architecture
```
config/                 settings.py, urls.py, wsgi.py
shop/                   application unique
  models.py  admin.py  urls.py
  views/                home, shop, product, checkout, order_status, webhook, legal
  services/orders.py    création, totaux, transitions de statut
  services/payments/    base.py (interface PaymentProvider), fedapay.py, fake.py, __init__.py
  importers/catalog.py  import CSV et ZIP
  data/brands.py        les 32 marques (données fixes)
  templatetags/shop_extras.py   filtre fcfa, etc.
  management/commands/  ensure_admin, seed_demo, expire_orders
  tests/
templates/
  base.html
  components/           navbar, footer, watch_card, cart_drawer, cta_button, whatsapp_band
  sections/             hero, brands_marquee, new_arrivals, color_mosaic, benefits_bento, boutique, pre_footer
  pages/                home, shop, product, checkout, order_status, legal
static/  css/src/input.css, js/ (cart, catalog, motion, product, checkout), vendor/, img/, fonts/
reference/              maquettes, logo, catalogue-modele.csv (hors production, jamais servis)
```
- Aucun `<script>` en ligne sauf `json_script` pour passer la configuration.
- `cart.js` : panier dans le navigateur (`localStorage`, une clé unique), tiroir. `catalog.js` : filtres. `motion.js` : Lenis et GSAP avec `prefers-reduced-motion`. `product.js` : couleurs et photo principale. `checkout.js` : validation du formulaire, envoi, état de la commande.
- Images avec `alt`, `width`, `height`, `loading="lazy"`.

## Données
**Watch** : `name` (unique), `slug` (unique), `price` (entier, FCFA), `gender` (Homme, Femme, Mixte), `is_available` (défaut vrai, **seule gestion de disponibilité**), `is_new`, `image` (redimensionnée à 1200 px max, transparence conservée), `description` (90 caractères max, facultative), `position`.
**WatchColor** : `watch`, `name`, `hex_color`, `image` (la même montre dans cette couleur), `position`. La disponibilité reste celle de la montre.
**ShopSettings** (une seule ligne) : `shop_name`, `logo`, `whatsapp_number` (format international, ex. `2290140511967`), `contact_email`, `tiktok_url`, `city`, `opening_hours`, `delivery_fee` (entier, défaut 0 = offerte), `order_prefix` (défaut `CMD`). Valeurs initiales de contact, **à faire vérifier par le client** : numéro `2290140511967` (affiché `+229 01 40 51 19 67`), e-mail `zomakpeezechiel@icloud.com`, TikTok `https://www.tiktok.com/@brunozomakpe`, ville Cotonou. Depuis le 30 novembre 2024, les numéros béninois ont 10 chiffres (préfixe `01`) : contrôler que le lien WhatsApp ouvre la bonne discussion.
**Order** : `ref` (unique, ex. `CMD-26-000123`), `customer_name`, `customer_phone` (10 chiffres, `01…`), `customer_email` (facultatif), `district`, `address`, `note`, `subtotal`, `delivery_fee`, `total`, `payment_method` (`en_ligne` ou `whatsapp`), `payment_status` (`a_regler`, `en_attente`, `paye`, `echoue`, `rembourse`), `order_status` (`nouvelle`, `confirmee`, `livree`, `annulee`), `expires_at`, `admin_note`, dates.
**OrderItem** : `order`, `watch` (SET_NULL), `watch_name`, `color_name`, `unit_price`, `quantity` (1 à 5), `line_total`. Les noms et prix sont **copiés** à la création : renommer ou supprimer une montre ne change pas l'historique.
**Payment** : `order`, `provider`, `provider_ref`, `amount`, `status` (`initie`, `reussi`, `echoue`, `annule`), `raw` (JSON de la réponse), date. Unique sur (`provider`, `provider_ref`).
**OrderEvent** : `order`, `label` (« Paiement reçu », « Marquée livrée »…), date. Chaque changement de statut en crée un.
**Filtre `fcfa`** : `27000` → `27 000 FCFA`. **Commande `ensure_admin`** : crée le compte depuis `ADMIN_USERNAME` et `ADMIN_PASSWORD`.

## Règle « pas de stock »
Aucune quantité en stock. Une montre est disponible ou non. Disponible : bouton d'ajout. Indisponible : pas de bouton, étiquette « Indisponible », photo en `opacity-50 grayscale`, visible et filtrable ; sur sa page produit, boutons désactivés ; refusée à la commande.

## Commande et paiement
Parcours : panier (navigateur) → `/commande/` (coordonnées, livraison, récapitulatif) → deux boutons : **« Payer … en ligne »** (principal) et **« Commander sur WhatsApp »** (secondaire).
1. **Le serveur est la source de vérité.** Le navigateur n'envoie que des lignes (identifiant de la montre, couleur, quantité) et les coordonnées. Le serveur retrouve les prix en base, calcule les totaux, refuse les montres indisponibles, crée la commande dans une transaction. Les prix envoyés par le navigateur sont ignorés.
2. **En ligne** : `payment_status = en_attente`, `expires_at` fixé. Création d'un `Payment` (`initie`), appel de l'agrégateur par `PaymentProvider.initiate` (montant, description, référence de la commande, coordonnées, adresse de retour), redirection vers sa page de paiement. Le retour du client arrive sur `/commande/<ref>/` : cette page **affiche** l'état, elle ne valide jamais un paiement. Tant que l'état est `en_attente`, elle se rafraîchit toute seule (interrogation de `/commande/<ref>/etat/`, 2 minutes au maximum).
3. **Webhook** `/paiement/webhook/<provider>/` : vérifier le secret ou la signature comme l'indique la documentation officielle du fournisseur, puis **revérifier la transaction par l'API du fournisseur** (statut, montant, devise XOF, référence). Idempotent : verrou de ligne (`select_for_update`), ignorer si déjà payée. Mettre à jour `Payment` et `Order`, écrire un `OrderEvent`, répondre vite en 200. Un montant différent ne valide rien.
4. **Échec ou abandon** : le client peut **réessayer** (nouveau `Payment` sur la même commande) ou **finaliser sur WhatsApp** (la commande passe en `payment_method = whatsapp`, `payment_status = a_regler`) : jamais de doublon.
5. **WhatsApp** : la commande est créée (`a_regler`), puis `/commande/<ref>/` propose le lien WhatsApp avec un message contenant la référence, les lignes, le total, le nom, le téléphone, l'adresse et « Paiement : à la livraison ». « Payer en ligne plutôt » reprend la même commande.
6. **Expiration** : commande en ligne sans paiement après `ORDER_EXPIRY_HOURS` → `annulee`, paiement `echoue` (commande `expire_orders`, à planifier).
7. **Livraison** : `delivery_fee` ajouté au total (0 = « Offerte »). « Livraison à Cotonou et environs ».
8. **Remboursement** : fait à la main dans le tableau de bord du fournisseur ; l'admin offre « Marquer comme remboursé ». N'automatiser aucun remboursement.
9. **Téléphone** : accepter `01 40 51 19 67`, `+229 01 40 51 19 67`, `229…` ; stocker 10 chiffres. L'ancien format à 8 chiffres est refusé avec un message clair.
10. **Fournisseur de paiement** : tout passe par l'interface `PaymentProvider` (`initiate`, `verify`, `parse_webhook`). Implémentation par défaut : **FedaPay** (suivre sa documentation officielle, ne pas deviner les champs). `FakeProvider` pour le développement et les tests, avec une page locale « Simuler : réussi / échoué ». Changer d'agrégateur = ajouter un fichier.
11. **Sécurité** : CSRF actif, limitation de débit sur la création de commande (cache Django, environ 10 par minute et par adresse IP), aucune donnée bancaire reçue ni journalisée (paiement sur la page du fournisseur), secrets en variables d'environnement, HTTPS en production.
12. **Notifications** : nouvelle commande visible dans l'admin (compteur « à traiter ») et e-mail au vendeur si le SMTP est configuré. Pas d'API WhatsApp payante.

## Administration (ce que voit le vendeur)
URL `/gestion/`, titre avec le nom de la boutique. Quatre entrées : **Commandes**, **Montres**, **Importer un catalogue**, **Réglages**. Désenregistrer `Group`, garder `User` pour changer son mot de passe.
- **Commandes** : liste avec référence, date, client (nom, téléphone), total, méthode, paiement et commande en pastilles de couleur. Filtres rapides : « À traiter », « Payées à livrer », « À régler (WhatsApp) », « Paiement en attente », « Annulées ou échouées ». Recherche par référence, nom ou téléphone. Actions groupées : confirmer, marquer livrée, annuler. Détail en lecture seule (lignes, coordonnées, paiements, historique) avec les boutons « Marquer comme payée » (note obligatoire, pour espèces ou Mobile Money reçu directement), « Marquer comme remboursée » et **« Écrire au client sur WhatsApp »** (message prérempli : confirmée, payée, livrée).
- **Montres** : miniature, nom (lien), prix, catégorie, **Disponible**, **Nouveauté**, position (modifiables dans la liste). Actions « Marquer comme disponible / indisponible ». Formulaire : nom*, prix*, catégorie*, photo*, description courte, **couleurs** (nom, pastille, photo) en lignes au bas de la fiche, disponible, nouveauté, position. Chaque champ a un `help_text` court en français simple. Photo : jpg, png ou webp, 2 Mo max, PNG fond transparent conseillé, 600×840 px au moins. Photo remplacée ou montre supprimée : supprimer l'ancien fichier.
- **Réglages** : nom, logo, numéro WhatsApp (règle `^[0-9]{10,15}$`, aide avec exemple), e-mail, TikTok, ville, horaires, frais de livraison, préfixe des commandes.

## Import du catalogue
Page « Importer un catalogue » : le vendeur envoie un **ZIP** contenant `catalogue.csv` et un dossier `photos/`. Modèle fourni : `reference/catalogue-modele.csv`.
- Colonnes, séparées par `;`, UTF-8 : `nom;prix;categorie;description;nouveaute;disponible;couleur;code_couleur;photo`. **Une ligne par couleur** ; les lignes de même `nom` forment une seule montre (les champs de la montre sont lus sur la première ligne). `nouveaute` et `disponible` : `oui` ou `non`. `photo` : nom du fichier dans `photos/`.
- Contrôle complet **avant** d'enregistrer : aperçu (nombre de montres et de couleurs, montres nouvelles ou mises à jour), puis confirmation. Erreurs listées **ligne par ligne, en français** (prix invalide, catégorie inconnue, photo introuvable ou trop lourde, code couleur invalide). Une erreur bloque tout l'import : rien n'est enregistré à moitié.
- Réimporter met à jour les montres existantes (clé : `slug`) sans doublon. Photos redimensionnées comme à l'ajout manuel.

## Pages et sections (la référence montre le rendu)
Routes : `/`, `/boutique/`, `/montres/<slug>/`, `/commande/`, `/commande/<ref>/` (état de la commande), `/commande/<ref>/etat/` (JSON), `/paiement/webhook/<provider>/`, `/conditions-de-vente/`, `/confidentialite/`, `/retours-et-remboursements/`. Un composant de carte unique, avec une variante par section.

| Section de l'accueil | Contenu et données |
|---|---|
| Hero | Contenu fixe dans le template. |
| Nos marques | 5 rangées qui défilent en continu (CSS, `canopy-x`, sens alterné, sans pause au survol), générées par boucle depuis `shop/data/brands.py`, 4 copies `aria-hidden` par rangée. |
| Nos nouveautés | Montres `is_new` (3 max) : panneau à dégradé doux, étiquettes, bouton d'ajout sur la photo, nom, description et prix centrés. |
| Plusieurs couleurs | Mosaïque verticale infinie : tuiles de couleur (depuis `WatchColor`, sans doublons) et photos **téléversées** des montres. Sans photos, tuiles de couleur seulement. |
| Nos atouts | Phrase révélée mot par mot, puis bento. Chiffres **calculés** (marques, catégories). |
| Boutique | 8 premières montres : filtres appliqués sur ces cartes, lien « Voir toute la boutique ». |
| Question WhatsApp | Bande pleine largeur dorée, numéro pris dans `ShopSettings`. |
| Avant-footer, footer | Contenu fixe sauf coordonnées (réglages). Le footer reçoit une ligne de liens légaux (conditions de vente, confidentialité, retours) en petit texte discret. |

- Toute carte ouvre la page produit : le nom est un lien étiré sur la carte ; le bouton d'ajout reste au-dessus.
- **Navigation** : Accueil `/`, Boutique `/boutique/`, Nos atouts `/#atouts`, Contact `/#contact`.
- **Tiroir du panier** : bouton principal « Payer en ligne » (vers `/commande/`, désactivé si le panier est vide), mention Mobile Money (MTN, Moov, Celtiis) ou carte, puis lien discret « Ou commander sur WhatsApp ».
- **Boutique** `/boutique/` : filtrage, recherche, tri **côté serveur** (`cat`, `q`, `dispo`, `tri`), pagination de 24, JavaScript limité à l'envoi du formulaire. Titre avec nombre de montres, barre d'outils, grille de 2, 3 puis 4 colonnes.
- **Page produit** : carte blanche arrondie (une colonne sur mobile, deux sur grand écran), fil d'Ariane, photo principale et vignettes = la même montre dans ses autres couleurs, prix, disponibilité, description, volets dépliables. Bouton principal **« Payer maintenant »** (ajoute la montre dans la couleur choisie puis ouvre `/commande/`), bouton d'ajout au panier, lien secondaire « Commander plutôt sur WhatsApp ». « Autres modèles » en bas. Arrondis voulus sur cette page.
- **Commande** `/commande/` : coordonnées (nom, téléphone, e-mail facultatif), livraison (quartier, adresse ou repère, précision), récapitulatif collé en haut sur grand écran, bouton plein « Payer … en ligne » avec la mention de sécurité, séparateur « ou », bouton discret « Commander sur WhatsApp ». Validation en français sous chaque champ.
- **État de la commande** `/commande/<ref>/` : quatre états selon le serveur : **paiement reçu**, **paiement en attente** (se rafraîchit seul), **paiement échoué** (réessayer ou WhatsApp), **à régler à la livraison** (WhatsApp). Récapitulatif de la commande. Le panier se vide quand la commande est enregistrée.
- **Pages légales** : modèles de texte **provisoires**, marqués « à faire valider par le client » dans l'admin et le dépôt (les agrégateurs en demandent souvent pour ouvrir un compte marchand).
- Ailleurs, les sections nouvelles ou refaites n'ont aucun arrondi.

## Qualité et sécurité
- `DEBUG=False`, `SECRET_KEY` hors du dépôt, `ALLOWED_HOSTS`, cookies `Secure`, HTTPS forcé en production, CSRF actif, `django-axes` sur la connexion admin. Upload validé et traité côté serveur.
- Accessibilité : titres ordonnés, focus visible, `aria-label` sur les boutons-icônes, erreurs de formulaire reliées aux champs, contrastes, `prefers-reduced-motion`. SEO de base : `<title>` et description par page, `lang="fr"`, Open Graph.
- Commande `seed_demo` : 7 montres (Chronographe et Océane indisponibles), 4 couleurs par montre, **sans aucune photo**.
- **Tests** : `/` et `/boutique/` répondent 200 ; filtres `cat`, `dispo`, `q`, `tri` ; page produit 200 et slug inconnu 404 ; montre indisponible sans bouton d'ajout et refusée à la commande ; **prix envoyés par le navigateur ignorés** ; création de commande (totaux, copie des noms et prix) ; webhook valide → payée, **rejoué deux fois → une seule fois** ; montant différent → non payée ; signature invalide → refusée ; réessai et bascule vers WhatsApp sur la même commande ; expiration ; normalisation du téléphone ; import (fichier valide, ligne en erreur signalée, réimport sans doublon) ; `/gestion/` renvoie un visiteur non connecté vers la connexion ; `fcfa` donne `27 000 FCFA`.
- Documents : `README.md` (installation, lancement, clés du fournisseur de paiement en bac à sable puis en production, URL du webhook à saisir chez le fournisseur, planification de `expire_orders`, déploiement avec Gunicorn, mises à jour, sauvegarde quotidienne de SQLite) et `LISEZMOI-VENDEUR.md` (une page : se connecter, traiter une commande, ajouter ou importer des montres, passer une montre en indisponible, changer le numéro WhatsApp, conseils photos).

## Ordre de travail
- [ ] 1. Projet Django, SQLite, français, `requirements.txt`, dossier `reference/`
- [ ] 2. Tailwind (jetons, composants), polices, `base.html`, navbar, footer, logo, nom de boutique depuis les réglages
- [ ] 3. Modèles, migrations, `seed_demo`, `ensure_admin`
- [ ] 4. Administration : Montres, Réglages
- [ ] 5. Sections de l'accueil, page boutique, page produit
- [ ] 6. JavaScript : panier, filtres, mouvements, page produit
- [ ] 7. Commandes : création, `PaymentProvider`, `FakeProvider`, pages commande et état, webhook, expiration
- [ ] 8. Administration : Commandes ; import du catalogue
- [ ] 9. FedaPay en bac à sable, pages légales, e-mail au vendeur
- [ ] 10. Tests, `README.md`, `LISEZMOI-VENDEUR.md`
- [ ] 11. Vérification finale ci-dessous

## Terminé quand
- Le rendu est fidèle à la référence (ordinateur et 360 px), sans erreur dans la console.
- Aucun fichier de `templates/` n'est une copie ou un dérivé d'une maquette, et `reference/` n'est pas servi.
- Aucune photo du dossier du projet n'est utilisée pour un article ; le nom de la boutique n'apparaît en dur nulle part.
- Un paiement de test en bac à sable passe la commande à « payée » uniquement par le webhook vérifié ; l'échec ouvre « Réessayer » et « WhatsApp » sans doublon de commande.
- Une montre ajoutée dans l'admin ou par import apparaît au bon endroit ; indisponible, elle affiche « Indisponible » sans bouton.
- Les tests passent et aucun paquet hors liste n'est installé.
