# Deux campagnes manuelles — contrat d’exécution #126

Pour le choix des scénarios, le formulaire manuel et l’interprétation des
résultats, consulter le [guide utilisateur](manual-test-campaign-guide.md).
La consolidation 018+019 ajoute des résumés lisibles et exige toutes les
lectures planifiées réussies ainsi qu’une session encore active dans les
compléments HA ordinaires ; seule la reconnexion tolère une lecture échouée
avant récupération attestée. Elle préserve les plafonds ci-dessous.

La tâche **028**, arbitrée le 30/10/2026, remplace la seule simulation HA
session-reconnect par une [inhibition Pong de banc isolée](ha-controlled-reconnect.md)
après 120 s, reprise avant 240 s et stabilité 120 s. Le code HA installé et ses
Pong ne changent pas. La cause historique du défaut session-reuse reste inconnue ;
sa correction est reportée conformément au périmètre de première livraison.

Contrat courant : **HOBEN-126-EXPERIMENTAL-TEST-PARITY-027**, selon le
[commentaire MANAGER canonique](https://github.com/Guillaume0385/ha-hoben-community/issues/126#issuecomment-6435985641)
et la décision propriétaire du **29/10/2026** dans #126. L’arbitrage est clos :
reconnexion expérimentale individuelle 600 s, ancien parent all 3000 s ; les anciennes valeurs
480/2820 s sont historiques. Les plafonds nouveaux sont
des décisions de conception testées offline, sans validation réelle revendiquée.
Les plans 004/005 et contrats de preuve antérieurs restent des archives ; leurs
catalogues fermés sont réutilisés, leurs admissions historiques ne sont pas
raccordées à ces deux nouvelles voies.

## Sélection courante #258-A1

Les catalogues individuels historiques restent intacts. Les listes `all` sont
explicites et séparées dans le contrat Python, le validateur Node indépendant
et les seuls rapports de refus YAML. Les anciennes listes `all` ne sont pas
acceptées comme rapports courants ; leurs preuves restent historiques.
`all` protocole exclut la recherche H1/H2 scientifiquement non concluante.
`all` HA conserve les deux observations à une acquisition (`open-errors`,
`cleanup`) ; les autres imposent des lectures répétées sur un worker sans
`push_updates=True`, contrairement au plugin distribué. Ils restent individuels.
Ce sous-ensemble HA ne prouve pas DataUpdated, silence, disponibilité après perte,
reconnexion du mode push ou bootstrap #220. Aucune implémentation individuelle
ni politique d'arrêt n'est modifiée. Les marges parent historiques 150/270 s
sont conservées, les plafonds absolus diminuent à 1200/420 s ; ce ne sont pas
des mesures de durée réelle ni des gains CI démontrés.

## Admission et branches

[Protocole](../.github/workflows/hoben-protocol-manual.yml) et
[HA](../.github/workflows/hoben-ha-manual.yml) : uniquement workflow_dispatch,
dépôt exact, actor **et triggering_actor** Guillaume0385, refs natives
experimental/main, scénario allowlisté. Reruns autorisés. Aucun prérequis
PR/merge/revue/CI, comparaison de SHA d’admission, claim ou API GitHub.
Le parent répète les contrôles du contexte avant de lire l’identité.

`Use workflow from` choisit le YAML/code ; les checkouts utilisent github.sha,
sans substitution de branche. Cette PR concerne uniquement experimental.
Disponibilité du formulaire/main et politiques effectives d’environnement
ne sont pas attestées par les tests offline. Promotion main et tout lancement
réel nécessitent une autorisation distincte.

Trois jobs : admission sans checkout/secret ; collect protégé par
hoben-experimental ou hoben-live ; result sur un nouveau runner sans
environnement ni secret Hoben. Collect et result ont seulement contents:read.
Les approbations/attentes natives configurées restent obligatoires, sans bypass
ni modification de Settings. Mutex commun hoben-read-only-observation,
cancel-in-progress=false, queue=max, identique au workflow historique inchangé.

## Protocole

| Scénario | Plafond absolu, cleanup compris | Opérations et preuve |
| --- | --- | --- |
| tls-only | 15 s | TLS système vérifié vers myhoben.fr:465, aucun message applicatif. |
| session-open | 30 s | Une ouverture V4 avec l’identité initiale documentée, aucune lecture Modbus ni association. |
| read-v4-state | 45 s | Une ouverture et lecture V4 de 20 registres fixes, valeurs jetées. |
| h1h2 | 1800 s | Collecteur historique : 6 H1 + 6 H2, 90 s et 1 Mio RX par session. SUCCESS opérationnel exige 12/12 lectures, collecte complète sans erreur et cleanup ; aucune frontière universelle prouvée. |
| session-300 | 360 s | Observation existante : 300 s utiles, trois ouvertures, six lectures maximum espacées d’au moins 60 s, 1 Mio RX total, Ping/Pong et réponse corrélée. |
| session-reconnect | 600 s | Collecteur historique et NoPongAfter120 : inhibition des seuls Pong du client de test dès T0+120 s sur la première génération. Perte puis réouverture avant T0+240 s, lecture corrélée, Pong rétablis et 120 s stables sur la même génération ; trois ouvertures, dix lectures maximum à cadence >=60 s, 1 Mio RX total. |
| all | 1200 s | tls-only, session-open, read-v4-state, session-300, session-reconnect ; maxima 1050 s, marge 150 s. H1/H2 reste individuel. |

TLS et ouverture réutilisent AsyncTlsTransport/V4Lifecycle/V4Session ; la session
300 réutilise son observateur et ses budgets. H1/H2 réutilise boundary_capture,
ses protections et son calendrier sans changer ses hypothèses historiques.
Le rapport de campagne en projette seulement les compteurs nécessaires ; les
chronologies privées ne sont pas publiées par cette voie.
Les compteurs Ping/Pong non mesurés dans ce résumé H1/H2 restent null.

T0 est la première ouverture strictement acceptée, pas le lancement du processus.
La politique cesse uniquement de répondre aux Ping par des Pong du client de
**test expérimental**, puis rétablit les Pong sur une nouvelle génération. Elle
n'envoie aucune commande au serveur/poêle, ne ferme pas un transport pour
fabriquer une perte et ne prétend pas prouver une causalité serveur. La voie HA
de production et ses limites restent distinctes et inchangées.

### Correspondance des collecteurs et preuve

| Étape actuelle | Référence historique réutilisée | Orchestration / contrat |
| --- | --- | --- |
| session-300 | [run_session_300.py:observe](../scripts/run_session_300.py) | [protocol_campaign_collect.py:collect](../scripts/protocol_campaign_collect.py), vrai V4Lifecycle/V4Session et Session300 ; 300 s utiles, plafond 360 s. |
| session-reconnect | [session_suite.py:_observe_reconnect](../scripts/session_suite.py) et [NoPongAfter120](../custom_components/hoben/v4_no_pong.py) | Même propriétaire partagé, SessionReconnect, trois ouvertures maximum ; fenêtre fonctionnelle historique de 360 s, plafond absolu 600 s. Aucun appel à observe_natural(). |
| h1h2 | [boundary_capture.py:run_campaign](../scripts/boundary_capture.py) | Douze captures privées et nettoyage historiques inchangés ; plafond 1800 s. |
| all / isolement | [run_campaign.py:run/execute](../scripts/run_campaign.py) | ACK après armement de la deadline, min(deadline parent, deadline étape), cleanup/reaping avant la suivante ; parent 1200 s et formulaire workflow_dispatch uniquement. |
| Projection / publication | [contrat Python](../scripts/campaign_runtime_contract.py) et [validation Node](../.github/scripts/campaign-report.cjs) | Deux validations indépendantes, données fermées, bornes individuelles/globales et interprétation explicite du résultat. |

Le collecteur de reconnexion conserve par défaut sa validation historique.
Son projecteur privé permet au worker actuel d'utiliser le résultat existant
sans fabriquer des anciennes preuves PR/merge : la véritable provenance de la
campagne est ajoutée par son parent admis. Les temps et générations sont figés
**au moment de la décision, avant cleanup**, qui invalide ensuite ces états.
Les deux collecteurs historiques possèdent leur teardown ; le wrapper ne leur
accorde pas un deuxième délai de nettoyage.

Le témoin public porte le mode fermé `pong_inhibition_after_120s`, le résultat
catégoriel, `boundary_proven=false`, les générations expérimentales, le nombre
de lectures corrélées sur la génération reprise, les compteurs de Pong inhibés/
rétablis et les instants relatifs de perte/réouverture. SUCCESS exige une
inhibition réellement exercée, une perte après au moins 120 s, réouverture
strictement avant 240 s, 120 s stables, une lecture corrélée et un Pong après
reprise. Une nouvelle ouverture seule, un job fini, une perte précoce ou une
exception TLS sans EOF/CloseClient observable ne suffisent pas.

Sans inhibition/perte/récupération attestée : INCONCLUSIVE. Timeout, dépassement
de budget, protocole refusé ou cleanup échoué : FAILURE. Une étape non commencée
reste NOT RUN ; le parent interdit tout ACK ultérieur après échec ou échéance.
Les anciens témoins incomplets restent lisibles mais ne peuvent pas revendiquer
le succès du nouveau contrat sans preuves d'inhibition et de temporalité.
`transport` ne prouve ni EOF TLS ni cause serveur ; CloseClient conserve sa
catégorie et son sous-code. Les 48 octets d'OpenedClient restent un préfixe,
jamais une longueur totale universelle. Aucun RX brut, identifiant, registre,
valeur domestique ou texte d'exception libre n'est ajouté au rapport.

Validation uniquement hors ligne : horloges/transports synthétiques, maintien
300 s, inhibition à 120 s, récupération/stabilité, cas sans perte/Pong, annulation,
cleanup, deadlines et rejets Python/Node de preuves falsifiées. **Tests réels :
NOT RUN.** La livraison n'autorise aucun dispatch ou rerun réel.

## Home Assistant

| Scénario | Plafond absolu, cleanup compris | Observation |
| --- | --- | --- |
| hoben-live | 360 s | Socle #112 inchangé : 300 s utiles monotones, collecte 330 s, six refreshs, deux ouvertures, preuve finale de continuité. |
| open-errors | 90 s | Premier refresh du vrai coordinator et catégorie de son éventuelle erreur ; aucun credential volontairement invalide. |
| refresh-v4 | 120 s | Deux refreshs et nouveaux objets HobenCoordinatorData issus du décodage V4. |
| session-reuse | 180 s | Trois refreshs, même génération et séquences corrélées successives. |
| session-reconnect | 600 s | Banc HA isolé R5 : Pong de la première génération inhibés après 120 s, perte effective puis première reprise avant 240 s. Cleanup et lecture fraîche corrélée par reprise, Pong rétablis et stabilité 120 s après la dernière ouverture. Trois ouvertures, six refreshs maximum ; aucune panne par fermeture locale. Sans preuve complète, aucun SUCCESS. |
| cleanup | 60 s | Ouverture/lecture puis fermeture effective, état arrêté et génération nettoyée. |
| availability | 120 s | Deux refreshs, état last_update_success/data du vrai coordinator et catégories d’erreur ; aucune disponibilité fictive. |
| all | 420 s | open-errors puis cleanup, indépendants ; maxima 150 s, marge 270 s. Acquisition initiale/fermeture seulement, pas validation push complète. |

Les compléments ont six refreshs et deux ouvertures maximum, sauf R5 qui utilise
les **trois** ouvertures déjà arbitrées pour le seul banc `session-reconnect`.
La factory isolée conserve les vrais propriétaires, sans modifier l'API du
client distribué. All
vérifie aussi les plafonds globaux de quatre ouvertures et douze refreshs (deux acquisitions planifiées).

Le worker réutilise collect() de #112 : véritables HomeAssistant/ConfigEntry,
HobenClient persistant et HobenDataUpdateCoordinator, persistance privée du
DeviceGuid, fermeture du client et arrêt de HA. L’observateur #112 reste l’unique
implémentation de la preuve hoben-live 300 s. Les nouveaux observateurs utilisent
les mêmes objets ; aucun client ou coordinator de remplacement en exécution.
Les données/snapshots domestiques ne sont jamais projetés.

Les cas négatifs et la gestion des erreurs sont vérifiés avec de vrais objets
HA sur transports **simulés** offline. Un succès réel d’open-errors atteste une
ouverture/lecture réussie, pas une erreur d’authentification qui ne serait pas
survenue. Une erreur rencontrée est publiée sous une catégorie fermée et donne
FAILURE. La disponibilité décrite est celle du coordinator, contrat utilisé
par les entités existantes ; aucune campagne ne fabrique une panne pour tester
un changement de disponibilité.

Le superviseur/gardien C2a commun impose **1 Gio mémoire agrégée**, swap nul,
**128 PID/threads**, namespace privé, rootfs/code en lecture seule, tmpfs borné,
worker sans capacités sous UID/GID 65534 et logs Docker désactivés. Les plafonds
ne sont pas additionnés simultanément entre scénarios. Les délais sont armés
avant les appels Docker et le démarrage ; chaque appel consomme le délai
original, transmis au gardien. Les modes historiques restent limités à 360 s ;
seul le nouveau mode fermé de reconnexion HA accepte 600 s.
Le champ useful_ms du superviseur reste 300000 pour hoben-live et null pour
les compléments, qui n’ont pas de fenêtre utile minimale imposée. Aucune durée
fictive ne remplace cette absence de minimum.

**Aucun quota, compteur ou proxy RX HA.** Les champs réservés aux mesures
protocolaires sont null dans les métriques HA. Les ouvertures/lectures sont
des témoins typés publics du client réel, avec plafond courant de deux tentatives
et six lectures ; une génération seule ne prouve pas une réponse corrélée.

## Supervision, données privées et rapports

run_campaign.py possède les deadlines monotones par scénario et du parent,
arme avant ACK, puis réape le groupe avant toute étape suivante. Les identités
ne vont au worker que par pipe ; aucun token GitHub/Actions/OIDC, fichier de
commande Actions, secret en argv, Docker Env ou journal privé n’est transmis.
Les deux campagnes ne demandent que le secret `HOBEN_USER_GUID`, validé et
normalisé avant collecte. `HOBEN_DEVICE_GUID` n’est plus un secret d’entrée,
n’est ni lu ni injecté par ces workflows. Le pipe privé conserve sa structure :
le DeviceGuid de départ est exclusivement `INITIAL_DEVICE_GUID` (32 zéros),
valeur normale documentée dans protocol.md §4, jamais une identité attribuée
fabriquée. Le gestionnaire partagé/le vrai client HA adopte le DeviceGuid d’un
OpenedClient valide et le réutilise dans la session ; H1/H2 conserve également
son mécanisme existant de réutilisation entre captures. Aucun GUID n’est exporté.
Un utilisateur absent/invalide reste refusé ; un défi d’autorisation ne provoque
aucune association ni envoi de code. L’ancien point d’entrée #112 conserve son
exigence d’identité persistée ; seule l’entrée des nouvelles campagnes accepte
la valeur initiale documentée. Cette correction locale ne prouve aucun succès
d’ouverture réel ni panne TLS/serveur dans le run #40768329824.

Pour H1/H2, le parent possède le dossier privé 0700 et le supprime après
réapage, y compris si le worker a été tué avant son finally. Les captures et
identités ne quittent jamais collect. En HA, identité via stdin/pipe privé,
configuration dans le tmpfs du cgroup ; le gardien termine le namespace même
si l’observateur hôte disparaît. Absence de contrôle mémoire/PID, configuration
Docker divergente, reçu absent ou mode erroné : refus, sans repli sur l’hôte.

Le JSON fermé contient ref/SHA/run_id/run_attempt **informatifs**, statuts par
scénario, compteurs, booléens et catégories allowlistées, détail HA de 8192 octets
maximum, histogrammes protocolaires 07/1B si observés et sous-code CloseClient
numérique. Aucun GUID, RX brut, registre, valeur domestique ou exception libre.
Enveloppe totale **64 Kio**, donc base64 inférieur à 88 Kio pour le transfert
par sortie/env Actions ; fichiers/symlinks/taille/JSON canonique vérifiés.

Projection Python puis validation Node indépendante avant transfert, et de
nouveau sur le runner result. Les métriques HA sont recalculées depuis les
témoins, et les statuts depuis les critères. Horloge synthétique ne vaut pas
preuve live. La provenance ancienne PR/merge n’est jamais fabriquée pour
satisfaire un validateur historique ; ses seules vérifications logiques sont
partagées avec les nouveaux rapports.

Le parent marque collection_result=pending. Result remplace cet état par le
résultat effectif du job collect et recalcule le verdict : un job échoué ou
annulé ne produit aucun artefact global SUCCESS, même si certaines étapes sont
positivement attestées. Rapport absent/invalide : NOT RUN par scénario et
FAILURE global, aucun upload. NOT RUN signifie absence de preuve suffisante,
pas preuve qu’aucune tentative réseau n’a pu exister.

La correction 022 distingue les refus du parent avant worker par une projection
fermée : `context_refused`, `identity_refused`, `worker_failure`,
`report_refused`. Seul le nom de catégorie est émis dans une annotation d’erreur,
jamais l’exception, les entrées, des caractéristiques d’identité (présence,
taille, hash, préfixe), l’environnement ou un RX. Le code de sortie reste 1.
Ces catégories identifient une phase locale, pas une cause distante Hoben.

Après contexte entièrement validé et création exclusive du dossier privé,
un échec de préparation produit si possible le même schéma de rapport fermé :
première étape NOT RUN avec catégorie, suivantes NOT RUN / previous_failure,
aucune observation, compteurs nuls/non mesurés et cleanup non attesté.
`collection_result=failure`, `actions_result=FAILURE`. La provenance Actions
informative existante reste la seule métadonnée ; aucune empreinte d’identité.
Ce rapport passe les validateurs Python/Node existants ; prepare reste exécuté
avec `always()` et result peut publier le diagnostic validé sur son runner
sans secrets, avec verdict global FAILURE et rétention inchangée de sept jours.

Contexte non vérifiable, dossier existant/symlink, écriture impossible ou entrée
déjà effectuée dans run() : aucun nouveau reçu pré-worker n’est fabriqué.
Un rapport absent/invalide conserve le refus de publication existant. Aucune
identité n’est réparée, aucun format n’est assoupli et aucun retry live ajouté.
Une allocation partielle de pipes est nettoyée avant le retour du parent.

Les quatre runs réels #40705976259, #40706002568, #40706104688 et #40706130906
sur ef0b7c6 ont admission SUCCESS, capture/prepare/result FAILURE, sans artefact
ni motif catégoriel exploitable. Les tests synthétiques reproduisent l’absence
antérieure de rapport/diagnostic sur refus de préparation, ainsi qu’une fuite
de descripteurs sur échec d’allocation ; ils **n’établissent pas la cause réelle**
de ces quatre runs. La validation d’identité demeure une hypothèse. Aucun test
réel, dispatch ou rerun n’est lancé par cette correction ; la prochaine
validation réelle exige toujours une autorisation distincte du propriétaire.

### Contrat courant #126/030 : verdict opérationnel et continuation sûre

H1/H2 est SUCCESS uniquement pour six sessions de chaque mode, douze ouvertures,
douze lectures tentées et douze réponses corrélées, `completed=true`,
`cleanup=true`, `error=none`, dans les plafonds validés. Toute session/lecture
manquante, erreur ou preuve de nettoyage absente donne FAILURE. C'est un
**succès opérationnel de la collecte, hypothèses inchangées** : aucun total
OpenedClient n'est déduit. `boundary_proven=false` et `h2_hypothesis_only`
restent inchangés dans les preuves historiques applicables. Le plan historique
`protocol_campaign_plan.py` et les collecteurs/timelines ne changent pas de
contrat scientifique ; le verdict courant Python/Node porte sur la campagne.

`protocol/all` garde son arrêt après FAILURE ou NOT RUN ; une reconnexion
INCONCLUSIVE avec cleanup peut laisser continuer, sans valider la campagne.

`ha/all` tente les deux scénarios sélectionnés dans l'ordre même après un FAILURE fonctionnel
(par exemple acquisition initiale non validée), exclusivement après reçu parent
`observed` et preuves validées : superviseur `started`, `reason=completed`,
`reaped=true`, isolation `network=fixed_tls` et plafonds exacts, sans OOM ni
limite PID ; cleanup client terminé, propriétaire arrêté, génération courante
nettoyée et aucun échec de cleanup. Le parent accepte `observed` seulement après
fin normale/réapage du worker externe et suppression du dossier privé. Un
simple booléen cleanup sans détail propriétaire/superviseur ne suffit pas.
Le scénario conserve son FAILURE et ses compteurs, indépendamment des suivants.

Refus/admission, worker non terminé, isolation non attestée, cleanup absent,
annulation ou limite épuisée arrêtent la suite : scénarios restants NOT RUN
avec catégorie fermée (`supervisor_refused`, `cleanup_failed`, `worker_failure`,
`timeout`, `cancelled`, `memory`, `processes`, `budget`, ou refus parent).
Le parent vérifie encore annulation et deadline absolue avant chaque lancement,
avec sa réserve de deux secondes ; il n'alloue aucun budget supplémentaire.
Les plafonds par scénario limitent les deux workers à quatre ouvertures et
douze lectures au plus, dans les maxima globaux courants 4/12,
420 s, 1 Gio et 128 PID par worker isolé. Aucun chevauchement n'est autorisé.
Les validateurs Python et Node refusent indépendamment tout enchaînement après
une étape dont ces preuves de sûreté manquent.

La [correction de fermeture #126/031](ha-controlled-reconnect.md#fermeture-suspendue-après-perte--correction-031)
attend le close déjà engagé avant une reprise normale et conserve toute preuve
d'annulation réelle. Elle ne modifie ni ces critères, ni les plafonds, ni les gates.

Le résultat global est SUCCESS uniquement si chaque étape est SUCCESS et le
job collect a réussi. FAILURE, INCONCLUSIVE ou NOT RUN ne sont jamais effacés
par une réussite ultérieure. Un rapport unique conserve les deux lignes HA sélectionnées,
diagnostics, compteurs et durées expurgés ; JSON seul, rétention sept jours,
runner sans environnement Hoben, aucun upload depuis collect.

Les fixtures offline #126/030 démontrent les refus antérieurs puis les verdicts
attendus en Python/Node, la continuation après chacun des sept échecs isolés,
les arrêts sûrs, la publication et les sept succès. Elles ne prouvent aucune
propriété nouvelle du serveur et n'autorisent aucune campagne réelle.

## Validation et limites de livraison

### R4 — preuves de sûreté entre les sept scénarios HA

Historique de #126 : l'ordre à sept scénarios et le plafond 1800 s ci-dessous
sont remplacés par #258-A1. Les mêmes contrôles de sûreté continuent de
s'appliquer aux deux scénarios sélectionnés, sans assouplissement.


[Consigne HOBEN-126-HA-R4-ALL-INDEPENDENT-015](https://github.com/Guillaume0385/ha-hoben-community/issues/126#issuecomment-6664174856),
base `experimental` `276549b0c4dd8e6fb8924c72bc3750287d1220db` après #185.
La poursuite après un KO fonctionnel sûr existait déjà dans #126/030 ; R4
préserve ce mécanisme et renforce ses preuves, uniquement pour `ha/all`.

L'ordre reste hoben-live, open-errors, refresh-v4, session-reuse,
session-reconnect, cleanup, availability. Les sept scénarios gardent leurs
critères propres. R3 dual-session-observation est annulée et hors de cette
liste ; son historique optionnel ne bloque pas all. R5 ne commence pas ici.

Après les contrôles existants de worker/superviseur/cleanup/budget, le parent
et le validateur Node inspectent indépendamment les faits F1 présents :

- Erreur de cleanup, premier/terminal cleanup_failed, propriétaire sans étape
  reaped, pending non nul ou attestation finale de nettoyage absente : arrêt
  cleanup_failed. Cela inclut une tentative d'ouverture non acceptée :
  génération acceptée absente ne signifie pas transport/libération prouvés.
- Annulation F1 : arrêt cancelled. Authentification/autorisation refusée :
  identity_refused. Erreur interne F1 : worker_failure. Un résumé cleanup=true
  ne blanchit aucun de ces faits ; les événements restent dans le rapport.
- Sans F1, le contrat historique validé propriétaire/superviseur reste requis.
  Aucun champ ni schéma n'est ajouté ; la validation structurelle ne certifie
  pas la provenance d'un rapport arbitraire.

Après un préfixe sûr, NOT RUN exige une cause de refus du nouveau worker ou un
arrêt global explicite : previous_failure, not_started, observed ou not_observed
ne justifient pas de sauter les scénarios encore exécutables. Les refus avant
collecte, la deadline et l'annulation conservent leurs contrats. Après un arrêt
de sûreté, le parent n'invoque plus aucun worker et conserve les raisons fermées.

Les résultats FAILURE/INCONCLUSIVE restent visibles même si les scénarios
suivants réussissent ; le global reste FAILURE. Aucun compteur, lecture,
cleanup ou disponibilité n'est réparé pour obtenir SUCCESS. Les scénarios
individuels et protocol/all restent inchangés ; admission, mutex/environnement,
plafonds par étape, 1800 s globales, réserve de deux secondes et quotas gardent
leurs valeurs. Une limite ou annulation interdit toujours un nouveau départ.

RED sur base intacte : neuf poursuites dangereuses du vrai parent, dix-huit
enchaînements falsifiés Python/Node et huit sauts NOT RUN non justifiés ; GREEN
après correction. Les tests couvrent aussi la poursuite avec F1 propre après
chacun des sept KO, les résultats/publications et les arrêts historiques. Ce
sont des fixtures et horloges injectées, pas une nouvelle validation réelle.

Tests déterministes des contrôleurs réellement embarqués, refus/reruns,
scénarios individuels/all, fragmentation/coalescence/Ping/CloseClient, absence
de perte, récupération, perte tardive, annulation, limites, processus résistant,
réapage, suppression privée et publication. Vrai runtime HA sur peers simulés.
Tests C2a de namespace/mémoire/PID toujours network=none ; modes de campagne
testés par moteurs Docker injectés, jamais par une connexion Hoben réelle.

Les quatre checks CI tests/ha-tests/hacs/hassfest restent obligatoires sur le
HEAD de la PR. Cette livraison ne lance aucun dispatch/rerun, claim, approbation,
test réel, commande poêle ou écriture Modbus 06/16/22 et ne fusionne rien.
Les tests offline ne prouvent ni la disponibilité UI/main, ni une politique
d’environnement effective, ni la tolérance réelle du serveur aux campagnes.
Le workflow historique hoben-manual.yml reste inchangé et dans le même mutex.
