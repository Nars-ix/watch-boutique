# Boutique de Montres — Plateforme E-Commerce Django

Site e-commerce complet pour une boutique de montres avec paiement en ligne en action principale (FedaPay : Mobile Money MTN / Moov / Celtiis et cartes bancaires), commande WhatsApp en option secondaire, et espace d'administration épuré pour le vendeur.

---

## 1. Prérequis & Dépendances
- **Python 3.12+** (testé et compatible avec Python 3.14).
- **Paquets autorisés** (`requirements.txt`) :
  - `django==5.2.18` (LTS)
  - `pillow==12.1.1`
  - `gunicorn==25.1.0`
  - `whitenoise==6.12.0`
  - `django-axes==8.3.0`
  - `requests==2.33.1`
- **Tailwind CSS CLI autonome** (fourni à la racine : `tailwindcss.exe`, aucun runtime Node.js requis).
- **Polices et bibliothèques frontend** : toutes servies en local (`static/fonts/`, `static/vendor/`).

---

## 2. Installation & Démarrage local

### Cloner et préparer l'environnement virtuel
```bash
# Créer et activer l'environnement virtuel
python -m venv .venv

# Windows PowerShell :
.venv\Scripts\Activate.ps1
# Linux / macOS :
source .venv/bin/activate

# Installer les dépendances
pip install -r requirements.txt
```

### Initialiser la base de données
```bash
# Appliquer les migrations
python manage.py migrate

# Créer le compte administrateur initial (défaut : admin / admin123456 ou défini par variables d'environnement)
python manage.py ensure_admin

# Initialiser le catalogue de démonstration (7 montres sans photos, 4 couleurs chacune)
python manage.py seed_demo
```

### Compilation des feuilles de style Tailwind
Pour recompiler le CSS avec le binaire autonome :
```bash
# Compilation optimisée pour la production :
.\tailwindcss.exe -i ./static/css/src/input.css -o ./static/css/styles.css --minify

# Mode écoute continue lors du développement :
.\tailwindcss.exe -i ./static/css/src/input.css -o ./static/css/styles.css --watch
```

### Lancement du serveur de développement
```bash
python manage.py runserver
```
- Boutique publique : `http://127.0.0.1:8000/`
- Catalogue : `http://127.0.0.1:8000/boutique/`
- Espace Vendeur : `http://127.0.0.1:8000/gestion/`

---

## 3. Configuration des Variables d'Environnement

Créez un fichier `.env` ou définissez les variables d'environnement système :

| Variable | Description | Valeur par défaut |
|---|---|---|
| `SECRET_KEY` | Clé secrète Django (à sécuriser en production) | Clé de secours locale |
| `DEBUG` | Mode débogage (`True` ou `False`) | `True` en dev |
| `ALLOWED_HOSTS` | Hôtes autorisés séparés par des virgules | `127.0.0.1,localhost` |
| `PAYMENT_PROVIDER` | Fournisseur de paiement actif (`fedapay` ou `fake`) | `fake` en dev / test |
| `FEDAPAY_SECRET_KEY` | Clé API secrète fournie par FedaPay | `""` |
| `FEDAPAY_ENVIRONMENT` | Environnement FedaPay (`sandbox` ou `live`) | `sandbox` |
| `FEDAPAY_WEBHOOK_SECRET` | Secret de signature du Webhook FedaPay | `""` |
| `ORDER_EXPIRY_HOURS` | Délai d'expiration des commandes impayées (heures) | `24` |
| `ADMIN_USERNAME` | Nom d'utilisateur admin pour `ensure_admin` | `admin` |
| `ADMIN_PASSWORD` | Mot de passe admin pour `ensure_admin` | `admin123456` |
| `EMAIL_HOST` | Hôte SMTP pour les alertes de commandes | `""` (console si vide) |
| `EMAIL_PORT` | Port SMTP | `587` |
| `EMAIL_HOST_USER` | Identifiant SMTP | `""` |
| `EMAIL_HOST_PASSWORD` | Mot de passe SMTP | `""` |
| `EMAIL_USE_TLS` | Activer TLS (`True` / `False`) | `True` |

---

## 4. Configuration FedaPay (Bac à sable & Production)

