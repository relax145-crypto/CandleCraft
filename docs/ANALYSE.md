# Analyse détaillée — CandleCraft

## Entreprise et besoin

CandleCraft est une entreprise fictive de création et vente de bougies parfumées.
Son laboratoire réalise des variantes d'une même senteur, puis les teste dans plusieurs
conditions avant qu'un responsable autorise une formule. Les activités ERP standard :
contacts et fournisseurs, achat de cire/parfum, gestion des articles, inventaire, ventes,
nomenclatures et ordres de fabrication. Besoin spécifique : conserver des observations
sensorielles contextualisées, comparer les variantes et sécuriser la décision technique.

## Processus (diagramme d’activité)

Technicien : créer formule → vérifier composition → lancer essais → créer au moins deux
essais → noter intensité, persistance et homogénéité → terminer essais.
Système : calculer les scores et indicateurs → présenter comparatif.
Responsable : contrôler score moyen, minimum, état des essais → [conforme ?]
- Oui : valider → générer fiche de qualification → préparer ordre de fabrication Odoo.
- Non : rejeter → nouvelle version de la formulation, nouvelle campagne.
Le responsable peut maintenir en essais pour compléter les mesures avant de décider.

## Cas d'utilisation et acteurs

| Acteur | Cas d’utilisation |
|---|---|
| Technicien | Créer formulation (brouillon), lancer campagne, enregistrer les conditions et notes, terminer un essai, filtrer et comparer |
| Responsable qualité | Toutes les opérations technicien ; valider/refuser, consulter les résultats, préparer un OF, imprimer le bilan |
| Odoo fabrication | Réutiliser l'article et sa nomenclature, créer un ordre en brouillon avec origine et référence de qualification |
| Administrateur | Installer module, affecter les rôles, gérer sociétés, importer les articles/contacts |

## Modèle conceptuel

- product.product (1) ← (0..*) candle.formulation : article fini.
- candle.formulation (1) ← (0..*) candle.trial : campagnes de mesure.
- res.users (1) ← (0..*) candle.trial : évaluateur ; également validateur de formulation.
- candle.formulation (0..1) ← (0..*) mrp.production : OF associé à une qualification.
- res.company (1) ← (0..*) candle.formulation : isolation des sociétés.

## Règles et hypothèses

Masse parfum = masse nette × concentration / 100 ; masse cire = masse nette − masse parfum.
Notes entre 0 et 10 ; volume et durée positifs ; concentration dans ]0 ; 20] dans le modèle
pédagogique (ce n'est pas une recommandation technique réelle).
Score sur 100 = 4 × intensité + 3 × persistance + 3 × homogénéité.
Un essai terminé est en lecture seule ; les masses d'une formule sont figées après lancement.
Qualification : au moins 2 essais terminés, aucun essai ouvert, score moyen ≥ seuil (75
par défaut), et tous les scores ≥ 60. Validation réservée au responsable. Une nouvelle
version est nécessaire après rejet ou pour changer la composition.

Les tests enregistrent volume, ventilation, durée et concentration pour permettre la
comparaison de conditions équivalentes. Ils ne déduisent pas une propriété physique à partir
des notes. Pour une vraie validation industrielle : protocole normalisé, conditions de mesure
répétables, jury entraîné, test de combustion et sécurité, limites de concentration selon les
matières, certification appropriée et prise en compte de paramètres supplémentaires.

## Démonstration et soutenance (15 min)

| Temps | Intervenant proposé | Sujet |
|---|---|---|
| 0:00–3:00 | Yahia Ikhlef | Présentation de l'entreprise, besoin et distinction Odoo standard |
| 3:00–6:00 | Taha Echadli | Workflow, acteurs, modèle de données et règles |
| 6:00–9:00 | Hicham Maasri | Architecture Python/XML, sécurité, intégration MRP et déploiement |
| 9:00–14:00 | Ilias Amargui | Démo : essais, refus, validation, graphique, préparation OF |
| 14:00–15:00 | Groupe | Limites, améliorations et conclusion |

Données fictives : Vanille V1 (8 %, 83 et 77, moyenne 80), Vanille V2 (6 %, 63 et 53,
moyenne 58), Cèdre V1 (10 %, 84, 77 et 87, moyenne 82,67), Cèdre V2 au brouillon.
Une comparaison de 8 % et 6 % à conditions identiques illustre un choix, sans conclusion
scientifique sur l'ensemble des parfums.

## Limites et perspectives

Version actuelle : indice sensoriel pondéré et seuils configurables ; aucune estimation
scientifique de dispersion. La saisie est manuelle ; la nomenclature MRP doit être vérifiée
selon la version de formulation. Les essais et formulations sont verrouillés pour la traçabilité.
Pistes : plan d'expériences factoriel, lots de matières, import CSV des capteurs, validation
multicritère, versionnement automatique des nomenclatures et analyse statistique.
