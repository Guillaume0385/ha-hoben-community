# Changelog

## En cours — #258, raccord manuel HA nominal 3B3

- Scénario individuel `ha-push-nominal` sur la voie HA protégée experimental :
  initiale V4 unique, deux DataUpdated appliqués, sans polling ni reconnexion.
  Choix historiques et `all`, plugin et permissions restent inchangés.
- Producteurs distincts natif/superviseur/gardien/worker, contrôles effectifs de
  l'image et de l'environnement avant démarrage, origine monotone et budgets
  sans réarmement, fermeture et reaping requis. Absence de preuve après démarrage
  refusée sans inventer NOT RUN ; projection publique doublement validée.
- Réserve externe de 20 s subdivisée sans réarmement : arrêt forcé, constat
  PID nul, suppression du conteneur/volume et absence vérifiée par ID restent
  tentés même sans arrêt coopératif ; preuve manquante ou moteur indisponible
  refusés, sans succès de substitution.
- Vérifications exclusivement hors ligne. [Procédure et limites](docs/manual-test-campaign-guide.md#scénario-ha-nominal-258).
  Aucun essai réel, dispatch ou rerun exécuté par DEV.

## En cours — #258, contrat passif de rapport 3B2

- Contrat Python/Node indépendant, fermé et borné, avec sources natives,
  superviseur et gardien séparées du rapport enfant. Budgets ancrés à l'échéance
  déjà armée, réserves cleanup/arrêt HA/reaping et verdicts conditionnels vérifiés.
- Aucun producteur raccordé, aucune admission créée ni promotion d'une preuve
  offline ; sources obligatoires manquantes refusées. Interfaces restant à
  raccorder en 3B3 dans le [guide](docs/ha-push-nominal-offline.md).
  Workflows, runtime et scénarios historiques inchangés ; tests réels NOT RUN.

## En cours — #258, adaptateur isolé 3B1

- Adaptateur HA push dédié, sans entrée active, réutilisant les témoins 3A
  avec propriétaires réels et deadline absolue injectée. Initiale unique,
  notifications appliquées, absence de polling/reconnexion et cleanup vérifiés
  sur streams synthétiques ; aucun raccord manuel ou changement du plugin.
- Rapport toujours offline et refusé comme preuve manuelle Python/Node ;
  [interface et attestations restant à raccorder](docs/ha-push-nominal-offline.md).
  Tests réels NOT RUN ; 3B2/3B3 restent séparées.

## En cours — #258, préparation manuelle 3A désactivée

- Extraction du collecteur passif de témoins push, avec horloge et vérifications
  injectées, réutilisé par le harnais synthétique existant. Désactivé par défaut,
  sans fabrique de session, entrée active ou inclusion dans les bundles manuels.
- Contrat offline et bornes conservés ; limites et raccord minimal 3B documentés
  dans le [guide de preuve](docs/ha-push-nominal-offline.md). Tests réels NOT RUN.

## En cours — #258, scénario HA push hors ligne

- Preuve dédiée initiale V4 puis deux notifications DataUpdated reçues et
  appliquées sur une seule génération, avec client/coordinator et adaptateur
  TLS réels au-dessus de streams synthétiques. Une valeur identique reste
  admissible ; un témoin rejoué ou le cache n'ajoute aucune lecture/notification.
- Contrat fermé, verdicts et nettoyage attestés ; [bornes et limites hors ligne](docs/ha-push-nominal-offline.md).
  Aucun changement runtime, scénario historique, workflow ou gate. Tests réels NOT RUN.

## En cours — #258-A1, sélections all des campagnes manuelles

- `all` protocole exclut H1/H2, qui reste sélectionnable individuellement.
- `all` HA se limite à `open-errors` et `cleanup` ; les scénarios historiques
  à lectures répétées restent individuels. Ce contrôle initial ne valide pas
  encore le mode push, la reconnexion ou le bootstrap hors ligne.
- Plans, rapports Python/Node/refus YAML et plafonds parent 1200/420 s alignés ;
  critères individuels, arrêts sûrs et protections inchangés. Tests réels NOT RUN.

## En cours — #219-006, disponibilité liée à la connexion

- Retrait du timer d'âge DataUpdated du mode HA push : les dernières mesures
  validées restent disponibles sur une session active, même après une heure
  sans notification. Aucun timestamp/snapshot/faux refresh renouvelé.
- Grâce monotone unique démarrant à la perte effective de session : maintien
  jusqu'à 300 s inclus, puis unavailable si aucune reprise valide. Acquisition
  V4 requise sur la nouvelle génération ; ouverture seule et pertes rapprochées
  sans acquisition ne rechargent pas la fenêtre. Ancien timer révoqué à la reprise.
- Aucune disponibilité avant première acquisition ou après arrêt, refus
  terminal ou cleanup non attesté. Setup #220, retry #212, protocoles et polling
  inchangés. Tests HA RED→GREEN synthétiques, aucun test réel exécuté.
  Voir [le contrat actuel](docs/data-updated-recovery.md).

## En cours — #220, démarrage HA hors ligne borné

- Première acquisition limitée à 10 s pendant le setup, puis nettoyage du
  propriétaire avec le budget TLS existant de 5 s (cible totale 15 s).
  HA reprend ses retries natifs après arrêt/nettoyage attestés, sans entité
  ni valeur avant une vraie première réponse V4 décodée.
- Poêle non connecté au serveur pendant l'ouverture : erreur récupérable ;
  refus d'identité/autorisation et de certificat toujours terminaux. Identité
  déjà acceptée persistée même si le setup expire.
- Un cleanup non attesté interdit le retry et le reload de cette entrée :
  propriétaires arrêtés conservés avec un verrou d'échec, aucun faux snapshot.
  Annulation, arrêt et reload après cleanup réussi ne laissent aucun second
  propriétaire. Diagnostics catégoriels uniquement.
- La borne de bootstrap peut annuler la lecture initiale avant le timeout
  protocolaire de 30 s ; elle ne modifie pas les trois demandes #212 du client
  actif après chargement, ni #160/#192/#219, DataUpdated ou le polling.
  Tests RED→GREEN HA synthétiques, aucune validation réelle exécutée.

## En cours — #219-005, DataUpdated vers les entités HA

- Mapping 0..19 → V4 1024..1043 admis par décision empirique propriétaire du
  19/11 pour cet équipement, sans prétendre à des adresses transmises dans le
  PDU. RawStoveSnapshot et décodeur V4 existant réutilisés, publication atomique.
- Une lecture initiale par génération TLS, puis notifications sans polling ;
  retries #212/cleanup #192 conservés, aucune notification créditée comme réponse
  0x0E. Notification retenue pendant l'initiale prioritaire, ancien owner révoqué.
- Fraîcheur depuis réception, indisponibilité après 300 s de silence sans TX ni
  reconnexion ; DEBUG dédié local explicite avec vingt mots et modèle décodé,
  aucune valeur dans les diagnostics exportables. FIFO historique indépendant.
- Invalides admis abandonnés entiers sans garde #160 ; frontières non admissibles
  et 0x0E partiels préservés. Tests RED→GREEN unitaires/HA et non-régressions ;
  empreintes runtime nécessaires actualisées sans changer les gates #186.
  Aucun test réel. [Contrat et limites](docs/data-updated-recovery.md).
- Correction de revue : exceptions locales de décodage et de callback isolées
  sans interrompre RX/Pong ni reconnecter ; notification échouée non retenue,
  état/fraîcheur conservés et reprise sur la notification valide suivante.
  Diagnostics catégoriels sans exception privée, tests RED→GREEN Python/HA.

## En cours — #192, fermeture TLS avec preuve indépendante de libération

- Après une erreur TLS de `wait_closed`, accepter uniquement une libération
  entièrement vérifiée : descripteur capturé fermé, propriétaires TLS/stream
  détachés, timers/buffers libérés et tâche de fermeture réellement réapée.
  Callback ou abort/reap retournés seuls restent insuffisants.
- Adaptateur strict CPython selector 3.12/3.14 ; SDK inconnu, preuve partielle,
  timeout, annulation et erreur non-TLS conservent le refus. Budgets, politique
  de reconnexion, trois demandes #212 et DataUpdated inchangés.
- Diagnostic original `raised_tls` conservé et projection catégorielle séparée.
  RED→GREEN synthétique avec descripteurs locaux sans trafic ; deux empreintes
  runtime #186 réépinglées sans modifier les gates. Aucun test réel ; cause et
  résolution de l'incident résidentiel non attestées.
  Voir [les preuves et limites](docs/tls-close-recovery-192.md).

## En cours — #219-DU-HA-DEBUG-004, bloc DEBUG local DataUpdated

- Un seul bloc structuré borné par notification admissible dans le logger HA
  shadow explicitement DEBUG : vingt couples index/registre candidat/nom/UInt16,
  génération/index et marqueurs `source=DataUpdated mapping=unverified simulated=true`.
- Aucun env/FIFO requis pour cette sortie ; DEBUG parent seul insuffisant,
  désactivation via INFO. FIFO indépendant préservé, données de support expurgées.
- Tests synthétiques RED→GREEN, logger.set_level et invariants HA ; seule
  empreinte shadow actualisée, aucune logique de gate changée. Aucun test réel.

## En cours — #219-DU-REGISTER-LOG-003, journal numérique privé candidat

- Exception propriétaire du 17/11 : vingt couples registre V4 candidat/UInt16
  pour DataUpdated FFFF/04, unité 1, vingt mots ; `mapping=unverified`,
  `simulated=true`. Aucun état d'entité ni snapshot HA fabriqué.
- Flux FIFO privé 0600 en mémoire, opt-in dédié indépendant du DEBUG général ;
  aucune valeur dans les LogRecords, fichiers persistants, diagnostics ou CI.
  Absence de lecteur, saturation, chemin non sûr ou CI : aucune écriture/repli.
- Tests synthétiques, confidentialité, générations, arrêt et non-mutation HA.
  Empreinte du seul module shadow réépinglée, gate #186 inchangé.
  Live / HA installé : NOT RUN. [Contrat et activation](docs/data-updated-recovery.md).

## En cours — #219-S, garde shadow sans mapping inventé

- Observation synchrone des seuls DataUpdated structurellement valides ;
  diagnostic dédié opt-in `shadow_mapping_unproven`, zéro proposition.
  Le DEBUG général ne l'active pas ; aucune valeur ou donnée reçue n'est loggée.
- La correspondance avec les registres V4 reste non prouvée : simulation
  numérique bloquée, aucune entité ni fraîcheur HA mise à jour, polling conservé.
- Tests synthétiques de confidentialité, générations, cleanup et absence
  d'effets HA ; aucun test réel. Voir [les limites](docs/data-updated-recovery.md).
- Arbitrage MANAGER du 17/11 appliqué : dépendance shadow ajoutée à la liste
  fermée d'intégrité #186, empreintes session/module/routeur actualisées ;
  falsification ou omission du module refusée, logique des gates inchangée.

## En cours — #219-A, réception et diagnostic DataUpdated par livraison

- Le RX HA traite une livraison `0x1B` admissible entière comme candidat,
  sans délimitation MBAP ni assemblage entre reads. Cette hypothèse ne prouve
  aucune frontière TLS/message. Les ambiguïtés rejoignent la garde #160.
- Parseur pur enveloppe/MBAP/PDU avec cinq statuts et diagnostics DEBUG
  structurels expurgés ; aucun contenu opaque, identifiant, registre ou valeur
  publié. Entités, snapshots et polling HA restent indépendants des notifications.
- Après arbitrage MANAGER, le parseur rejoint la liste fermée d’intégrité #186 ;
  seules ses empreintes et celles des sources concernées sont actualisées,
  sans changement de logique d’admission ni de workflow.
- Tests synthétiques et non-régressions #160/#212 ; aucune observation réelle
  revendiquée. L'étape 2 attend une validation HA puis une autorisation distincte.
  Voir [le contrat et ses limites](docs/data-updated-recovery.md).

## En cours — #212, récupération V4 après trois demandes sans réponse exploitable

- Le superviseur HA conserve TLS/RX/Ping-Pong après les deux premiers timeouts
  et émet deux relances au maximum, chacune 60 s après le timeout précédent.
  Le troisième échec passe par le cleanup existant avant toute reconnexion.
- Les réponses tardives au TID fixe `0xFFFF` restent non créditées : les
  relances ne publient pas de mesures ambiguës et n'allongent pas la rétention
  HA. Une nouvelle génération exige une vraie acquisition corrélée.
- Tests déterministes avec les vrais propriétaires et le runtime HA simulé.
  Empreintes #186 actualisées dans le périmètre autorisé par MANAGER ;
  rapports `stale` réduits sous 8 192 octets en conservant leurs preuves et
  leur verdict d'échec. Aucun test Live exécuté. Voir
  [la politique et ses limites](docs/v4-three-request-recovery-212.md).

## En cours — #207-D4-C2, port anti-rejeu atomique simulé et hors ligne

- Ajout d'un port de création conditionnelle atomique injecté et d'un stockage
  partagé **simulé** entre instances indépendantes. Une seule réservation par
  SHA et version de contrat gagne ; collision, replay inter-runs, timeout,
  annulation, crash ou réponse ambiguë entraînent un refus expurgé, sans retry,
  suppression, release ou TTL.
- Tests adversariaux Node/Python et documentation des limites : un ACK/readback
  de mock ne vaut aucune preuve GitHub durable ni permission Live. Aucun workflow,
  gate, client HA ou source de secret changé ; `admission:NOT RUN`,
  `complete:false`, `secrets_allowed:false`, `live_ready:false` conservés.
  Live HA et HA installé non exécutés, #192 cleanup en attente.
  [Contrat et limites](docs/ha-live-claim-port-offline-207.md).

## En cours — #207-D4-C1, audit statique HA Live hors ligne

- Ajout d'un vérificateur pur et fail-closed de structure YAML/AST et de la
  source Contents REST simulée D4-B1/B2, avec pin du commit, intégrité blob,
  parser sûr et dépendances explicites preflight → claim → environnement
  hoben-live → recheck → worker/secret → cleanup.
- Le workflow HA actuel est **REFUSED** pour D4. Les mocks conformes ne sont
  que des candidats structurels : `execution:offline`, `admission:NOT RUN`,
  `complete:false`, `secrets_allowed:false`, `live_ready:false`. Aucun
  workflow/gate existant modifié, aucun déclenchement, claim réel ni approbation.
  Tests adversariaux Node/Python ; #192 et validations réelles non résolus.
  [Contrat et limites](docs/ha-live-workflow-static-gate-offline-207.md).

## En cours — #207-D4-B2, transport de preuves simulé et borné

- Ajout d'un collecteur **GET uniquement et hors ligne**, avec transport de test
  explicitement injecté, 13 routes fixes D4-B1, contrôle des headers/date/Link,
  pagination bornée sans saut ni doublon, et refus expurgés des erreurs HTTP,
  redirections, ambiguïtés, données volumineuses, timeout et annulation.
- Les fixtures sont vérifiées par le normaliseur D4-B1 inchangé : les neuf
  enveloppes restent `complete:false`, `execution:offline`,
  `admission:NOT RUN`, `secrets_allowed:false` et `live_ready:false`.
  Aucun client API réel, secret, approval, claim, workflow ni permission Live.
  Tests Node/Python simulés ; #192 et validations réelles toujours non résolus.
  [Portée et limites](docs/ha-live-gate-evidence-transport-offline-207.md).

## En cours — #207-D4-B1, adaptation de preuves GitHub hors ligne

- Ajout d'un normaliseur pur de réponses REST GitHub **synthétiques** :
  identité dépôt/owner/acteurs, branche experimental, dispatch initial, PR
  fusionnée et arbres, revue, quatre jobs CI, politique d'environnement et
  approbations liées au déploiement. Pagination, erreurs API, incohérences et
  champs non attestables provoquent un refus sûr, sans donnée privée publiée.
- Les neuf preuves projetées restent toutes `complete: false` ; aucun parcours
  de fixture ne crée d'autorisation Live. Le contrat D4-A conserve
  `execution: offline`, `admission: NOT RUN`, `secrets_allowed: false`,
  `live_ready: false`. Aucun workflow, gate ou client HA modifié.
  [Contrat et limites](docs/ha-live-gate-evidence-offline-207.md).

## En cours — #207-D4-A, contrat d'admission HA hors ligne

- Correction de revue D4-A : reviewers indépendants obligatoires,
  `prevent_self_review=true`, approbation positive liée à la tentative et
  au deployment ; refus sans reviewer et de l'auto-approbation. Tests de dérive
  de politique préflight/recheck et consommation anti-rejeu du ticket.

- Contrat séparé et simulateur fail-closed pour les preuves GitHub, HEAD/PR/revue,
  quatre CI, politique hoben-live, approbation liée à la tentative, recheck frais,
  anti-rejeu en mémoire et mutex partagé synthétique. Tests adversariaux Node et
  Python ; refus fermés sans erreur API ou entrée privée publiée.
- Aucun raccordement aux workflows, gates actifs, secrets ou HA : même un cas
  accepté reste NOT RUN, sans permis live. Réservation durable et protections
  réelles à attester dans des tâches ultérieures ; #192 toujours non résolu.
  [Contrat et limites](docs/ha-live-gate-contract-207.md).

## En cours — #207-D3, diagnostics HA scalaires

- Projection fermée des compteurs de la tentative TLS HA courante/dernière :
  livraisons inconnues abandonnées et tailles TLS, candidat Info opaque, lectures
  émises/réponses corrélées ou non créditées, Ping/Pong traités, EOF et cleanup.
  Saturation explicite à 65535, DEBUG échantillonné, aucune valeur domestique,
  identité ou donnée RX exportée. Fermeture du transport distincte du réapage
  complet ; la projection ne donne aucun droit de reprise ou d'admission.
- Recette hors ligne de préparation du Live HA existant documentée, avec ses
  limites de raccordement et de protections. Liste fixe et empreintes des sources
  #186 complétées avec autorisation ; aucune règle de gate, workflow, collecteur
  ou politique D1/D2/B7/B8 changée. Aucun test réel exécuté, #192 non résolu.
  [Contrat et préparation manuelle](docs/ha-live-diagnostics-207.md).

## En cours — #207-D2, silence TLS et réponses V4 tardives

- Le seul propriétaire HA persistant conserve TLS et RX/Pong lors d'un silence
  de réponse. Après abandon d'une demande émise avec TID fixe FFFF, les
  acquisitions sont suspendues pour cette génération : réponse tardive, doublon
  et sonde DataUpdated ambiguë ne deviennent jamais une mesure fraîche.
- Après un timeout RX immédiat, attendre 1 s avant la prochaine lecture :
  fréquence bornée, annulation et cleanup effectifs, aucune fermeture pour silence.
- Le dernier snapshot garde son horodatage et au plus 300 s de disponibilité
  depuis la première incertitude, sans renouvellement par poll ou réponse tardive.
  Sans mesure préalable, setup attend le même propriétaire, annulable à l'arrêt.
- Une vraie perte conserve cleanup et politique de reconnexion existants ; seule
  une nouvelle génération nettoyée rétablit une acquisition corrélée. EOF, TLS,
  auth, erreur connue et échec cleanup ne sont pas masqués. Aucun nouveau sondage,
  délai, workflow ou test réel ; #192 demeure non résolu.
  [Contrat et limites](docs/ha-late-response-correlation-207.md).

## En cours — #207-D1, RX HA après livraison inconnue

- Le propriétaire HA persistant abandonne intégralement une nouvelle livraison
  TLS à tête non prise en charge, puis reprend le vrai framer sur le même RX/TLS.
  Perte des messages concaténés acceptée, aucune longueur Info supposée, aucune
  acquisition ou fraîcheur créditée par un drop. Gardes partiel/tail/ouverture,
  DataUpdated et authentification conservées ; prototype privé #186 séparé.
- Diagnostics DEBUG bornés et échantillonnés sans arrêt artificiel après 16
  drops ; tests synthétiques protocole/HA et régressions cleanup mises à jour.
  Timeouts/TID FFFF inchangés : D2 et cleanup réel #192 non résolus, aucun test réel.
  [Contrat et limites](docs/ha-unknown-delivery-rx-207.md).

## En cours — #186-D8, continuation TLS et demandes V4 diagnostiques

- Après un candidat 0x0C, poursuivre le comptage des livraisons plaintext TLS
  (nombre, tailles, offsets temporels et intervalles de candidats), sans
  injecter de flux opaque dans le framer ni déduire une longueur Info.
- Émettre la seule lecture V4 autorisée toutes les 30 s pendant le silence,
  sérialisée, sans la politique de timeout/fermeture de `request_v4_data()`.
  Avec transaction fixe 0xFFFF et frontières inconnues, les réponses restent
  non corrélées : récupération 300 s et succès **non prouvables**, donc verdict
  INCONCLUSIVE sûr et délai observation 3540+cleanup 60 s inchangé.
- Rapport public fermé version 3, double validation Python/Node et listes
  bornées avec compteurs d'omission ; aucun secret ou RX. Guardian, gates,
  workflow HA distinct, plugin distribué et protections non modifiés.
  Développement/tests hors ligne exclusivement ; aucun dispatch D8.


## En cours — #186-011, Info avec un seul secret

- Correction ciblée : `collect-info` utilise uniquement `HOBEN_USER_GUID`,
  validé par `normalize_user_guid`. Le lanceur prend `INITIAL_DEVICE_GUID`
  du codec partagé, puis `V4Session` n'adopte que l'identité renvoyée par un
  `OpenedClient` V4 accepté. UserGuid absent/invalide : NOT RUN avant TLS.
- Aucune association automatique, commande, écriture Modbus, exposition
  d'identité ou RX, modification des scénarios historiques/HA, des gates
  GitHub, de l'anti-rejeu, de la supervision ou du budget global 3600 s.
  Tests hors ligne RED/GREEN et manifeste SHA256 recalculé.

## En cours — #186, diagnostic du lancement manuel Info 0x0C

- Le préflight affiche une catégorie publique fixe et non sensible pour chaque
  refus (provenance, PR, CI, revue, environnement, approbation, concurrence,
  réservation ou contrat de route), sans divulguer l'exception ni la réponse API.
  Aucun verdict historique n'est reconstruit depuis un ancien refus générique.
- Suite à la nouvelle demande du propriétaire, `hoben-live` Info ne
  requiert plus un reviewer **ajouté par le code** lorsque GitHub n'en configure
  aucun. Toute approbation réellement imposée par GitHub reste obligatoire,
  avec recheck. Permissions GitHub insuffisantes : NOT RUN. Aucun dispatch,
  secret, test réel, changement protocolaire, plugin HA, ni assouplissement de
  l'anti-rejeu.


## En cours — #186-D7, observation passive Info manuelle

- Réaffecter le choix existant hoben-live de Tests Hoben manuels à une session
  TLS/V4 dédiée en lecture seule sous hoben-experimental. Aucun ajout à all,
  aucun changement du workflow HA dédié ou de l'intégration distribuée.
- Observer un candidat opaque 0x0C sans longueur supposée, arrêter les lectures
  sans forcer de continuation et rendre INCONCLUSIVE après cleanup attesté.
  Sans candidat : fenêtre complète 3540 s ; cleanup réservé 60 s, total 3600 s.
- Ajouter supervision OS indépendante, réapage et contrat public fermé, permission
  de lancement à usage unique, recheck avant secrets et reçus authentifiés.
  Aucun SUCCESS offline converti en live, refus D1 préservé, tests adversariaux
  hors ligne. Publication bloquée séparément sur l'assertion historique refusée :
  aucun faux READY ni essai réel. Info framing INCONCLUSIVE ; #192 non résolu.
  [Architecture, limites et blocage](docs/info-manual-end-to-end-186.md).

## En cours — #186-D3, refus de l'ancienne admission HA manuelle

- Réserver la sélection existante `hoben-live` à la future observation Info
  sous la politique technique `hoben-experimental`. Rejeter l'ancien
  environnement HA et refuser cette sélection avant tout claim/READY, au
  préflight comme au recheck, tant que le workflow route encore vers collect-ha.
- Préserver les autres choix, `all`, leurs approbations/rechecks et anti-rejeu.
  Tests adversariaux hors ligne, y compris le vrai script de préflight ;
  aucun workflow, launcher, runtime ou plugin modifié. Aucun test réel ni
  nouveau dispatch ; framing Info INCONCLUSIVE et cleanup #192 non résolu.

## En cours — #186-B, prototype privé d'abandon de livraison Info

- Ajouter un opt-in de test privé, désactivé par défaut, au vrai RX V4 :
  abandonner une livraison réelle commençant par Info seulement avec framer
  vide, propriétaire attesté et hors suffixe d'ouverture/récupération DataUpdated.
  Aucun sous-code ou suffixe analysé ; borne totale et logs scalaires limités,
  échéance/corrélation inchangées, cleanup existant au refus/timeout/arrêt.
- Aucun fournisseur HA/config/lifecycle/campagne/live. Info reste INCONCLUSIVE,
  frontière non prouvée ; perte de Ping/0E concaténé explicitement testée.
  [Contrat et limites](docs/info-delivery-drop-experiment-186.md), tests RED/GREEN
  synthétiques, aucune validation réelle ni modification des politiques B7/B8.

## En cours — #192, diagnostic borné de fermeture TLS uniquement

- Distinguer les opérations writer_close, wait_closed, abort et reap, les
  erreurs de connexion/TLS/autres, timeout et annulation, sans exception libre.
  Conserver le premier échec et un secondaire, l'ordre et les durées bornées,
  l'état du Future SDK et le callback effectivement observé, par génération B3.
- Un seul diagnostic expurgé par stream fermé, 12 événements maximum ; aucun
  nouveau champ de campagne ni changement des décisions de cleanup/retry,
  du plafond TLS 5 s, de B7/B8 ou de DataUpdated. Tests RED/GREEN de la lacune
  d'observabilité, avec vrais chemins HA et témoins asyncio synthétiques.
- **Diagnostic-only : S1/S2 non résolus.** Aucun correctif causal de l'incident
  réel ni résultat live revendiqué. [Limites et activation DEBUG sûre](docs/ha-cleanup-offline-192.md).

## En cours — #163 / B9, fermeture TLS et réapage attestés

- Garder intact le témoin `StreamWriter.wait_closed()` quand la fermeture
  gracieuse tarde ; dans le plafond total existant de 5 s, réserver 1 s pour
  demander un abort et attendre sa confirmation réelle. Un abort seul, une
  erreur, une annulation ou une confirmation absente restent des échecs fermés.
- Réaper l'unique tâche de fermeture avant de rendre la main. Reprise B8 après
  cleanup confirmé uniquement ; aucun changement des délais de reconnexion,
  du framer, de DataUpdated ou du snapshot B7. Trois cycles HA synthétiques,
  courses RX/TX/sonde et refus de faux succès vérifiés hors ligne.
- [Diagnostic B9](docs/ha-cleanup-reap-b9.md) : défaut local reproduit avec
  le vrai témoin asyncio, sans attribution de cause à l'incident résidentiel.
  Validation réelle NOT RUN ; campagnes et workflows inchangés.

## En cours — #126 / R5, reprises HA session-reconnect attestées

- Accepter jusqu'à deux reprises du scénario existant, chacune liée au cleanup
  complet précédent, à une nouvelle ouverture TLS/V4 et à une acquisition V4
  neuve corrélée. Une génération intermédiaire sans lecture ne suffit pas.
- Garder l'inhibition des seuls Pong sur la première génération après 120 s,
  la première reprise avant 240 s, puis exiger 120 s stables après la dernière
  ouverture, avec Pong restaurés. Preuve v2 bornée par génération, contrôlée
  indépendamment en Python/Node ; aucun EOF ni cause serveur inventés.
- Utiliser les trois ouvertures déjà arbitrées pour ce seul banc isolé,
  six refreshs et 600 s cleanup compris ; réserves de teardown et quotas all
  conservés. Une reprise observée ne masque jamais un cleanup final échoué.
  Tests RED/GREEN synthétiques ; plugin distribué, autres scénarios, workflows,
  gates, protocole et automations inchangés. Aucun test réel exécuté.

## En cours — #126 / R4, indépendance sûre des sept scénarios HA/all

- Conserver la poursuite après KO fonctionnel isolé et nettoyé, sans modifier
  les verdicts individuels ni masquer FAILURE/INCONCLUSIVE dans l'agrégat.
- Arrêter HA/all sur F1 contredisant le cleanup, propriétaire non réapé/pending,
  annulation, refus d'identité ou erreur interne ; rejeter une poursuite forgée
  et les NOT RUN sans cause après un préfixe sûr. Contrats Python/Node cohérents.
- Tests RED/GREEN hors ligne du vrai parent ; budgets, gates, scénarios
  individuels, protocole/all et plugin inchangés. R3 dual annulée, hors all ;
  R5 reste distincte. Aucun test réel ni workflow live modifié.

## En cours — #126 / R2-C, refus du nominal contradictoire F1

- Refuser SUCCESS pour hoben-live quand le premier incident F1 est permanent,
  même avec 6/6 lectures déclarées et terminal/cleanup nuls. Garder le premier
  incident et les compteurs ; aucune récupération ni nouvelle fraîcheur inventée.
- Garder le nominal sain, les tentatives d'ouverture transitoires admissibles
  et la récupération R2 prouvée ; correctif limité aux projecteurs Python/Node,
  régressions RED/GREEN et [contrat R2](docs/ha-live-recovery-r2.md).
  Aucun plugin, protocole, autre scénario, budget, workflow ou test réel modifié.

## En cours — #126 / R2, récupération prouvée de hoben-live 300 s

- Conserver le SUCCESS nominal et autoriser une récupération distincte seulement
  avec preuve F1 des deux propriétaires acceptés/nettoyés, nouvelle lecture V4
  corrélée/décodée et fin active/nettoyée ; jamais de continuité fictive.
- Maintenir six appels à 0/50/100/150/200/250 s et observation jusqu'à 300 s,
  sans replay, nouvelle lecture, extension de budget ou crédit du cache B7.
  Préserver le premier incident et les compteurs réels, refuser auth, framing
  non prouvé, erreurs terminales/cleanup, omissions et preuves falsifiées.
- Tests RED/GREEN Python/Node et vrai parcours HA en transport synthétique.
  Aucun changement de plugin, protocole/B8, autres scénarios, workflows ou gates.
  [Contrat et limites R2](docs/ha-live-recovery-r2.md) ; aucun test réel DEV.

## En cours — #126 / R1, récupération prouvée des scénarios HA existants

- Autoriser `session-reuse` et `availability` à réussir après un incident
  récupéré uniquement avec preuve F1 des deux générations, lecture V4 neuve
  corrélée/décodée et nettoyage intégral. Préserver les lectures tentées/réussies
  et le sens de `reused` ; publier séparément la récupération.
- Refuser une valeur B7 conservée, un simple drapeau de succès, une ouverture
  sans lecture, une erreur terminale ou un cleanup manquant/annulé/échoué.
  Contrats Python/Node indépendants et tests RED/GREEN synthétiques.
- Revue : conserver le prédicat nominal historique sans restriction nouvelle
  `opens==1` ; un succès nominal sans F1 ne prétend pas prouver une récupération.
  Une tentative d'ouverture transitoire échouée reste visible dans F1 sans
  invalider toutes les lectures ensuite réussies ; `recovered=false` et refus
  des erreurs terminales, de sécurité et de cleanup inchangés.
- Aucun nouveau scénario, appel supplémentaire, changement du plugin, des
  délais B8, budgets, gates, workflows, H1/H2, dual ou `session-reconnect`.
  Aucun test réel ni fusion DEV. [Contrat et analyse historique R1](docs/ha-existing-recovery-r1.md).

## En cours — #163 / B8, délais de reprise HA prouvés

- Après CloseClient complet reconnu non auth ou EOF prouvé : nettoyage attesté,
  10 s avant TLS neuve, puis 10 s après ouverture acceptée avant acquisition.
- Après timeout de lecture/acquisition prouvé : échéance monotone de 30 s depuis
  le timeout, nettoyage compris ; ambigu/générique conserve 60 s.
- Une acquisition événementielle via le coordinator existant, sans boucle de polling ajoutée,
  replay ni second superviseur ; conservation B7 limitée à la première perte.
- Revue MANAGER : rendre terminale la branche perte de la gate post-open,
  y compris si son observateur viole son contrat en retournant normalement ;
  annuler/réaper l'attente immédiatement, sans acquisition ni retry interne.
- Refus auth/cleanup/arrêt, annulations et pertes successives testés sur vrais
  propriétaires et adaptateur TLS avec flux/horloges synthétiques.
  [Contrat, preuves et limites B8](docs/ha-reconnect-timing-b8.md).
- Aucun changement de codec/framing, transport, campagne #126, workflow live
  ou automatisation ; aucun test réel, commande ni écriture poêle.

## En cours — #163 / B7, conservation des valeurs après perte de session

- Conserver les dernières valeurs HA décodées pendant moins de 300 secondes
  depuis la première perte effective, avec expiration locale sans poll.
- Préserver horodatage, âge, unknown/None et états de session ; aucune réussite
  ni fraîcheur fictive, aucun reset par ouverture ou tentative de reconnexion.
- Refuser la conservation sur arrêt, auth, erreur permanente ou nettoyage non
  attesté ; tests synthétiques des seuils, revalidation et régressions B6.
  [Contrat et limites B7](docs/ha-snapshot-hold-b7.md).
- Aucun changement de protocole, transport, retry, campagne ou workflow ;
  aucun test réel, automatisation, commande ou écriture poêle. B8 reste séparée.

## En cours — #126 / HA-F1, premier incident et preuve de cleanup

- Ajouter un diagnostic HA allowlisté et versionné aux observations solo et
  dual de la campagne existante : premier incident immuable, terminal et
  cleanup secondaire distincts, rôle/propriétaire local, phases et chronologie.
- Distinguer demande de fermeture, appel/retour du close transport et véritable
  attestation après libération RX/TX/waiters/opérations ; dernière lecture
  validée et âge sans faux rafraîchissement ni réécriture par un poll ultérieur.
- Validation indépendante Python/Node, refus des omissions/tampering, étapes
  incomplètes et preuves contradictoires ; résumé public catégoriel et borné.
  [Contrat et limites HA-F1](docs/ha-first-incident-cleanup.md).
- Aucun changement de plugin distribué, protocole, retry, scénario, all,
  workflow, gate, budget ou automatisation. Tests exclusivement hors ligne ;
  aucun test réel, dispatch/rerun, secret, commande ni écriture poêle.

## En cours — #163 / B6, nettoyage HA après timeout

- Reproduire hors ligne une course locale : une sonde en échec attend déjà le
  close RX, puis le lifecycle annule cette sonde et interrompt le shutdown TLS.
- Joindre cette fermeture déjà engagée lors du nettoyage ordinaire ; conserver
  l'échec des vrais close annulés, expirés ou refusés et la preuve complète avant
  réouverture. Aucun close de remplacement ni assouplissement de retry/délai.
- Tests rouges/verts du vrai client HA et AsyncTlsTransport sur streams simulés,
  trois pertes successives, concurrence RX/TX, doubles fermetures, refus et unload.
  [Cause locale et limites d'attribution](docs/ha-cleanup-recovery.md).
- Aucun test réel, changement de protocole/DataUpdated, campagne #126, commande
  poêle, main, dispatch/rerun ou automatisation.

## En cours — #163 / B5, discriminant V4 rejeté

- Ajouter au seul texte WARNING `message_type_byte=0xNN` lorsque le vrai framer
  rejette un discriminant inconnu/non pris en charge après un seul octet examiné.
- Valider le scalaire exact 0–255 ; aucun suffixe, corps, header ou deuxième
  octet publié, aucun ajout aux exceptions, safe_reports, métadonnées ou artefacts.
- Tests rouges/verts de fragmentation, concaténation, longueur 1, types, refus
  et confidentialité ; parsing, codec, B4/retry, DataUpdated et CloseClient inchangés.
  Aucun test réel, dispatch/rerun, commande poêle ou changement d'automatisation.

## En cours — #126 / 033, timeout et reprise du banc dual-session

- Distinguer le premier incident A (CloseClient complet, EOF ou véritable
  expiration de lecture), le refus terminal et le cleanup ; conserver les
  catégories HA structurées au lieu de classer leur wrapper comme unexpected.
- Activer dans ce seul banc la politique HA existante : ancienne génération
  entièrement réapée, backoff 60 s, nouvelle TLS/V4 et lecture corrélée, puis
  300 s stables. Aucun changement du client/coordinator distribué.
- Preuve dual schema 2 Python/Node : continuité ou récupération distinctes,
  demandes échouées/polls sans émission visibles, ressources par génération,
  cache/âge sans fausse fraîcheur, en-tête tardif non crédité comme acquisition.
- Tests synthétiques rouge/vert close B / refresh A, délais, fragmentation,
  refus auth/interne, annulation/nettoyage, confidentialité et faux succès.
  Budget 900 s/réserve 60 s, deux connexions simultanées, gates et all conservés.
  Aucun test réel, dispatch/rerun, commande poêle ou changement d'automatisation.

## En cours — #163 / B4, reprise des frontières V4 classifiées

- Classer les rejets structurels du framer HA avec une provenance fermée et
  vérifiée par identité du propriétaire ; une simple phase `frame_boundary`
  ou une exception Python générique ne permet pas de reconnexion.
- Réutiliser le superviseur HA unique : cleanup attesté, nouvelle TLS/V4,
  attente 60 s, répétition sans plafond artificiel ; auth, stop et cleanup
  non confirmé restent terminaux. Campagnes bornées inchangées.
- Préserver A1/A2/B1/B3, le silence glissant DataUpdated de 30 s et le close
  #171 ; un EOF partiel réellement observé met fin au maintien du cache A1.
- Tests rouges/verts, trois générations successives, refus sûrs et
  [contrat de classification](docs/frame-boundary-reconnect.md).
  Aucun test réel, commande poêle, dispatch/rerun ou changement d'automatisation.

## En cours — #126 / 032, observation optionnelle de deux sessions

- Ajouter `dual-session-observation` au seul workflow HA manuel, hors des sept
  scénarios historiques de `all` : A lit toutes les 60 s ; B ouvre à +180 s,
  lit une fois, reste idle avec Pong normaux puis ferme à +360 s.
- Observer A jusqu'à +660 s au moins et 300 s après la fermeture réellement
  terminée de B ; preuves séparées des deux ressources et refus des faux succès.
- Profil exclusif de 900 s globales, préparation et réapage inclus, réserve de
  teardown, limites 1 Gio / 128 PID et projection fermée Python/Node.
- Tests synthétiques des délais, pertes, framing, refus, annulations, cleanup,
  confinement et publication ; aucune connexion réelle ni modification du client
  distribué, de #163, des retries, des Pong de production ou des automations.
- [Contrat, limites et mode d'emploi manuel](docs/ha-dual-session-observation.md).
  Validation réelle : **PENDING REAL VALIDATION**, aucun dispatch/rerun par DEV.

## En cours — #126 / 031, fermeture après reconnexion HA

- Attendre le close déjà engagé par RX avant une reprise ordinaire ; une
  déconnexion signalée ne signifie pas que le transport a fini de fermer.
- Conserver l'échec si close est réellement annulé, et distinguer l'annulation
  du lecteur d'une nouvelle annulation de l'appelant pendant le nettoyage.
- Course reproduite rouge avec et sans adaptateur de banc ; tests HA offline
  des deux générations, cinq lectures, erreurs, délais et annulations concurrentes.
- Aucun diagnostic effacé, nouveau close, délai/retry augmenté, changement
  de codec, politique Pong ou gate ; aucune exécution réelle.

## En cours — #126 / 030, verdicts et continuation sûre des campagnes

- H1/H2 : SUCCESS opérationnel pour 6+6 sessions, 12/12 lectures, cleanup et
  budgets validés ; hypothèses de framing historiques inchangées.
- HA/all : sept scénarios séquentiels malgré un échec fonctionnel isolé, après
  fin du worker, réapage, isolation et cleanup prouvés ; arrêt sûr sinon.
- Verdict global FAILURE conservé dès un échec ou une absence de succès ;
  validateurs Python/Node alignés et fixtures rouges/vertes hors ligne.
- Client HA distribué, retries, Pong, admission et plafonds inchangés ; aucun
  test réel, dispatch/rerun ni modification d'automatisation.

## En cours — #163 B3, en-têtes et tailles des messages V4

- DEBUG par en-tête logique, attendu uniquement après contrat fixe/MBAP validé ;
  OpenedClient reste un préfixe de 48 octets avec total inconnu.
- WARNING expurgé par erreur avec compteur réellement attribuable à la trame,
  provenance, génération locale et catégorie ; aucun RX ni exception libre.
- Tests déterministes framing/HA, fragmentation, concaténation, EOF et erreurs
  internes ; [contrat et instruction DEBUG temporaire](docs/frame-header-diagnostic.md).
- Retry, codecs, A1/A2/B1, DataUpdated 30 s, H1/H2 et #126 préservés ; aucune
  correction fonctionnelle spéculative ni exécution réelle.

## En cours — #126 / 029, preuves du banc HA session-reconnect

- Arrêt typé d'une interruption avant inhibition, sans reprise silencieuse sur
  une autre génération ; refus d'ouverture si retry et refresh se concurrencent.
- Diagnostic expurgé du propriétaire/génération et des erreurs de cleanup ;
  preuve d'échec conservée après finalisation idempotente du worker.
- Parité PR #158 documentée, frontières non prouvées conservées false, budgets
  et critères stricts inchangés ; tests offline sur horloges, erreurs et concurrence.
- Aucun changement au client HA distribué, H1/H2, autres scénarios, workflows
  ou main ; aucun test réel ni dispatch/rerun exécuté.

## En cours — #163 B1, phases prouvées du diagnostic d'erreur V4

- Provenance fermée pour lecture TLS, message/framing/MBAP, décodage PDU/modèle,
  stockage et cleanup ; catégories et classes d'exception informatives préservées.
- Propagation aux wrappers/diagnostics HA, au capteur A2 et aux logs expurgés ;
  unknown sans preuve, aucun traceback ni chemin privé exporté par les logs.
- Tests déterministes sur les vrais composants, setup/refresh, sécurité et A1 ;
  [chemins, limites et prérequis B2](docs/error-phase-diagnostic.md) documentés.
- Aucun changement de retries/backoff, codec/framing, politique DataUpdated,
  workflow ou main ; aucune commande poêle ni test réel exécuté.

## En cours — #163 A2, capteur de diagnostic de session HA

- Un capteur Session enum traduit distingue connected, recovering, reconnecting
  et disconnected sur les événements réels, indépendamment des mesures A1.
- Sept attributs expurgés : erreur/phase/date, dernière acquisition validée et
  âge local, compteurs de reconnexions acceptées et d'épisodes de récupération.
- Aucun faux rafraîchissement des valeurs conservées ni poll réseau ajouté ;
  callbacks/horloge locale retirés à l'unload et compteurs inconnus sans preuve.
- Tests unitaires/HA déterministes, documentation des transitions et limites ;
  aucun test réel, changement de retry/codec/framing, commande poêle ou main.
  Voir [le contrat du capteur](docs/session-sensor.md).

## En cours — #163 A1, continuité des dernières valeurs HA validées

- Maintien des états/disponibilités pendant les erreurs d'acquisition
  récupérables, sans faux succès, listener de valeur ni rafraîchissement inventé.
- Dernière lecture validée horodatée dans les diagnostics, âge croissant pendant
  les échecs ; vraie perte transport, erreur permanente et arrêt restent distincts.
- Reprise sur nouvelle acquisition complète, même propriétaire et temporisation
  HA conservés ; contrat DataUpdated inchangé, aucun capteur A2 ajouté.
- Régressions unitaires/HA hors ligne et documentation de la sémantique ; aucun
  test réel, changement de codec/parseur, commande poêle, workflow ou main.

## En cours — #126, reconnexion HA avec inhibition Pong de banc

- Simulation isolée du seul scénario session-reconnect HA : Pong filtrés après
  120 s sur la première génération, sans fermeture locale ni changement au
  client HA installé ; vrai client, lifecycle et coordinator conservés.
- Preuves de perte, reprise avant 240 s, lecture corrélée, Pong rétablis et
  stabilité 120 s vérifiées indépendamment en Python/Node ; bornes et cleanup
  conservés, anciens témoins naturels insuffisants pour SUCCESS.
- Tests offline uniquement. La cause historique de session-reuse reste inconnue
  et sa correction est reportée ; aucun test réel ni changement H1/H2 ou main.

## En cours — #160, DataUpdated et récupération locale sur le même TLS

- Notifications valides ignorées sans décodage, snapshot ou résolution du waiter.
- Politique HA option B : WARNING expurgé, abandon RX borné et silence glissant
  de 30 s avant une seule lecture V4 strictement validée ; aucune reconnexion
  pour cette seule anomalie, ni resynchronisation par recherche de signature.
- Dernières valeurs HA conservées pendant le différé sans faux rafraîchissement ;
  vraies pertes transport/TLS, annulation et nettoyage préservés.
- Tests offline à horloge simulée et documentation des limites de l'hypothèse ;
  codecs, campagnes et budgets inchangés. Tests réels NOT RUN.

## En cours — #152, champs PDU absents dans le diagnostic MBAP

- Une réponse MBAP complète de Length=2 signale le champ `byte_count` ou
  `exception_code` absent uniquement pour une fonction de lecture reconnue.
- Régressions hors ligne, confidentialité et propagation HA ; aucun changement
  de codec, framing, reconnexion ou campagne et aucun test réel.

## En cours — #126, parité des collecteurs expérimentaux

- Réutilisation du collecteur historique session-reconnect avec inhibition des
  seuls Pong après 120 s, reprise avant 240 s, lecture corrélée et stabilité
  de 120 s ; session-300 et H1/H2 conservent leurs moteurs et limites.
- Plafonds décidés par le propriétaire : reconnexion 600 s et all 3000 s,
  orchestration et cleanup inclus ; contrats Python/Node alignés.
- Preuve structurée de l’inhibition/récupération, sans RX brut ni donnée privée ;
  une fin de job ou une ouverture seule ne vaut pas SUCCESS.
- Tests déterministes et documentation de correspondance ; aucun test réel,
  changement du client HA, de ses campagnes ou de main.

## En cours — #152, diagnostic structuré et reconnexion périodique Home Assistant

- Diagnostic malformed_response allowlisté : phase, type prouvé, tailles et
  éléments structurels manquants ; aucune trame ou donnée privée exportée.
- Politique propre à l'entrée HA : reconnexion après cleanup confirmé et au
  moins 60 s, sans plafond cumulatif, logs par tentative et aucune lecture rejouée.
- Setup sur un propriétaire unique, retour des entités après lecture corrélée ;
  erreurs permanentes, cleanup échoué, annulation, unload et arrêt sans retry.
- Campagnes et leurs budgets inchangés ; tests déterministes uniquement.
  Cause réelle des incidents toujours inconnue ; aucun test réel exécuté.

## En cours — #152, reprise bornée après erreur de communication HA

- Le vrai client HA peut récupérer après un refus de réponse/framing ou un
  timeout d'acquisition : fermeture complète, délai, puis nouvelle session et
  prochaine lecture corrélée, sans rejouer le refresh échoué.
- Même plafond de deux ouvertures ; aucun réarmement après succès. Authentification,
  vérification TLS, défaut interne et nettoyage non confirmé ne sont pas réessayés.
- Les validations locales d'entrée et de destination restent des erreurs permanentes,
  sans tentative TLS vers un endpoint refusé ni relance native du setup HA.
- Régressions offline setup/refresh, budget, annulation, nettoyage et confidentialité ;
  aucun parseur, codec, workflow live ou budget de campagne modifié.
- Causes des incidents réels toujours inconnues ; aucun test réel exécuté.

## En cours — #152, maintenance temporaire au setup Home Assistant

- Classement du seul refus server_maintenance en indisponibilité temporaire :
  Home Assistant peut relancer le setup avec sa temporisation habituelle.
- Authentification, autres raisons de fermeture et framing ambigu inchangés ;
  aucune réinitialisation du budget de reconnexion, aucun parseur modifié.
- Régressions offline de setup/refresh, reprise, annulation, coexistence simulée
  et malformed_response ; diagnostic séparant faits, simulations et limites.
- Aucun test réel ; causalité des incidents réels non démontrée.

## En cours — #126, identité utilisateur seule pour les campagnes 025

- Suppression du secret DeviceGuid obsolète des deux nouveaux workflows et de
  leur précontrôle ; seul HOBEN_USER_GUID est demandé et validé.
- Valeur initiale du client déjà documentée, puis adoption de l’identité
  OpenedClient par les chemins existants ; aucun GUID attribué fabriqué,
  aucune association. Ancienne entrée #112 inchangée.
- Régressions hors réseau des refus, du chemin protocole/HA et de la
  confidentialité ; aucun test réel ni modification des budgets ou de main.

## En cours — #126, diagnostic fermé avant collecte 022

- Catégories fixes de refus avant worker, sans exception ni caractéristique
  d’identité ; rapport minimal NOT RUN / FAILURE après contexte validé,
  uniquement dans un dossier nouvellement créé et privé.
- Conservation du refus en publication indépendante ; aucune preuve de début
  ou de cleanup inventée, aucun rapport de repli après entrée en collecte.
- Fermeture des pipes déjà alloués si une allocation suivante échoue ; tests
  synthétiques hors ligne. Cause des quatre échecs réels encore indéterminée.

## En cours — #126, consolidation des rapports et validation offline 018+019

- Résumé propriétaire commun : statuts, diagnostics catégoriels, durées,
  plafonds, provenance informative et verdict global lié au job collect.
- Compléments HA : toutes les lectures planifiées doivent réussir et la
  session rester active à la borne observée ; une erreur antérieure ne peut
  être masquée par le dernier refresh. Reconnexion naturelle distincte.
- Conservation des diagnostics de timeout attestés par le worker ; correction
  du libellé d’admission refusée, sans modification des contrôles d’admission.
- Régressions offline de la chaîne YAML/parent/publication, validation croisée
  Python/Node et vrai chemin HA simulé ; guide utilisateur des campagnes.
- Aucun test réel, changement des plafonds, promotion main ou fusion DEV.

## En cours — #126, raccordement des campagnes manuelles 016+017

- Six scénarios protocolaires et sept scénarios HA, individuels ou all
  séquentiel, avec admission minimale, environnements et mutex conservés.
- Collecteurs historiques et vrai worker/client/coordinator HA réutilisés ;
  reconnexion naturelle sans inhibition Pong ni perte artificielle.
- Plafonds de conception arbitrés le 27/10, supervision C2a mémoire/PID,
  délais absolus, cleanup et suppression privée même après arrêt forcé.
- Rapports fermés validés indépendamment Python/Node, résultat par scénario
  et verdict Actions lié au job collect ; tests exclusivement offline.
- Aucun test réel ni promotion main ; les anciennes voies restent inchangées.

## En cours — #126, préparation des workflows et admission minimale 014+015

- Contrôles fonctionnels du contexte manuel pour experimental/main, acteur et
  scénario ; reruns admis sans prérequis PR/revue/CI/comparaison SHA ou claim.
- Trois jobs par campagne, mutex partagé sans annulation et environnement
  futur protégé. Aucun collecteur raccordé : NOT RUN / FAILURE pour tous les
  choix, sans approbation sollicitée pour le refus inerte. Tests offline ;
  contrats antérieurs conservés comme historiques non raccordés.

## En cours — #126, contrat statique des shells inertes

- Validateur pur des octets YAML bornés : structure fermée, choix des plans,
  permissions nulles et séquence de refus entièrement fixée, sans exécution.
- SafeLoader restreint, refus des doublons/tags/ancres/alias et ambiguïtés,
  tests offline. Aucun shell, transport, gate, client ou budget modifié ;
  chargement GitHub, enregistrement et admission restent inconnus.

## En cours — #126, contrat de métadonnées du registre Actions

- Lecteur indépendant pour les deux seuls noms de workflows de campagne,
  validation pure, métadonnées bornées et double GET/recheck injectés.
- Enregistrement réel non attesté : routes refusées par le connecteur, sans
  contournement. État active sans pouvoir d'exécution ; shells, admission,
  sécurité et budgets inchangés, tests exclusivement offline.

## En cours — #126, identité du blob de campagne épinglé

- Lecteur séparé lié à la preuve d'arbre typée : base64 et taille vérifiés,
  identifiant Git recalculé sur 16 Kio maximum, double GET/recheck injectés.
- Seule extension HTTP : Git blobs par SHA complet. Aucune conservation de
  contenu, interprétation YAML, admission ou activation ; tests offline,
  workflows/gates, sécurité et budgets Hoben conservés.

## En cours — #126, présence du workflow dans l'arbre Git

- Validation séparée du commit épinglé et des trois arbres Git, jusqu'au blob
  régulier du chemin de campagne fermé ; double parcours/recheck injectés.
- Une seule famille GET ajoutée : Git trees par SHA complet, sans contenu blob,
  YAML, enregistrement Actions ni admission. Refus expurgés et tests offline ;
  workflows, contrats, protections, budgets et protocole inchangés.

## En cours — #126, HEAD experimental observé

- Lecteur séparé du HEAD de branche : identité dépôt et commit.sha épinglé,
  deux lectures/recheck injectés, observations figées et refus expurgés.
- Une seule route GET ajoutée : branches/experimental. Protection effective,
  fraîcheur atomique et admission restent inconnues ; six routes historiques,
  workflows, budgets et protocole conservés, aucun raccordement live.

## En cours — #126, faits partiels de dispatch

- Validation pure des métadonnées REST d'un run workflow_dispatch épinglé,
  deux lectures GET/recheck injectés, enums figées et refus expurgés.
- Workflow ref/SHA YAML, inputs, protections, approbations, revue, anti-rejeu
  et admission restent inconnus. Tests offline ; aucun backend, raccordement,
  workflow ou budget modifié, aucun pouvoir d'exécution.

## En cours — #126, transport GET GitHub isolé

- Transport REST à jeton injecté, origine et six routes fermées, TLS vérifié,
  redirections refusées, bornes de réponse et validation stricte JSON/Link.
- Tests HTTP entièrement simulés et compatibilité avec le lecteur de preuves ;
  aucun raccordement, workflow, admission ou collecte activé. Revue formelle,
  protections, approbations et autres preuves manquantes restent refusées.

## En cours — #126, lecteur partiel de preuves GitHub

- Adaptateur GET injecté et validation pure de provenance dépôt/commit/PR,
  revue formelle MANAGER et quatre jobs CI au candidat exact, double lecture
  et recheck ; refus catégoriels expurgés et tests entièrement offline.
- Protections, approbations, claims, mutex et anti-rejeu restent inconnus.
  Aucun pouvoir d'admission ou raccordement ; shells, gates et budgets inchangés.

## En cours — #126, plan Home Assistant offline

- Huit choix HA figés, ordre de all, références du vrai client/coordinator et
  plafonds connus du scénario historique #112, sans le dupliquer ni le raccorder.
- Six compléments non implémentés, budgets inconnus, préconditions et résultats
  insuffisants refusés. Tout reste NOT RUN/FAILURE sans capacité de collecte ;
  workflows, gates, plan protocolaire et runtime inchangés.

## En cours — #126, plan protocolaire offline

- Plans figés des sept choix protocole, plafonds et références historiques,
  ordre de all et refus des préconditions/ACK/résultats non attestés.
- Reconnexion naturelle non implémentée et toujours NOT RUN ; inhibition Pong
  historique exclue, anciens CLIs à revoir. Aucun plan ne permet de démarrer
  une collecte ; workflows, sessions, gates et budgets inchangés.

## En cours — #126, contrat offline d'admission

- Modèle pur non branché des preuves campagne/workflow/ref/SHA/environnement,
  PR/CI/revue, approbation, claim et mutex ; recheck des faits figés et refus
  main. Tout résultat reste NOT RUN/FAILURE, même avec une fixture cohérente.
- Tests de refus et documentation des attestations externes encore nécessaires.
  Shells inertes, voie live et gates inchangés ; aucun test réel ou claim créé.

## En cours — #126, formulaires manuels non activés

- Deux définitions workflow_dispatch séparées pour protocole et HA, choix fermés
  et all, sans collecteur, environnement ou secret. Chaque choix reste NOT RUN
  avec échec Actions explicite ; la voie live actuelle reste inchangée.
- Tests offline du contrat YAML et des refus Bash, documentation des limites
  UI/main. Aucun test réel ou nouvelle admission activé.

## En cours — #112, étape 8 tranche C2c

- Refus explicite des identifiants obligatoires absents, sans valeur par défaut
  ni association : diagnostic catégoriel fermé, code 1 et rapport de session
  NOT RUN avant superviseur. Export possible malgré l'échec de capture, avec
  validation indépendante inchangée et échec global conservé.
- Résultat distinguant job de collecte échoué et preuve de session ; tests
  offline de l'entrée vide, provenance réelle locale, sorties et arrêts précoces.
  Aucun test réel, changement de gate, budget ou secret.

## En cours — #112, étape 8 tranche C2b

- Choix manuel hoben-live séparé des scénarios historiques, admission et recheck
  de propriétaire/ref/SHA/PR/CI/environnement/claim, sans test automatique.
- Vrai client/coordinator HA dans le superviseur C2a, identifiants par canal
  mémoire privé, rapport live fermé doublement validé, publication sans secret.
- 300/360 s, mémoire/processus et budgets historiques conservés ; aucun quota
  RX hoben-live. Tests offline et plan de promotion minimale du formulaire main
  seulement ; aucun run réel ni PR main par DEV.

## En cours — #112, étape 8 tranche C2a

- Fondation HA inactive : superviseur externe cgroup/PID namespace, gardien
  indépendant, délais absolus et cleanup des descendants ; tests sans réseau.
- Observer du vrai client/coordinator, schéma distinct et validation Python/Node.
  Aucun quota RX hoben-live, suivant la décision propriétaire du 25/10 ; budgets
  H1/H2 et session-300 conservés. Aucun workflow, admission ou test réel activé.
- Correction de revue : achèvement seulement après 300 s monotones et témoin
  final de session, perte tardive séparée de la continuité, horloges synthétiques
  identifiées ; marge de cleanup/reaping conservée sous l'échéance de 360 s.

## En cours — #112, étape 8 tranche C1

- Observation publique typée et sans I/O du vrai client/lifecycle, témoins de
  lecture corrélée, perte et cleanup ; aucun changement de handshake ou retry.
- Collecteur HA de fixtures, rapport fermé offline et validation indépendante
  Python/Node, budgets et tests déterministes. Reconnexion INCONCLUSIVE sans
  perte. Aucun workflow, gate C2, contrôle système actif ni test réel ajouté.

## En cours — #112, étape 8 tranche B

- Véritable HobenClient raccordé au V4Lifecycle persistant partagé : TLS saine
  réutilisée, lecture sans replay et reconnexion de durée de vie finie, sans
  reset après refresh. API/snapshots et association initiale conservés.
- Persistance HA de l'identité acceptée même après erreur de lecture, états
  unavailable/recovered après réponse corrélée, sous-code CloseClient UInt8
  expurgé, arrêt et cleanup testés avec le vrai client sous HA hors ligne.
  Aucun changement de workflow ni test réel hoben-live (tranche C séparée).

## En cours — #112, étape 8 tranche A

- Contrat explicite de session V4 persistante réutilisant le framer/RX partagé,
  séparé des budgets expérimentaux inchangés ; API d'ouverture, métadonnées et
  identité privée acceptée, reconnexion finie et arrêt après cleanup en échec.
- Tests déterministes de réutilisation au-delà de dix lectures, fragmentation,
  CloseClient, corrélation, EOF/TLS, annulation et limites ; aucun raccordement
  Home Assistant ou workflow live dans cette tranche, aucune validation HA réelle.

## Unreleased — recherche experimental

- Issue #112, CLOSECLIENT-SESSION-CLOSE-006 : hypothèse expérimentale propriétaire
  CloseClient de deux octets ; sous-code numérique, réception fragmentée et
  octets coalescés conservés. Fermeture typée, waiters/nettoyage et reconnexion
  bornée sans confusion avec EOF. Métadonnée de rapport optionnelle validée
  Python/Node, anciens rapports préservés. Tests hors ligne uniquement.

- Issue #119, correction de revue #121 : résultat global explicite et états
  par scénario issus uniquement du rapport validé. Les étapes non démarrées ou
  non attestées restent NOT RUN après échec/annulation de capture. Régressions
  hors ligne aux trois points d'interruption de all, sans changement de collecte.

- Issue #119 phase 2 : workflow manuel unique, scénarios H1/H2, session-300,
  reconnexion et all séquentiel. Retrait des voies automatiques, contrôle manuel
  propriétaire sans commentaire d'admission, provenance/revue/CI, environnement,
  approbations fraîches et claim par dispatch. Collecteurs/budgets réutilisés,
  supervision de groupe, publication anonymisée isolée et résultats distincts.
  Main inactive ; aucun lancement réel par DEV. Régressions historiques conservées.


- Issue #112, UNKNOWN-RX-CONTINUE-005 : consommation exacte de 07/1B après
  validation MBAP, sans décoder le corps ni interrompre la session expérimentale.
  Histogrammes anonymisés bornés des types/longueurs dans les diagnostics, avec
  validation indépendante Python/Node et lecture des anciens rapports conservée.
  Erreur typée pour les autres types connus sans supposer leur longueur ; types
  inconnus, CloseClient, EOF, corrélation et budgets restent protégés. Tests
  synthétiques uniquement, aucune validation réelle ni modification HA.

- Issue #112, SESSION-NATIVE-RERUN-004 : réutilisation du mécanisme natif H1/H2
  pour les tentatives 2–50 de la suite, avec décision MANAGER v2, preuves de
  relance complète, claim distinct et approbation fraîche avant secrets.
  Tentative 1 et contrat de suite conservés ; seul le champ de tentative existant
  est propagé aux rapports et artefacts. Aucun test réel ou rerun lancé par DEV ;
  un ancien run conserve le code de son commit d'origine.

- Issue #112, ADMISSION-MINIMAL-003 : retrait du seul arrêt inconditionnel
  `quarantine-installation` et de sa dépendance de préflight. Admission normale
  conservée : décision MANAGER, provenance/CI exactes, claim anti-rejeu,
  environnement et recheck avant secrets. Tests hors ligne ; aucun lancement
  réel par DEV, aucun changement du scénario, des gates ou des budgets.

- Issue #112, NOPONG-MINIMAL-002 : le collecteur de reconnexion existant exige
  EOF et nouvelle ouverture avant T+240, puis 120 s sur la même génération,
  avec fin fonctionnelle au plus T+360 depuis l'acceptation initiale. Tests
  hors ligne du vrai gestionnaire, frontières, Pong, lectures et refus sûrs.
  Rapport v2, budgets externes et verrou d'admission conservés ; aucun test réel.

- Issue #81, tranche 7/8-L6ter : correction contractuelle candidate séparant les
  temps de livraison RX et de décision de parsing/validation, sans nouvelle
  clé/version. Rejet possible après la dernière livraison ou sur des octets
  d'avant150, avec offsets globaux bornés et sans double comptage ; refus ancien
  distinct d'un nouveau rejet. Cadence des requêtes conservée sans inventer une
  cadence des validations. Fixtures Python/Node communes et reproductions des
  vrais propriétaires sous TLS/horloge simulés ; les rapports d'échec restent
  non réussis dans completed et le script result inchangé. Aucun runtime,
  producteur, hook, workflow, gate ou budget modifié. L6bis fusionnée par #105 ;
  L7 locale préservée, suspendue jusqu'à fusion L6ter et réautorisation distincte.
  Aucun test réel, donnée privée, commande, claim, décision live ou fusion DEV.

- Issue #81, tranche 7/8-L6bis : correction contractuelle livrée par #105 du rapport
  v3 pour un reçu propriétaire historique suivi d'un arrêt public dans la même
  milliseconde, avant ou après acceptation attestée. Histoire interrupted
  uniquement, jamais reprise/succès ; ordre entrée/EOF et consommation/acceptation
  stricts conservés. Fixtures Python/Node communes et reproduction sur les vrais
  propriétaires avec TLS/horloge simulés, sans hook runtime. L6 fusionnée par
  #104 ; L7 reste soumise à une réautorisation distincte. Versions
  historiques, producteurs v2, capacités défaut-off, gates/verrou/budgets intacts.
  Aucun test réel, donnée privée, commande, claim, décision live ou fusion DEV.

- Issue #81, tranche 7/8-L6 : contrat suite/second v3 candidat, projection et
  validation Python/Node sur table et fixtures synthétiques communes. Preuve EOF
  consommée, historique d'arrêt, nouvelle génération et stabilité 120 s séparés
  du diagnostic causal ; agrégat RX borné après 150 s, sans brut ni contenu libre.
  Compatibilité stricte v1/v2 et producteurs v2 conservés ; aucun runtime,
  workflow, gate, budget ou raccordement consommateur changé. L5 fusionnée par
  #103 au SHA `49d20ed62d2d1f15c09c4b8a873bf2b390fcebac`, défaut-off ; verrou
  L2 maintenu. Aucun live ni résultat acquis, suite 7 non validée, étape 8 suspendue.
  Correction de revue : EOF consommable strictement après l'entrée en quarantaine,
  ordre quantifié égal refusé comme par la politique réelle ; fixtures communes
  entrée−1/entrée/entrée+1 et vérification du statut final inchangé.

- Issue #81, tranche 7/8-L5 (fusionnée par #103) : lifecycle privé livré, défaut-off, réservé aux
  tests du second scénario avec capacité à usage unique et deadlines L3.
  Suspension immédiate/wait_connected, waiter sans cleanup précoce, consommation
  unique d'EOF encore admissible avant nettoyage et recontrôle de son origine.
  Cleanup possédé distinct des stops/annulations concurrents ; session fraîche,
  backoff/tentatives bornés avant 240 avec 120 s encore possibles, maximum 360 et
  budgets partagés. Deuxième perte terminale, aucun replay ou nouveau rapport/
  recovered_120s. Tests de courses/timers/cleanup et comportements par défaut.
  L4 fusionnée par #102 mais tous les consommateurs restent sans capacité ;
  garde des seules références session/lifecycle et verrou L2 conservés. Clients/
  HA, collecteurs/launchers/superviseurs, framer/protocole/ouverture/TLS/profils,
  rapports/gates/contrats/workflows/budgets inchangés. Contrats150 s/rapports/
  admission versionnée et collecteur, puis activation distincte à revoir séparément.
  Aucun live/claim/décision/rerun/brut ; suite non validée et étape 8 suspendue.

- Issue #81, tranche 7/8-L4 : pont privé candidat dans V4Session, défaut-off,
  activé uniquement par les tests offline pour SessionReconnect/NoPongAfter120.
  Rejet close_client typé sans nouveau framing, latch TX synchrone, distinction
  TX en file/engagée, waiter privé sans close/replay et RX unique passif sous
  les échéances L3/budgets existants, sans capture ni double comptage. Observation
  EOF privée figée/provisoire et refus conservateurs de courses/arrêt/délai.
  Aucun retry/lifecycle/recovered_120s ; garde du seul import session et de
  l'absence de fournisseur consommateur, tests de courses/cleanup et régressions.
  L3 fusionnée par #101, verrou L2 conservé. Après fusion, le pont livré restera
  désactivé/non raccordé ; lifecycle/collecteur et contrats 150 s/rapports/admission
  versionnée puis activation distincte à revoir séparément. Aucun live, brut,
  workflow/gate/rapport/budget/HA modifié, suite non validée et étape 8 suspendue.

- Issue #81, tranche 7/8-L3 : contrat temporel immuable et vérification pure de
  déclarations, NON RACCORDÉS. Repères 120/150/240/360 s, récupération totale 120 s
  (EOF et réouverture avant 240), puis 120 s stables ; fin précoce permise.
  Politique pure bornée à T0+240 au lieu de 300, refus/latch/courses conservés et
  tests synthétiques étendus, aucun statut réel de succès produit. Verrou L2
  installé par #100 et vérifié au run #38859779145, conservé intact. Contrats/
  budgets actifs, runtime, rapports v1/v2 et protocol.md inchangés ; future
  instrumentation fermée 150 s et admission versionnée à spécifier avant usage,
  aucune capture brute autorisée. Aucun live, suite 7 non validée, étape 8 suspendue.

- Issue #81, tranche 7/8-L2 : préalable structurel candidat
  `quarantine-installation` en échec inconditionnel, deux NOT RUN fixes avant
  admission/secrets, et dépendance de dry-run sans changement de ses conditions.
  Tests locaux du script/graphe et régressions conservés. L1 est fusionnée mais
  reste non raccordée ; L2 sera installé seulement après fusion/vérification.
  Aucun runtime/gate/contrat/budget modifié, aucun nouveau live ; future
  intégration et activation distinctes, suite non validée et étape 8 suspendue.

- Issue #81, tranche 7/8-L1 : fondation pure de politique de quarantaine,
  sans I/O et NON RACCORDÉE aux chemins actifs. Éligibilité fixe, latch sans
  effet TX, échéances injectées réduisant T0+300, refus absorbants et candidat
  EOF provisoire sans preuve transport ni droit de retry. Tests unitaires
  déterministes et garde structurelle d'absence de raccordement. Proposition K
  inchangée dans sa portée : réception NON INSTALLÉE/NON ACTIVÉE, aucun nouveau
  live, rapport/gate/budget/protocole inchangé et étape 8 suspendue.

- Issue #81, tranche 7/8-K documentaire : bilan sourcé du run #38839083483
  (300 s continu puis refus message_classification/close_client, aucun EOF ni
  reconnexion) et proposition de quarantaine bornée jusqu'à EOF, NON INSTALLÉE.
  Coupure TX, lecture en vol, RX unique, suffixes privés, critères d'EOF/reprise,
  arrêts sûrs, ordre de revue et matrice offline future décrits. Aucun changement
  de code/test exécutable/protocole/budget/gate, aucune nouvelle observation réelle
  ni activation automatique ; suite non validée, étape 8 suspendue.

- Issue #81, tranche 7/8-I offline : diagnostic fermé phase/catégorie/message/
  lecture du scénario reconnexion, cause initiale conservée après nettoyage
  secondaire. Le framer reste en refus ; seul le discriminant déjà rejeté est
  nommé sans payload ni preuve de message complet. Suite/second rapport v2,
  lecteurs Python/Node compatibles v1 strict, sous-rapport 300 s inchangé.
  PR #96 effectivement fusionnée ; bilan MANAGER du run #38828423500 :
  continuous_300s puis inconclusive/protocol à 181042 ms sans EOF/reconnexion,
  suite non validée (deux scénarios exécutés, pas NOT RUN), cause inconnue.
  Tests synthétiques, aucune relance ni nouvelle autorisation live, étape 8 suspendue.

- Issue #81, tranche 7/8-H : candidat d'activation limité au retrait du job
  `suite-installation` et de son `needs`. Conditions push, gates session-suite,
  contrat, runtime, budgets, publication et statut global conservés ; tests
  structurels adaptés et régressions de refus offline maintenues. Revue MANAGER
  du HEAD/CI puis décision immuable distincte requises avant fusion. Aucun run,
  approbation ou claim réel par DEV ; suite/reconnexion NOT RUN, étape 8 suspendue.

- Issue #81, tranche 7/8-G2 : raccordement du gate session-suite, du moteur partagé
  et des deux rapports au workflow push existant. Superviseur externe 360/600/
  1020 s avec ACK avant scénario 2 et arrêt du groupe de processus, tests hors
  réseau d'un processus bloqué et de ses descendants. Export Python/Node borné,
  publication isolée et statut global sans succès partiel. Verrou suite-installation
  conservé à l'identique : aucun accès réel ni nouvelle validation de reconnexion.

- Issue #81, sous-ensemble 7/8-G1 : contrat d'admission `session-suite` fermé,
  ordre des deux scénarios et plafonds fixes liés à la décision MANAGER immuable
  et au claim distinct. Réutilisation des contrôles de provenance/revue/CI/
  environnement/recheck, avec tests GitHub simulés et refus des anciennes décisions
  et claims. Workflow, launcher et verrou suite-installation inchangés ;
  raccordement complet et activation restent à réaliser séparément. Aucun live.

- Issue #81, tranche 7/8-F : moteur séquentiel offline `session-300` puis
  `session-reconnect-no-pong`, budget fixe distinct, mesure de 120 s sur une même
  génération après EOF observé et inhibition Pong. Deux sous-rapports stricts
  Python/Node et résultat global refusant tout succès partiel. Tests sur le vrai
  gestionnaire simulé, nettoyage et deadlines. Verrou suite-installation conservé,
  aucun raccordement live/launcher, aucune nouvelle validation réelle ni étape HA.

- Issue #81, tranche structurelle 7/8-E : inhibition Pong opt-in à T+120 s sous
  verrou TX, rétablissement à la génération suivante, compteurs d'EOF observés
  distincts des fermetures locales. Tests offline du gestionnaire partagé.
  Verrou du workflow existant : deux résultats NOT RUN, aucun accès Hoben avant
  installation et revue de la suite complète. Plafonds proposés non activés dans
  [le plan de suite](docs/session-suite-plan.md). Aucun nouveau test réel par DEV.

- Issue #81, tranche 7/8-D : compteurs RX bornés et diagnostic catégoriel
  (`failure_phase`, `failure_category`, `message_category`, `read_slot`)
  dans le rapport `session-300`, validés côté Python et JS. Aucun octet RX,
  identifiant ou valeur domestique exporté. La cause du run précédent reste
  inconnue et l'étape 7 non validée ; aucun nouveau run réel par DEV.
  Les points d'arrêt distinguent classification, frontière, corrélation,
  validation de réponse et transport, sans exporter de type inconnu numérique.
  Les compteurs publics saturent à 1 Mio sans changer le budget d'arrêt.
  Régressions du rapport projeté après dépassement cumulé et chunk >4096 octets,
  avec validation indépendante Python/Node du même JSON projeté.

- Issue #81, tranche 7/8-C : correction de la création exclusive du rapport
  `session-300` en mode 0600, avec nettoyage du fichier partiel et fermeture du
  descripteur en cas d'erreur. Tests hors ligne du writer et de son appel réel
  depuis `main()` ; aucun changement de protocole, budget, gate ou autorisation.
  Le run 38729755965 reste **NOT RUN / résultat non vérifiable**.
- Issue #81, tranche 7/8-B : framing Ping/DataResponse opt-in sous hypothèse
  `session-300`, avec sonde réutilisant le gestionnaire V4 partagé et voie GitHub
  dédiée soumise aux gates MANAGER. Budgets 300 s utiles / 360 s globales,
  trois ouvertures, 1 Mio RX et six lectures fixes au maximum.
- Rapport à compteurs/catégories stricts, publication isolée et absence de replay.
  Aucun changement du client HA, des voies H1/H2 ou HA parity ni des commandes.
  Validation réelle 300 s : **NOT RUN** ; frontière OpenedClient non prouvée.

## v0.1.0-beta1 — First public beta

First HACS-testable beta of the unofficial community Hoben integration.

### Included

- UI configuration with private HOBEN identifier handling.
- MyHOBEN association flow using the reviewed `DeviceAuthReq → DeviceAuthRes → OpenedClient` client path.
- Persisted DeviceGuid lifecycle and reauthentication support.
- Read-only V4 polling through the shared coordinator.
- V4 sensors/binary sensors for the currently established read-only state.
- English and French translations.
- Privacy-safe Home Assistant diagnostics built from an explicit allowlist.
- Deterministic protocol and Home Assistant test suites, HACS validation and Hassfest.
- MANAGER-gated authenticated read-only live validation for runtime changes.

### Known limitations

- Beta quality: this release is intended for early community testing, not a stable deployment guarantee.
- Real-device validation is centered on the reference Hoben Osmose using protocol profile V4.
- V6/V6v16 and other Hoben models are not yet guaranteed.
- No stove-control write command is exposed: no start/stop, target-temperature change or ventilation control.
- Warning/fault mappings, PVI meaning, DataUpdated details and other unresolved protocol fields remain intentionally incomplete where `protocol.md` does not establish them.
- The project is unofficial and is not affiliated with Hoben, Inovalp, Home Assistant or HACS.


## Historique technique — fusions vérifiées

Les descriptions ci-dessous proviennent de l'ancienne roadmap. Les fusions
suivantes ont été vérifiées via l'API GitHub le 14 octobre 2026 ; une fusion
sur `main` ne prouve pas à elle seule une publication de release ou un test réel.
Les limites de validation de chaque description restent applicables.

| PR | Date de fusion (UTC) | Base | SHA de fusion |
| --- | --- | --- | --- |
| [#22](https://github.com/Guillaume0385/ha-hoben-community/pull/22) | 2026-10-04 | `main` | `24208ac9b494311f2a06279f2aba5a916c701a25` |
| [#24](https://github.com/Guillaume0385/ha-hoben-community/pull/24) | 2026-10-04 | `main` | `5e27ba08458885a20b91b08e5758ccd487f12874` |
| [#27](https://github.com/Guillaume0385/ha-hoben-community/pull/27) | 2026-10-05 | `main` | `65e7984934a93fbc4a87fd99c7ec303ed980655a` |
| [#33](https://github.com/Guillaume0385/ha-hoben-community/pull/33) | 2026-10-06 | `main` | `0addba7f7c9e9c1e13be96947a5f56fb37e02cb7` |
| [#35](https://github.com/Guillaume0385/ha-hoben-community/pull/35) | 2026-10-06 | `main` | `ad9b45b06fdcbff7b837137a0c22953aa2d78e1d` |
| [#37](https://github.com/Guillaume0385/ha-hoben-community/pull/37) | 2026-10-07 | `main` | `39364830151310c00eaa5dd82aec44d84ae863f0` |
| [#45](https://github.com/Guillaume0385/ha-hoben-community/pull/45) | 2026-10-07 | `main` | `18b60c13fe12deaa0578787c139df9d4fe02c1e6` |

### Diagnostics HA — Issue #36 / PR #37, complétés par #45

`diagnostics.async_get_config_entry_diagnostics` implements the standard HA
config-entry download API using existing in-memory runtime state only. The
integration-owned JSON is an explicit allowlist, intended for public GitHub
support issues. HA wraps it with its standard system/integration metadata.
No ConfigEntry data/options, entry ID/title, private identity fingerprint, entity
state or decoded household value is read by the adapter. No transport, refresh,
reconnect, association, Modbus operation or background task is started; no client,
coordinator, registry, entity or ConfigEntry state is mutated.

The payload schema contains the public domain, entry lifecycle/schema versions
and `runtime_available`. With a runtime, it selects bounded primitive fields from
`HobenClient.safe_report()` (state, neutral profile, assigned-DeviceGuid boolean)
and `RawStoveSnapshot.safe_report()` (profile, public product/revision/software/
application metadata and register count). Coordinator metadata contains last
update success, the fixed 60-second polling interval, snapshot availability and
a sanitized last-error category. A retained snapshot describes the last accepted
read, not current connectivity. Without runtime, only the lifecycle/static
metadata is returned; without a successful snapshot, `snapshot` is null.

The HA error boundary (#43) preserves typed Hoben categories through a real
coordinator failure. The shared HA-only `safe_reports.py` validates and copies
existing safe-report codes/reasons and limited numeric metadata into the existing
HA exception class. Its message suffix lets HA's existing failure log distinguish
those same categories without a new logger, traceback or event journal. This
includes the existing decoder's `invalid_v4_snapshot` category when it rejects a
local V4 snapshot, without exposing registers or attributing the failure to the
server. HA keeps its normal logging/deduplication lifecycle. Diagnostics revalidate
the copied primitives using the same allowlist, without retaining a source
exception for export. Unannotated HA wrappers retain fixed authentication/update/config-entry
categories; arbitrary errors or unusable Hoben error contracts use
`unexpected_error`. No exception text, arguments, traceback or chains are
inspected to reconstruct a cause. Unknown keys, malformed report contracts,
non-primitive values and fields outside approved value ranges are omitted.
After a successful refresh, `last_error` is null even if HA retains its previous
`last_exception`: this is current status, without error history or counters.
Error classes, authentication polling stop, availability, the 60-second interval,
client retries/backoff, accepted data, identity persistence and cleanup are retained.
GUIDs, authorization codes, credentials, raw frames/register values, private
fingerprints, household measurements and derogation/entity states are excluded.
Unresolved warnings/fault labels, information bits, date/time, PVI and DataUpdated
remain unresolved in `protocol.md`; no mapping or unsafe raw field is added.

Offline HA regressions cover the real diagnostics HTTP download, loaded and
unloaded entries, missing runtime/snapshot, failed updates, typed/unexpected
errors and future or malformed safe-report extensions. Synthetic private inputs
are recursively excluded from keys and values, including the complete HA JSON
download. Tests enforce JSON bounds, deterministic output, no new I/O/tasks and
unchanged runtime/storage/registry state. Existing protocol/client, config-flow,
entity, translation and trusted live code is unchanged. This completes only the
sanitized-diagnostics implementation item; other v0.1 roadmap gaps remain.
This runtime addition requires independent CODEX REVIEW and MANAGER exact-HEAD
authenticated validation before merge under the existing policy. The trusted
fixed read-only gate remains a regression gate and does not export diagnostics.

The #43 regressions use real coordinator refreshes, scripted synthetic TLS
responses, normal HA polling timers and full HTTP diagnostics downloads to cover
typed categories, failure/recovery, deduplication, bounds, privacy and unchanged
I/O/storage. They establish the observability defect and its correction only;
the cause of the historical outages and the then-installed commit remain unknown.
A future passive report needs the actual installed public ref, typed category,
reliably observed recurrence/window, categorical availability and recovery.
Deduplicated HA log counts do not establish the number of failed refreshes.

### Home Assistant authorization pairing (offline, #34 / PR #35)

Issue #34 connects the reviewed association API to the initial config flow and
entry-bound reauthentication. The existing normalized private identifier,
fingerprint duplicate check and refresh path remain the entry point. An already
authorized V4 read succeeds without requesting a code. Authorization-required
closes the temporary client before showing a password-only authorization form;
no TLS connection, protocol task or code provider waits between forms. Only the
initial flow keeps its normalized identifier privately between steps. Reauth
reads the current ConfigEntry.data at each attempt and checks its fingerprint.

Each explicit code submission locally converts decimal text to UInt16, opens a
fresh client and calls async_associate exactly once. The client alone owns the
handshake and decides whether a provider is needed. There is no automatic resend,
retry, protocol duplication or Modbus read/write on this submission path. Only a
supported, unambiguous V4 opening with nonzero DeviceGuid is committed; subsequent
reading belongs to normal setup/coordinator operation. Reauth updates only the
successful DeviceGuid assignment and reloads the same entry, preserving its ID,
unique ID, title and options. Concurrent identity changes cannot adopt a stale
assignment. Failures and cancellation close the client without altering storage.

The authorization code stays local to the active submission and is never stored
in ConfigEntry data/options, flow attributes/context, logs, exceptions or form
defaults. English/French forms expose fixed errors for invalid identifiers,
authorization-required/rejected/timed-out, stove connection required, maintenance,
transport and unsupported/protocol responses. Retry requires another submission.
UInt16 is a wire representation constraint, not a server code range, digit-count
or lifetime claim. Code source/presentation and first real association remain
unknown pending MANAGER evidence.

Offline HA regressions exercise real form lifecycles, cancellation and cleanup,
authoritative entry data, identity/duplicate protections, storage and privacy,
plus real typed-client wire sequences on scripted TLS transports. This runtime
config-flow change requires independent CODEX REVIEW and the existing exact-HEAD
MANAGER authenticated gate before merge. The privileged fixed read-only suite,
live workflows and credential policy are unchanged and do not submit a code.

### Protocol foundation — DeviceAuth association (offline, #32 / PR #33)

Issue #32 adds `HobenClient.async_associate(*, authorization_code_provider=None)`
to the existing HA-independent client. The async zero-argument provider returns
an int representable as UInt16 and is awaited only after DeviceAuthReq, at most
once. The MANAGER's 2026-10-06 static analysis establishes the one-byte `2F`
marker for this interoperability path (`protocol.md` §5). The shared handshake
retains coalesced bytes, accumulates fragmented prefixes, answers leading Ping
and sends the pure encoder's `30 + UInt16-LE(code)` before awaiting OpenedClient
or a documented CloseClient. A repeated request after submission fails without
resending. Existing OpenedClient suffix/profile checks still apply; its complete
length and later-arriving suffixes remain unknown.

Association performs one fresh verified TLS attempt, with no Modbus read/write
and no automatic retry, regardless of the refresh retry settings. The existing
finite handshake_timeout includes provider waiting; this local budget is not an
inferred code lifetime. Successful supported V4 opening adopts DeviceGuid using
the existing sensitive persistence accessor. `AssociationResult` contains only
public opening metadata, without identifiers, code, provider or household data.
Missing provider surfaces authorization-required; invalid/failed provider gets
`HobenAuthorizationCodeError`, without arbitrary exception text. Documented
server closures and transport/protocol failures retain distinct typed errors.
No credential is written to storage. Association preserves last_snapshot and
shares the refresh lock; async_close cancels either operation and cleans up.

Offline regressions cover the wire sequence, all two-part receive splits,
byte-at-a-time reads, coalescence, Ping/Pong, closure/rejection, invalid inputs,
unsupported/ambiguous openings, timeouts, cancellation, serialization, identity
reuse, confidentiality and absence of Modbus/control requests. Existing refresh
and probes do not supply a code and keep their observation-only path. The HA
form above uses this API only on explicit authorization submission. The first real
association, code presentation and server timing still require MANAGER evidence;
no authenticated validation is triggered by development or ordinary CI.

### Décodeur V4 et premières entités — PR #27 (Osmose de référence)

Issue #26 / PR #27 implements a **Home Assistant-independent V4 semantic
decoder** above the unchanged raw `RawStoveSnapshot` API. `v4_state.py` exposes
`decode_v4_snapshot(snapshot) -> V4StoveState` and `decode_v4_temperature(raw)`.
The state is frozen/hashable and the decoder requires V4 and exactly 20 UInt16.
It performs no I/O and does not mutate the snapshot or move transport/session
concerns into the profile layer. The milestone was validated by MANAGER and
merged on **2026-10-05**, on exact HEAD
`288d6408d376dcec875ea09135eab800e5563b4f`.
The [MANAGER PASS report](https://github.com/Guillaume0385/ha-hoben-community/pull/27#issuecomment-6001144860)
records authenticated validation, successful HA setup and a private simultaneous
comparison with MyHOBEN. It applies to the reference Osmose and observed
situations only, not all models or every possible state.

This increment must at minimum:

- decode V4 temperatures as signed Int16 values with the documented **/10 °C**
  conversion and handle the `0x0FFF` unavailable sentinel;
- decode register 1024 as packed mode + OnOff;
- decode register 1030 as packed power + V4 operation state;
- decode register 1028 ventilation as Normal / Silence / Boost;
- expose the established derogation values/units while keeping write/control
  behavior out of scope;
- leave warnings, combustion-fault labels, date/time packing, PVI and other
  partially established fields raw/partial until their mappings are complete;
- add deterministic unit tests for every implemented conversion and boundary;
- remain independent from Home Assistant entities so the decoder can later move
  cleanly into `pyhoben`.

`HobenCoordinatorData(raw, state)` combines raw metadata and semantic values from
one client refresh every 60 seconds. Decoding runs before successful DeviceGuid
rotation persistence; a decoding failure keeps the previous data and is sanitized
through the existing protocol error mapping. Entities use `CoordinatorEntity`
availability and read memory only. Setup forwards `sensor` and `binary_sensor`;
real entity listeners replace the artificial no-op subscriber. Partial setup
failure unloads platforms, shuts down polling, closes the client and discards
runtime_data. Normal unload removes listeners before shutdown; reload preserves
entity/device identities and uses the persisted DeviceGuid.

The increment includes six core sensors (ambient/target temperature, power %, V4
state/mode, ventilation), diagnostic smoke/combustion-air temperatures, diagnostic
wired/RF ambient temperatures disabled by default, three derogation value sensors
and active/scheduled binary flags. A third binary sensor explicitly names the
controller OnOff request/read-back, without implying current combustion or using
RUNNING. Inactive derogation numeric values are unknown. Setpoints have no
measurement state class; enum sensors declare known snake_case options. Stable
unique IDs append an entity key to the config entry's non-secret fingerprint.
All attach to the existing stove and use EN/FR entity/state translations.

The fixed MANAGER probe now decodes both existing client refreshes and reports
only `v4_decode_count: 2` alongside prior sanitized metadata/counts. It adds no
session/read/retry and publishes no raw/decoded household values; the trusted
workflow is unchanged. This execution check cannot replace the private UI
comparison.

The separate manual `--live-v4-validation-values` CLI mode supports that private
comparison with one `HobenClient.async_refresh()` and no retry. It refuses
`GITHUB_ACTIONS=true` before credentials, client construction or network I/O and
is never invoked by a workflow. Its sole JSON includes a UTC timestamp, twenty
UInt16 words explicitly addressed 1024–1043, and the sixteen entity keys with
raw codes, decoded values and effective HA properties. Inactive derogation
numeric values remain in the raw/model fields while their HA values are null.
Unknown codes retain their raw value with null semantics. The export excludes
identifiers and tracebacks; it contains household values and must stay out of
public logs, artifacts and PR comments. Sharing with MANAGER is voluntary and
only through private chat during validation. Offline tests compare all sixteen
exported HA values with the real entity properties and protect the unchanged
public pre-merge report.

The final MANAGER validation passed the exact-HEAD authenticated gate and
confirmed ambient/target temperatures, operation mode, ventilation, OnOff and
observable state/power against MyHOBEN, plus the observed derogation behavior.
Only compared fields, pass/fail and date were published; no household values or
identifiers were disclosed. This completed increment remains strictly
**read-only**. Future changes require fresh exact-HEAD review and the applicable
MANAGER validation; an earlier SHA's approval/live result cannot approve them.

Next protocol gaps remain separate: warning-bit and fault-label tables,
date/time packing, PVI's reliable V4 meaning, unknown information bits and
DataUpdated metadata/framing. They have no ordinary HA entities in this increment.

### Config flow et coordinator brut — PR #24

Issue #23 adds the first functional HA runtime layer over the completed client.
The UI accepts one sensitive **Identifiant HOBEN**, validates it with the existing
normalizer and performs exactly one `HobenClient.async_refresh()` before entry
creation. The temporary client closes on success, error and cancellation. Only
a successful V4 raw refresh with a nonzero server-assigned DeviceGuid can create
an entry on the original path. The later #34 increment above adds an explicit
authorization form and an association-only opening path.

`ConfigEntry.data` stores normalized `user_guid` and assigned `device_guid`, both
sensitive. A full SHA-256 fingerprint with fixed `hoben:user_guid:` domain prefix
provides the duplicate-resistant unique ID and device identifier. Titles, names,
errors and logs never expose the GUIDs. English/French custom-component texts
live directly in `translations/`, without a Core strings.json dependency.

`async_setup_entry()` constructs the client from persisted identity, awaits the
first refresh and stores typed client/coordinator objects in `entry.runtime_data`.
The `HobenDataUpdateCoordinator` keeps `RawStoveSnapshot` data and polls every
**60 seconds**. An entry-owned subscriber enables polling even before any entity
exists. Successful identity rotations update only `device_guid` through HA's
config-entry API; unchanged values do not update storage. Transport failures map
to `UpdateFailed`/setup retry, authentication failures stop polling with
`ConfigEntryAuthFailed`, and protocol/Modbus/unsupported profiles fail setup with
sanitized `ConfigEntryError`. Only HobenClient owns network retries. Unload stops
the timers and closes the client; HA discards runtime data, and reload reconstructs
the client with the persisted identity.

Authentication failures start an entry-bound `SOURCE_REAUTH` confirmation. It
accepts no identifiers and retries one client refresh using the entry's current
persisted UserGuid/DeviceGuid. The fingerprint must still match the existing
entry. Success updates only a newly assigned DeviceGuid and uses HA's
update/reload/abort helper to resume polling, even when the identity is unchanged.
Failure keeps the confirmation open with a sanitized translated error, without
changing storage or creating another entry. The #34 increment transitions an
authorization request to a separate code form; only a subsequent explicit
submission can send DeviceAuthRes. A different
HOBEN identity requires an explicitly new configuration, not a silent reauth
identity change.

One device is registered with a neutral name, manufacturer Hoben, safe protocol
profile and OpenedClient software version. No commercial Osmose model is inferred.
No semantic entity, permanent connection, DataUpdated, diagnostics,
reconfiguration or write/control path belongs to this increment.
The subsequent V4 decoder/entities milestone (#26 / PR #27) completed that
semantic layer and was validated on the reference Osmose on 2026-10-05.
Explicit pairing is added separately by #34 above.

HA orchestration is tested offline using the separately pinned
`pytest-homeassistant-custom-component==0.13.367` / HA 2026.9.4 / Python 3.14.2+
environment and new `ha-tests` CI job. The existing Python 3.12 protocol suite
stays HA-independent. The trusted MANAGER authenticated exact-HEAD gate is retained
unchanged; the existing live suite validates the underlying client path.
HA tests also cover reauth initiation, confirmation, failure/retry, identity
rotation, reload and resumed polling. Scripted transport tests use the real client
to prove that initial reauth requests never send a pairing response automatically.
The later #34 tests cover the response only after explicit code submission.

### Client lecture seule et cycle DeviceGuid — PR #22

`client.py` implements the intended protocol API for the Home Assistant
coordinator: `HobenClient(user_guid, device_guid=None)`, `async_refresh()` and
idempotent `async_close()`. It contains no HA objects/imports and stays inside
`custom_components/hoben/` until a later extraction to `pyhoben`.

`DEFAULT_BUILD` (34) and `DEFAULT_DEVICE_INFO` are defined once in `client.py`
and shared with the exploratory probes. The default DeviceInfo retains the
documented historical community `GitHubActions` descriptor. The fixed live suite
does not pass build/DeviceInfo overrides, so it exercises the same defaults the
HA caller uses. Offline regressions pin the documented default packet
and forbid the live suite from substituting exploratory probe settings.

The client owns a private normalized UserGuid and a private, in-memory,
persistable DeviceGuid. Without a persisted identity it starts with
`INITIAL_DEVICE_GUID` (32 ASCII zeroes). A supplied identity is validated before
any network I/O: only the proven 32-byte ASCII constraint is enforced, without
inventing a hex/GUID format. After an unambiguous supported V4 OpenedClient, the
returned DeviceGuid is validated and adopted immediately, before the read. It
survives subsequent read failures and is automatically reused on every later
refresh or transport retry. Unsupported/ambiguous openings do not update it.
The deliberately sensitive `device_guid_for_persistence` accessor is the sole
identity export; the client writes no storage. HA code explicitly
persists it in ConfigEntry storage. `has_assigned_device_guid` is non-sensitive.

Each refresh attempt uses a fresh verified `myhoben.fr:465` TLS transport:
OpenClient with current identity → OpenedClient/profile/boundary checks → adopt
identity → one raw application read → validate response → close. Only V4 is
implemented: FFFF, unit 1, function 04, address 1024, quantity 20. UNKNOWN and
other profiles fail with typed errors. `RawStoveSnapshot` is immutable and holds
exactly 20 raw UInt16 registers plus public product/software/profile metadata,
with no GUID, raw packet or session object. The **client still exposes raw values
by design**, while `protocol.md` now documents the V4 1024..1043 semantics and
formatting recovered from MyHOBEN. The dedicated V4 semantic decoder described
above implements the next layer; the raw transport/client model must not be
overloaded with UI conversion logic.

The client shares `_open_session()` and the V4 exchange primitives instead of
duplicating frames. Existing `open_session_once()` and
`open_and_read_v4_once()` remain available for exploratory tools/tests. Leading
Ping gets Pong; buffered unclassified OpenedClient suffixes and trailing response
bytes are rejected without reframing. The complete OpenedClient length remains
unresolved, including possible suffixes arriving in a later TLS read.

The current fresh-session-per-refresh lifecycle is now explicitly transitional.
The [active v0.1 series](project.md#critères-de-développement-actifs--session-persistante-v4) targets a persistent session **only after** the
existing strict opening path has accepted OpenedClient and Task 1 has established
a safe reference-Osmose handoff to post-open reception. The persistent work must
not resolve the unknown universal OpenedClient boundary by assumption. If the
handoff remains ambiguous, persistent reception stays blocked.

The default transport retry policy is two total attempts: immediate first
attempt, close/discard on a transport failure, one nonblocking 1-second backoff,
then a fresh transport using the current identity. Configuration permits 1..2
total attempts and 0..30 seconds of backoff. Protocol/authentication errors,
DeviceAuthReq, CloseClient, unsupported profiles and Modbus exceptions never
retry. Cancellation propagates and closes the transport. An async lock serializes
refreshes including backoff and identity updates. `async_close()` permanently
closes the client, cancels its active refresh, waits for cleanup and prevents
queued/new refreshes. The caller provides recurring scheduling.

`exceptions.py` exposes distinct input, invalid-credential, authorization,
documented server-closure, unsupported-profile, protocol, Modbus, transport,
timeout, retry-exhaustion and closed-client failures. Repr, diagnostics and
errors never contain identities, caller descriptions or server payloads. The
last accepted profile and last successful snapshot are retained in memory.
No pairing, file persistence, HA semantic entities or control belongs to this
completed client increment. V4 semantics and read entities belong to the
subsequent completed decoder increment described above.

The opt-in probe keeps TLS-only, session-open, synthetic negative and exploratory
`read-v4-state` modes. The fixed MANAGER-approved `--live-premerge` path now uses
HobenClient itself: two sequential refreshes on one instance, initial zero
DeviceGuid then automatic assigned-identity reuse, each with a fresh session and
one V4 read. Live retries are disabled so success means exactly two sessions and
two reads. Only public metadata/counts and validated reuse are exported; the
credential remains the sole input. Offline CI precedes exact-HEAD MANAGER review.
The MANAGER run for PR #22 confirmed identity reuse across two fresh TLS sessions
and two successful 20-register raw V4 reads on the reference Osmose on 2026-10-04.
The one-shot lifecycle was merged in PR #22; `protocol.md` records the reviewed SHA and sanitized
successful run. This live run did not itself establish V4 register semantics; those semantics
were subsequently recovered statically from MyHOBEN and are documented in
`protocol.md` and validated dynamically by MANAGER on 2026-10-05 in PR #27.
Neither validation establishes all-model support.



## Règle de tenue du changelog

Toute PR documente les modifications réellement livrées, avec date, numéro de PR, SHA de fusion et tests. MANAGER vérifie l'entrée ou une justification d'absence d'impact à chaque revue.


### Documentation — synchronisation vers `main` par PR #78 (en attente de fusion)

Nettoyage des documents actifs, sécurité et gouvernance expérimentale. Ces changements proviennent de la documentation préparée sur `experimental`
(notamment la PR #77, fusionnée sur `experimental` le 14 octobre 2026, commit de fusion `fd4453e9bd229d9c33c91c0c63ccdc31acbd528c`) ; la PR #78 propose leur synchronisation documentaire
vers `main` sans importer de code, tests, scripts ni workflows expérimentaux.
**Tant que la PR #78 n'est pas fusionnée, cette entrée décrit une livraison
proposée et non réalisée ; le SHA de fusion et les tests de livraison restent
à compléter après fusion.**

Corrections documentaires du 14 octobre 2026 : contrats d'admission/recheck et
limites des reruns restaurés depuis les gates installés ; statut de #75 vérifié ;
archivage des sections non V4 complètes avec provenance ; cartographie V4,
critères des six tâches actives et distinctions faits/hypothèses conservés ;
liens et renvois corrigés ; observations H1/H2 reliées à leurs sources.
Les vérifications des sources expérimentales sont consignées dans la PR #77 ;
les vérifications propres à la livraison documentaire sont celles de la PR #78.
Aucun code exécutable, test live ni commande poêle n'est inclus. La fusion de
#78, si autorisée, sera une livraison **documentaire uniquement** sur `main`.
