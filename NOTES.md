# Notes de conception et choix techniques

Ce document consigne les choix d'architecture et de mise en œuvre effectués pour le projet conformément à la règle n°5 de [AGENTS.md](file:///c:/Users/Narcisse%20HOUNKPE/Desktop/WATCH/AGENTS.md) : *« En cas de doute, choisir le plus simple et noter le choix dans NOTES.md »*.

---

### 1. Architecture générale et stack technique
- **Mono-application `shop`** : Toutes les fonctionnalités (catalogue, commandes, administration, import, paiements) sont regroupées dans l'application `shop` pour éviter la complexité de multiples micro-applications pour un site de boutique mono-vendeur.
- **Django 5.2 LTS** : Choix de la version Long Term Support officielle pour garantir la stabilité et la maintenabilité à long terme.
- **Aucun compte client** : Le parcours de commande est direct (guest checkout). Pas d'authentification pour les acheteurs, simplifiant le tunnel de conversion.
- **Règle « Pas de gestion de stock »** : Seul le champ booléen `is_available` détermine la disponibilité d'une montre. Aucun décompte d'unités numériques. Une montre indisponible reste visible au catalogue (avec étiquette « Indisponible » et filtre dédié) mais l'ajout au panier et la commande sont bloqués.

---

### 2. Sécurité et source de vérité du panier
- **Calcul des prix 100 % serveur** : Le panier navigateur stocke uniquement les références (`slug`, nom de couleur, quantité). Lors de la validation de la commande, le serveur interroge la base de données pour extraire les prix réels et calcule les sous-totaux et frais de livraison. Les prix éventuellement envoyés par le client sont ignorés.
- **Transactions atomiques** : La création de la commande et de ses lignes (`OrderItem`) s'effectue au sein d'un bloc `transaction.atomic()` avec verrouillage (`select_for_update`).
- **Idempotence des paiements et Webhooks** :
  - Le webhook vérifie la signature ou le secret d'environnement.
  - Le webhook effectue systématiquement un rappel de l'API FedaPay (`verify`) pour contrôler le statut réel, la devise (`XOF`) et le montant exact.
  - Si une commande est déjà marquée `paye`, le traitement est idempotent (acquittement HTTP 200 immédiat sans altération des données).
  - Un écart de montant est consigné et bloque la validation de la commande.

---

### 3. Numérotation téléphonique béninoise
- **Format 10 chiffres (réforme du 30 novembre 2024)** : Les numéros de téléphone du Bénin comportent obligatoirement 10 chiffres et débutent par le préfixe `01`.
- **Validation et normalisation** : Les saisies `01 40 51 19 67`, `+229 01 40 51 19 67`, `2290140511967` sont normalisées sous la forme `01 40 51 19 67`. Les anciens numéros à 8 chiffres sont formellement rejetés avec un message explicite en français.

---

### 4. Gestion des visuels et photos
- **Séparation stricte** :
  - Les photos sous `static/img/` servent exclusivement de décors pour le site (hero, atouts, bandeaux).
  - Les photos de montres proviennent uniquement des téléversements du vendeur via l'administration ou l'import ZIP.
  - Lorsqu'un article n'a pas de photo téléversée, un bloc neutre avec monogramme élégant est rendu sans jamais piocher dans les visuels décoratifs.
- **Pillow** : Les photos téléversées sont automatiquement redimensionnées à 1200 px de largeur max tout en préservant le canal alpha PNG / WebP.

---

### 5. Intégration Tailwind et Scripts
- **Tailwind CSS CLI autonome** : Compilation effectuée sans environnement Node.js via le binaire `tailwindcss.exe`.
- **Typographies et bibliothèques locales** :
  - Polices *Newsreader* et *Hanken Grotesk* hébergées localement dans `static/fonts/`.
  - GSAP, ScrollTrigger et Lenis hébergés en local dans `static/vendor/`.
- **Accessibilité motrice** : Détection de `prefers-reduced-motion` dans `motion.js` pour désactiver les animations GSAP et Lenis pour les utilisateurs sensibles.

---

### 6. Compatibilité Python 3.14 et test runner
- **`Py314DiscoverRunner`** : Python 3.14 a renforcé la vérification des packages lors de la découverte `unittest`. Un runner personnalisé dérivé de `DiscoverRunner` a été configuré dans `shop/runner.py` pour garantir l'exécution transparente de `python manage.py test`.
