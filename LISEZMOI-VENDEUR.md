# Guide d'utilisation Vendeur

Bienvenue dans l'espace d'administration de votre boutique de montres. Ce guide pratique d'une page résume l'ensemble des actions courantes pour gérer vos ventes au quotidien.

---

## 1. Accéder à votre espace de gestion
- Ouvrez votre navigateur et rendez-vous sur l'adresse : **`/gestion/`** (par exemple `https://votre-boutique.bj/gestion/`).
- Saisissez votre identifiant et votre mot de passe administrateur.
- Pour changer votre mot de passe à tout moment, cliquez sur l'entrée **Utilisateurs** puis sur votre compte.

---

## 2. Traiter une commande
Toutes les commandes arrivent sous l'onglet **Commandes**.
- **Filtres rapides** en haut de page pour cibler l'essentiel :
  - *À traiter* : commandes payées en attente d'expédition ou commandes WhatsApp reçues.
  - *Payées à livrer* : paiements Mobile Money / carte confirmés par la passerelle en ligne.
  - *À régler (WhatsApp)* : commandes passées pour un règlement à la livraison.
  - *Paiement en attente* / *Annulées ou échouées*.
- **Actions rapides disponibles dans la fiche d'une commande** :
  - **Écrire au client sur WhatsApp** : ouvre directement la discussion WhatsApp avec un message prérempli selon l'état de la commande (confirmation, paiement validé ou livraison en cours).
  - **Marquer comme payée** : à utiliser lorsqu'un client règle en espèces ou par Mobile Money direct (une note explicative est requise).
  - **Statut de livraison** : passez la commande à *Confirmée* puis *Livrée* une fois remise au coursier.

---

## 3. Ajouter ou modifier une montre
Sous l'onglet **Montres** :
- Cliquez sur **Ajouter une montre**.
- Renseignez :
  - **Nom** (ex. *Chronographe Royal*)
  - **Prix** en FCFA (chiffre rond, ex. `35000`)
  - **Catégorie** (*Homme*, *Femme* ou *Mixte*)
  - **Photo principale** de la montre
  - **Description courte** (90 caractères max pour un affichage soigné)
  - **Nouveauté** : cochez la case pour faire apparaître la montre dans la section « Nos nouveautés » de l'accueil.
- **Ajouter des variantes de couleurs** :
  - Au bas du formulaire, la section *Variantes de couleur* vous permet d'ajouter autant de coloris que souhaité (Nom de couleur, code hexadécimal couleur ou sélecteur visuel, et photo spécifique à cette couleur).

---

## 4. Passer une montre en indisponible
La gestion de votre boutique fonctionne sur le principe de disponibilité (sans décompte complexe de stock) :
- Depuis la liste des montres, décochez simplement la case verte dans la colonne **Disponible** ou sélectionnez plusieurs montres et choisissez l'action **« Marquer comme indisponible »**.
- **Ce qui se passe sur le site** :
  - La montre reste visible dans le catalogue pour susciter l'intérêt, mais avec une étiquette claire *« Indisponible »* et une photo estompée.
  - Le bouton d'ajout au panier et la commande sont automatiquement désactivés.
  - Dès qu'un nouvel arrivage est reçu, recochez simplement la case pour la rendre immédiatement achetable.

---

## 5. Importer un catalogue complet (Fichier ZIP)
Si vous avez beaucoup d'articles à insérer :
- Rendez-vous sur **Importer un catalogue**.
- Préparez une archive ZIP contenant :
  1. Le fichier `catalogue.csv` (encodé en UTF-8, séparateur point-virgule `;`).
  2. Un dossier `photos/` avec vos fichiers images.
- Un modèle prêt à l'emploi est disponible à la racine du projet (`reference/catalogue-modele.csv`).
- **Sécurité** : Le système contrôle l'intégralité du fichier avant tout enregistrement. S'il y a la moindre erreur (prix non numérique, photo manquante), la ligne exacte et la cause vous sont précisées en français afin de corriger votre fichier avant d'importer.

---

## 6. Modifier le nom de la boutique, le contact et WhatsApp
Dans l'onglet **Réglages** :
- **Nom de la boutique** : modifie automatiquement le nom partout sur le site (titres, bas de page, messages).
- **Numéro WhatsApp** : saisissez votre numéro au format international sans espace (ex. `2290140511967`).
  > *Rappel : Depuis la réforme de novembre 2024, les numéros béninois comportent 10 chiffres (préfixe `01`).*
- **Frais de livraison** : mettez `0` pour afficher « Livraison offerte », ou saisissez le montant forfaitaire en FCFA.
- **Logo** : vous pouvez téléverser votre propre logo (PNG transparent recommandé) ou laisser le symbole par défaut.

---

## 7. Conseils pour vos photos d'articles
Pour un rendu visuel digne des plus grandes maisons d'horlogerie :
1. **Format conseillé** : PNG avec fond transparent, ou photo sur fond uni blanc / épuré.
2. **Dimensions recommandées** : minimum 600 × 840 pixels (le système optimise et redimensionne automatiquement les images lourdes).
3. **Poids** : 2 Mo maximum par photo.
4. **Cadrage** : Cadrez la montre bien au centre pour un alignement régulier dans les grilles du catalogue.
