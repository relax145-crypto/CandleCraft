# CandleCraft — Laboratoire olfactif Odoo

**ENSA Khouribga · MGSI 2 · ERP et processus métiers · 2026/2027**  
Yahia IKHLEF, Taha ECHADLI, Hicham MAASRI, Ilias AMARGUI. Encadrement : Pr. Aya Bouchantouf.

## Fonctionnalités

L'entreprise fictive CandleCraft fabrique des bougies parfumées. Le module Odoo Community 18
permet de qualifier une variante de formulation avant de la transmettre à la fabrication :

- Formulations versionnées, article standard, masse cire/parfum calculée, concentration et seuil.
- Essais datés en contexte contrôlé (volume en m³, ventilation, durée, concentration héritée),
  évaluation sensorielle, scores, recherche, calendrier et comparaison graphique/tableau croisé.
- Qualification côté serveur : deux essais terminés au minimum ; aucune mesure ouverte ;
  moyenne >= seuil configuré (75 par défaut) et aucun score < 60.
- Le technicien saisit les campagnes et essais ; le responsable qualité valide/rejette, peut
  préparer un ordre de fabrication avec une nomenclature standard et imprimer la fiche QWeb.
- Une formulation ou un essai achevé est verrouillé ; pour modifier une formule testée,
  créer une nouvelle version. Aucun calcul ni score n'est une certification de sécurité.

Score sur 100 = 4 × intensité + 3 × persistance + 3 × homogénéité (notes de 0 à 10).
Les paramètres ambiants sont enregistrés pour comparer des essais à conditions comparables :
le score est descriptif et non une prédiction physique. Les données démo sont fictives.

## Installation 1 — Windows (Odoo Community 18)

1. Installer Odoo Community 18 et PostgreSQL depuis le [site officiel](https://nightly.odoo.com/18.0/nightly/exe/).
2. Créer une base nommée **CandleCraft**, sélectionner français, renseigner une adresse
   administrateur et un mot de passe local fort ; cocher les données de démonstration si souhaité.
3. Copier le dossier `addons/candlecraft_olfactory` vers un répertoire d'addons personnalisé.
   Dans **odoo.conf**, ajouter ce répertoire à `addons_path` en conservant les chemins existants.
   Redémarrer le service Odoo (services.msc).
4. Ouvrir http://localhost:8069, activer le mode développeur (Paramètres),
   Applications → Mettre à jour la liste des applications, chercher **CandleCraft**, Installer.
5. Paramètres → Utilisateurs et sociétés → Utilisateurs : attribuer à l'opérateur le groupe
   *Technicien laboratoire* ou *Responsable qualité*. Le compte administrateur est initialement responsable.
   Renommer la société de la base en CandleCraft. Installer Ventes/Achats/Comptabilité selon les TP.
6. Reprendre les contacts/articles/fournisseurs de vos TP par export CSV Odoo Online et import local,
   ou utiliser les articles représentatifs de démonstration du module et compléter les données.

Le module a besoin de `mrp`, `stock`, `product` ; Odoo installe automatiquement les dépendances.
Pour le rapport PDF natif, vérifier que wkhtmltopdf est installé conformément à la documentation Odoo.
La vue graphique et pivot sont utilisables même sans wkhtmltopdf.

## Installation 2 — Docker (alternative)

Installer Docker avec Compose, puis depuis le répertoire du projet :
```bash
cp .env.example .env
# Modifier POSTGRES_PASSWORD dans .env avant de lancer la pile
docker compose up -d db
docker compose run --rm odoo odoo -d CandleCraft -i candlecraft_olfactory,sale_management,purchase --stop-after-init
docker compose up -d odoo
```
Sur Windows PowerShell, remplacer `cp` par `Copy-Item` si nécessaire. Ouvrir http://localhost:8069.
Lors d'une initialisation CLI standard, le compte administrateur initial est admin/admin ;
modifier immédiatement le mot de passe et renseigner les paramètres de sécurité de la base.
Ne pas exposer le service sur Internet. Le port est lié à la boucle locale.
Pour mettre à niveau, sauvegarder la base puis arrêter le service Odoo et utiliser
`docker compose run --rm odoo odoo -d CandleCraft -u candlecraft_olfactory --stop-after-init`.

## Scénario de démonstration (4 minutes)

1. Ouvrir CandleCraft → Formulations → Vanille Ambre V1 et observer les masses et la qualification.
2. Ouvrir Cèdre V1 (en essais). Les résultats illustratifs sont visibles et qualifiables.
3. Cliquer Valider en tant que responsable ; la barre d'état change et les champs deviennent verrouillés.
4. Revenir à Vanille V1 validée → Préparer une fabrication. Vérifier article, nomenclature, origine
   et lien formulation. Enregistrer le brouillon d'OF sans confirmer une fabrication réelle.
5. Créer une formulation avec 30 % de parfum : refus. Créer une version correcte et lancer les essais.
   Tenter de valider sans deux mesures : refus. Mesurer deux conditions avec notes adéquates :
   8,8,9 → 83 ; 8,7,8 → 77 ; moyenne 80.
6. Comparaison via Analyse comparative → graphique ou pivot, filtrer ventilation. Dans
   Imprimer → Fiche de qualification olfactive, générer le rapport.

La nomenclature de démonstration de Vanille contient 184 unités de cire (1 unité représente 1 g)
et 16 unités de parfum (1 unité représente 1 g). Cette nomenclature correspond à V1 uniquement.
Avant une fabrication réelle, le responsable doit vérifier que la nomenclature choisie correspond à la
formule validée ; aucune synchronisation automatique des matières premières n'est effectuée.

## Vérification sur une base vierge

Sur une instance Odoo 18 avec PostgreSQL :
```bash
odoo -d CandleCraft_Test --addons-path=/chemin/addons_odoo,/chemin/CandleCraft/addons -i candlecraft_olfactory --without-demo=all --test-tags /candlecraft_olfactory --stop-after-init
```
Pour vérifier aussi les données de démonstration, créer une autre base et omettre `--without-demo=all`.
Les tests Odoo vérifient calcul, transitions, droits, verrouillage, seuil et valeurs invalides.
Ne pas lancer ces commandes contre une base contenant des données réelles.

## Structure

- `models/` : formulations, essais, extension de l'ordre de fabrication.
- `views/` : menus, formulaires, listes, recherche, calendrier, graphique, pivot.
- `security/` : groupes, ACL, règles sociétés.
- `report/` : action et template QWeb.
- `demo/` : produits, nomenclature, formulations et mesures simulées.
- `tests/` : tests fonctionnels Odoo.
- `docs/` : analyse métier et guide de soutenance.

## Sources de conception

- [Documentation Odoo 18 — Server framework 101](https://www.odoo.com/documentation/18.0/developer/tutorials/server_framework_101.html)
- [Nomenclatures standard](https://www.odoo.com/documentation/18.0/applications/inventory_and_mrp/manufacturing/basic_setup/bill_configuration.html)
- [Contrôles qualité standard](https://www.odoo.com/documentation/18.0/applications/inventory_and_mrp/quality/quality_management/quality_checks.html)

La nomenclature standard décrit les composants et quantités ; les contrôles qualité documentent
des inspections, mais ne sont pas spécifiquement dédiés aux campagnes d'essais de diffusion
olfactive avec paramètres d'ambiance, pondération sensorielle et qualification comparative.
Une recherche ciblée sur l'App Store n'a pas permis d'identifier de module équivalent ;
cela n'est pas une preuve exhaustive d'absence. Le besoin original est cette combinaison précise.