### 1. Mode Bac à Sable (Test)
1. Créez un compte sur [sandbox.fedapay.com](https://sandbox.fedapay.com).
2. Récupérez votre **Secret API Key** commençant par `sk_sandbox_...`.
3. Configurez les variables d'environnement :
   ```env
   PAYMENT_PROVIDER=fedapay
   FEDAPAY_ENVIRONMENT=sandbox
   FEDAPAY_SECRET_KEY=sk_sandbox_votre_cle_ici
   FEDAPAY_WEBHOOK_SECRET=votre_secret_webhook
   ```

### 2. Mode Production (Live)
1. Validez votre compte marchand sur [fedapay.com](https://fedapay.com).
2. Récupérez votre clé secrète `sk_live_...`.
3. Configurez :
   ```env
   PAYMENT_PROVIDER=fedapay
   FEDAPAY_ENVIRONMENT=live
   FEDAPAY_SECRET_KEY=sk_live_votre_cle_ici
   FEDAPAY_WEBHOOK_SECRET=votre_secret_webhook_live
   ```

### 3. URL de Webhook à configurer chez FedaPay
Dans votre tableau de bord FedaPay > **Paramètres** > **Webhooks** :
- **URL du webhook** : `https://votre-domaine.com/paiement/webhook/fedapay/`
- **Événements à écouter** : `transaction.approved`, `transaction.canceled`

---

## 5. Exécution des Tests Unitaires

Le projet inclut une suite de 22 tests automatisés couvrant tous les flux critiques :
- Réponses HTTP 200 et 404
- Filtrage catalogue (catégories, recherche, disponibilité, tris)
- Calcul serveur des prix (prix envoyés par le navigateur ignorés)
- Blocage à la commande des montres indisponibles
- Normalisation du téléphone béninois (format 10 chiffres `01...` et rejet strict des anciens 8 chiffres)
- Idempotence des webhooks et double vérification d'API
- Rejet des incohérences de montants (détection anti-fraude)
- Réessai de paiement et bascule WhatsApp sur la même commande
- Expiration automatique des commandes
- Importateur de catalogue ZIP / CSV
- Filtre monétaire `fcfa` (`27 000 FCFA`)

Pour lancer la suite de tests :
```bash
python manage.py test
```

---

## 6. Planification de l'expiration des commandes

Pour annuler automatiquement les commandes en attente de paiement après le délai configuré (par défaut 24h) :
```bash
python manage.py expire_orders
```

### Configuration Cron sous Linux
Ajoutez une ligne dans `crontab -e` pour exécuter la commande toutes les heures :
```cron
0 * * * * /chemin/vers/projet/.venv/bin/python /chemin/vers/projet/manage.py expire_orders >> /var/log/expire_orders.log 2>&1
```

---

## 7. Déploiement en Production avec Gunicorn & WhiteNoise

1. Collectez les fichiers statiques :
   ```bash
   python manage.py collectstatic --noinput
   ```
2. Démarrez l'application avec Gunicorn :
   ```bash
   gunicorn config.wsgi:application --bind 0.0.0.0:8000 --workers 3
   ```
3. Configurez un reverse-proxy Nginx avec certificat SSL (HTTPS obligatoire) pour relayer les requêtes vers Gunicorn et servir les téléversements multimédias (`/media/`).

---

## 8. Sauvegarde quotidienne de la base SQLite

SQLite est auto-contenu dans le fichier `db.sqlite3`. Pour une sauvegarde atomique et sans risque de corruption en production, utilisez la commande `.backup` du client sqlite3 :
```bash
sqlite3 db.sqlite3 ".backup '/var/backups/watch_$(date +\%Y\%m\%d_\%H\%M\%S).sqlite3'"
```
À planifier quotidiennement par cron.

---

## 9. Suivi des dépendances (`pip list --outdated`)

La politique du projet impose l'utilisation stricte des versions LTS de Django et des paquets autorisés.
Résultat de `pip list --outdated` :
```text
Package Version Latest Type
------- ------- ------ -----
Django  5.2.18  6.1.2  wheel
```
*Note : Django 5.2.x est la version LTS (support long terme) retenue pour la stabilité en production. La version 6.x n'étant pas encore LTS, le projet reste fidèlement sur la branche 5.2 LTS.*
