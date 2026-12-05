# #258 — preuve HA push, exclusivement hors ligne

## 3B3 — raccord manuel proposé, essai réel NOT RUN

Les sections 3A/3B1/3B2 ci-dessous décrivent leurs tranches initialement inactives.
3B3 raccorde uniquement le choix individuel `ha-push-nominal` du workflow HA
existant, sur experimental et tentative 1. Catalogue historique, `all` et runtime
du plugin restent inchangés. Le [guide opérateur](manual-test-campaign-guide.md#scénario-ha-nominal-258)
décrit le lancement après revue/fusion et autorisation distincte. DEV ne lance
aucun essai, dispatch ou rerun.

Le parent [fixe](../scripts/ha_push_nominal_route.py) lit le contexte natif et le
résultat de construction du même checkout propre, sans ID d'image fourni par le
candidat. Recette digestée et dépendances restent inchangées. Le
[profil](../scripts/ha_push_runtime_profile.py) compare avant démarrage les
couches de base et l'environnement effectif de l'image construite et du conteneur.
`Env: []` signifie aucune injection, et non un environnement effectif vide.
Les trois variables publiques normatives sont contrôlées par empreinte exacte
issue du config OCI linux/amd64, vérifié depuis le digest du Dockerfile ; toute
addition, omission, duplication ou substitution est refusée. Seul le profil
fermé vérifié est projeté, jamais les valeurs ni les dumps d'inspection.

Le [superviseur](../scripts/ha_push_nominal_supervisor.py) observe configuration,
mounts du bundle possédé, appartenance du PID au cgroup et compteurs noyau.
Le [gardien](../scripts/ha_push_nominal_guard.py) mesure cgroup, propriétés `/proc`
du processus réellement lancé, canaux privés, retour et attente. Les capacités
SETUID/SETGID/KILL restent celles du confinement existant ; aucun SYS_PTRACE ajouté.
Le worker ne reçoit l'identité qu'après vérification effective UID/GID/capacités,
NoNewPrivs, argv et environnement minimal ; aucune identité par env/argv/disque.
L'origine CLOCK_MONOTONIC est comparée sur un canal privé avant transmission de
l'identité, avec offsets de namespace nuls et même boot noyau. Ces identifiants
privés ne sont pas projetés. `/proc`/cgroup non observables, origine inconnue,
inspection ou reçu manquant : refus, sans reconstruction depuis le candidat.

Le [wrapper](../scripts/ha_push_nominal_worker.py) crée une HA privée neuve et les
vrais propriétaires push ; il relève les instants entiers en millisecondes aux
événements, sans déduire une date des durées tronquées. Les limites restent
360 s depuis l'armement du superviseur, collecte jusqu'à hard−40 s, cleanup 10 s
et hard−30 s, arrêt HA 10 s et hard−20 s, puis terminaison/reaping. Aucun budget
renouvelé à l'initiale ou après cleanup. Asyncio reste coopératif ; gardien et
superviseur vérifient indépendamment processus/namespace et nettoyage.

La réserve externe existante de 20 s est découpée sur la même échéance hard :
reçu attendu avant hard−15 s, acquittement/arrêt nominal avant hard−12 s,
arrêt coopératif de secours avant hard−10 s (au plus 2 s d'attente), SIGKILL
avant hard−8 s, constat indépendant arrêt/PID nul avant hard−6 s, suppression
forcée avec volumes avant hard−3 s, puis recherche par ID exigeant l'absence
avant hard. Chaque appel moteur est borné par sa sous-échéance ; aucune attente
ne consomme la réserve de la phase suivante. Ces bornes ne réarment pas les
budgets précédents. Le fallback ne publie jamais SUCCESS ; moteur indisponible,
arrêt non attesté ou conteneur encore présent après DELETE restent refusés.

Les témoins expurgés sont transférés séparément du rapport ; seul le job result
ajoute les résultats natifs finaux des jobs. Python construit/valide le rapport,
puis Node le vérifie indépendamment contre les entrées propriétaires et le
contexte natif, sans prendre ses sources du candidat Python. Le schéma conserve
`execution=passive` et la sous-preuve locale `execution=offline` : aucune promotion
par drapeau. Un JSON hors de cette voie native ne prouve aucune autorisation ni
origine des sources. Les formats historiques restent refusants pour ce rapport.

La vérification locale Cloud peut ne pas exposer le cgroup hôte ou les namespaces
de temps ; le collecteur refuse alors avant de transmettre l'identité. Le test
noyau dédié ne donne jamais une réussite de substitution. Les tests des vrais
propriétaires HA utilisent des streams synthétiques ; ni négociation TLS réelle,
cadence serveur ni validation sur HA installé n'en sont déduites.

Cette tranche implémente `HOBEN-258-NR-HA-PUSH-001`. Le collecteur de fixtures
[OfflinePushCollector](../ha_tests/ha_push_nominal_collector.py) utilise le vrai
`AsyncTlsTransport`, `HobenClient` et coordinateur en mode push. Seule la couche
`asyncio.open_connection` est remplacée par les streams en mémoire d'`OfflineWire`.
Le constructeur refuse une liaison non remplacée ou un client déjà utilisé.
Le harnais HA interdit également les sockets externes. Aucun CLI, accès à HA
installé, chargement de secrets ou branchement à une campagne manuelle n'est ajouté.

## Séquence et témoins

Le collecteur effectue un seul refresh initial, puis observe sans refresh, sonde,
polling réseau ni demande de reconnexion. Le transport synthétique atteste les
options réelles du chemin TLS : hôte/SNI `myhoben.fr`, port 465, contrôle de nom et
`CERT_REQUIRED`. `tls_policy_verified` prouve cette configuration dans le test,
pas une négociation TLS ni un certificat serveur réellement observés.

L'initiale doit avoir un témoin de lecture `(génération=1, séquence=1)` et un
snapshot effectivement présent dans le coordinateur. Chaque notification retenue
doit ensuite traverser le callback du propriétaire, puis être appliquée au même
coordinateur. Des taps synchrones d'instance délèguent aux méthodes originales et
vérifient l'identité des objets raw/state appliqués, sans exporter leur contenu.
Ils sont restaurés au nettoyage. Cette observation n'altère aucun fichier runtime.

Le couple génération/séquence est celui du propriétaire **local**, pas un
identifiant serveur inventé. Répéter un callback avec le même témoin ne compte
pas deux fois. Deux livraisons valides distinctes peuvent contenir exactement les
mêmes valeurs : elles obtiennent deux séquences locales et sont comptées si elles
sont toutes deux appliquées. L'absence de notification de listener HA sur une
valeur égale ne suffit donc pas à conclure à une absence d'application.
Une notification avant application de l'initiale ne prouve pas l'ordre demandé
et rend cette preuve non conforme. Les candidats invalides/non V4 ne sont pas
crédités ; le contrat du plugin sur leur abandon reste inchangé.

## Bornes et résultats

- Initiale : 10 s au plus, borne exacte exclue pour un succès, cohérente avec
  la borne de bootstrap existante. Elle n'autorise aucune nouvelle tentative.
- Observation : 300 s au plus après l'initiale ; arrêt dès deux applications
  attestées. Cette fenêtre reprend une durée de test bornée existante, sans
  supposer une cadence des notifications naturelles. La borne exacte est exclue
  pour créditer une notification. Le temps virtuel des tests ne prouve aucun
  temps serveur. Des réceptions dans un même tour d'événements restent distinctes.
- Nettoyage : réserve séparée de 10 s ; maximum nominal total 320 s. Les timeouts
  asyncio bornent les attentes coopératives, sans prétendre à une supervision
  système externe ou à une libération de socket physique dans ce test synthétique.

`SUCCESS` exige une seule connexion/ouverture, exactement une requête V4, une
initiale appliquée, au moins deux notifications valides distinctes toutes appliquées,
la même génération saine jusqu'à l'arrêt et toutes les attestations de fermeture.
`INCONCLUSIVE` exige la fenêtre complète, moins de deux notifications et une
session restée saine et nettoyée. Une livraison invalide correctement abandonnée
ne fabrique ni succès ni défaut du plugin. `FAILURE` prime pour un défaut établi :
lecture initiale manquante/refusée, lecture/ouverture supplémentaire, coupure,
notification valide non appliquée, annulation, témoin incohérent ou cleanup non
attesté. Aucune reconnexion ne peut réparer ce résultat. `NOT RUN` n'atteste aucune
exécution ni aucun nettoyage.

## Rapport et portée

Le [contrat Python fermé](../scripts/ha_push_nominal_proof.py) impose schéma 1,
`execution=offline`, `boundary_proven=false`, bornes fixes, compteurs typés,
chronologie relative, séquences uniques et verdict recalculé. JSON canonique
borné à 8192 octets, 64 notifications maximum ; clés supplémentaires, booléens
déguisés en compteurs, répétitions et promotions de verdict sont refusés.
Aucun registre, valeur, métadonnée opaque, GUID, identifiant privé, trame, exception
libre ou objet HA n'est sérialisé.

Les tests réutilisent le [pilote initiale/cache](../ha_tests/test_campaign_initial_scope_258.py)
et vérifient le scénario sur le vrai chemin HA, les valeurs identiques, les
replays de témoins, les invalides, les pertes/lectures supplémentaires,
l'application manquante, les deadlines et le nettoyage. Les scénarios historiques,
leur validateur Node, les workflows/gates et le plugin restent inchangés.
Ce rapport dédié n'est ni une admission ni un format live. Tests réels : NOT RUN.

## Préparation 3A — noyau passif, désactivé

`HOBEN-258-NR-HA-MANUAL-3A` extrait les taps dans
[PushWitnessCollector](../scripts/ha_push_nominal_witness.py), sans déplacer
l'orchestration HA vers une entrée réelle. Ce noyau synchrone reçoit trois
fonctions obligatoires : horloge, séquence locale courante et vérification de
l'application. Aucun défaut vers une horloge native, fabrique de client,
connexion, lecture, sommeil, secret, variable d'environnement ou CLI.
À construction, la collecte est désactivée et la preuve reste `NOT RUN`.

L'adaptateur synthétique conserve tous ses contrôles de fraîcheur et de transport
remplacé, l'unique refresh, les deadlines, les vérifications d'identité HA et le
nettoyage. Il réutilise le noyau pour les réceptions/applications. Une panne du
témoin délègue toujours la livraison originale une fois et invalide la preuve ;
les références de payload sont libérées après le callback, jamais sérialisées.
Les réponses injectées sont des témoins de test, pas une authentification : un
futur adaptateur devra les attacher aux vrais propriétaires. Le noyau n'atteste
à lui seul ni l'initiale, ni TLS, ni la fermeture.

Le schéma 1 reste strictement `execution=offline`, `boundary_proven=false`.
`SUCCESS` exige `complete` ; `deadline` avec deux notifications créditées est
refusé même après recalcul du verdict. La fenêtre saine complète avec zéro/une
notification reste `INCONCLUSIVE`. Bornes 10/300/10 s et verdicts inchangés.
Les tests de transport synthétique/HA continuent de prouver la séquence complète ;
les tests du noyau couvrent les fonctions injectées et la non-activation.
Le noyau et son validateur sont absents de tous les `SourceBundle`, y compris
le bundle de campagne. Aucune entrée active ne les importe.

## Raccord 3B proposé — à attribuer et revoir séparément

| Frontière existante | Réemploi et travail restant en 3B |
| --- | --- |
| [Workflow HA](../.github/workflows/hoben-ha-manual.yml), [parent](../scripts/run_campaign.py), [worker hôte](../scripts/campaign_worker.py) | Route manuelle gardée existante ; sélection nominale à définir explicitement, aucun nouvel accès dans 3A. Préserver admission/provenance, mutex, secrets, permissions et arrêts. |
| [Superviseur / SourceBundle](../scripts/ha_session_supervisor.py) | Bundle en lecture seule, Docker/cgroup mémoire/PID, racine readonly, logs désactivés, deadline absolue armée avant démarrage. Aucun ajout à la liste de fichiers en 3A. |
| [Gardien PID 1](../scripts/ha_session_guard.py), [worker HA](../scripts/ha_campaign_worker.py) | Identité par pipe borné, UID non privilégié et sans capacités, rapport borné par pipe, arrêt/kill/reaping indépendants. Conserver ces frontières et vérifier le budget de démarrage/HA-stop/supervision autour des 320 s nominaux ; ne pas redémarrer le budget à l'initiale. |
| [Création HA](../scripts/ha_session_live_worker.py) | Instance privée/temporaire et propriétaire client/coordinator existants. Le chemin historique n'active pas le push : futur adaptateur nominal distinct requis, sans modifier les scénarios historiques ni importer le harnais `ha_tests`. |
| Propriétaires `HobenClient` / lifecycle / session V4 | Une session push, initiale corrélée et appliquée, taps locaux génération/séquence/application, aucun refresh après initiale. Vérifier fermeture session/transport/tâches et shutdown HA ; un retour de close seul ne suffit pas. |
| [Preuves de campagne](../scripts/ha_campaign_evidence.py), [contrat parent](../scripts/campaign_runtime_contract.py), [validation Node](../.github/scripts/campaign-report.cjs) | Le format offline actuel n'est pas accepté comme rapport manuel. Prévoir projection fermée, validation indépendante, résultats/arrêts et plafonds concordants ; ne pas convertir artificiellement `boundary_proven` en preuve d'isolement. |

Découpage minimal proposé au MANAGER : (1) adaptateur nominal dédié dans le worker
isolé avec les vrais propriétaires, horloge monotone et fermeture, testé seulement
sur transports synthétiques ; (2) projection et validation Python/Node du rapport,
attestations du gardien/superviseur et budgets cohérents ; (3) raccord unique au
catalogue/workflow gardé et tests des refus/annulations/NOT RUN de bout en bout.
Ces éléments doivent être cohérents avant activation de la route. Les verrous
d'intégrité existants devront être vérifiés sur les octets exacts ; toute mise à
jour d'empreinte devra relever du périmètre autorisé, jamais d'un contournement.
3B est un travail distinct, non commencé ni attribué ici. Aucune cadence serveur,
négociation TLS ou libération de socket réelle n'est démontrée par 3A. La demande
d'essai au propriétaire attend toute l'étape 3 prête et revue ; aucun essai réel
ou dispatch/rerun n'est lancé par DEV.

## 3B1 — adaptateur nominal isolé, toujours inaccessible aux entrées actives

[IsolatedPushAdapter](../scripts/ha_push_nominal_adapter.py) reçoit un vrai
`HobenDataUpdateCoordinator` neuf et son vrai `HobenClient` push neuf. Il ne crée
ni instance HA, ni client/identité. L'interface est
`IsolatedPushAdapter(coordinator, absolute_end=..., clock=..., sleep=...)`, puis
`await adapter.collect()` une seule fois. `absolute_end` est obligatoire, en
secondes dans le même domaine monotone que `clock` ; les défauts sont
`time.monotonic` et `asyncio.sleep`. Les tests injectent les deux avec des streams
synthétiques, jamais une installation HA. Une deadline inutilisable ou une
fabrique de transport déjà instrumentée rend `NOT RUN`, sans exécution ni
cleanup inventés. Des arguments/propriétaires non conformes sont refusés.

Le tap temporaire de fabrique est limité au processus isolé, comme les autres
observateurs de campagne existants. Il lie les objets lifecycle/session/transport
avant leur ouverture, refuse tout second transport, et retourne exactement le
transport TLS vérifié existant, sans second parseur ni reconnexion. Les écritures
sont limitées à l'ouverture initiale, la requête V4 initiale fixe et les Pong ;
toute autre transmission est refusée avant délégation et invalide la preuve.
Les compteurs portent sur ces opérations tentées ; l'application initiale
corrélée atteste la lecture réussie. Le chemin TLS est celui des CA système,
contrôle de nom et SNI `myhoben.fr:465`, testé sur ses options réelles au-dessus
des streams synthétiques ; aucune négociation réelle n'est revendiquée.

Les taps client/coordinator réutilisent 3A et vérifient les identités raw/state,
le snapshot du client et le même propriétaire actif, génération/lecture 1.
Un refresh externe servi par cache ne fabrique ni lecture ni notification.
L'adaptateur n'effectue qu'un refresh initial ; ensuite seules les observations
locales sont échantillonnées. Perte, lecture supplémentaire tentée, application
absente et témoins incohérents ne deviennent jamais une fenêtre saine.

Le plafond de collecte est fixé **avant** l'initiale à `absolute_end - 10 s`.
Après l'initiale, la fin utile est le minimum de ce plafond et de `initiale + 300 s`.
Une notification à l'une des deux bornes est exclue. Sans deux notifications
créditées, une fenêtre écourtée par l'échéance absolue donne `FAILURE`, jamais
`INCONCLUSIVE` ; celui-ci exige toujours 300 s saines complètes. Deux notifications
valides appliquées avant la borne permettent toujours l'arrêt nominal précoce.
L'initiale reste strictement avant 10 s pour réussir.
Le nettoyage reçoit au plus 10 s et seulement le temps restant avant la même
échéance absolue ; ni startup ni fermeture ne renouvellent le budget. Un dépassement
du plafond absolu ou de fermeture invalide le résultat. Un réveil légèrement
tardif après 300 s reste inconcluant si la fenêtre est saine et le plafond absolu
respecté ; les notifications à/après la borne utile restent exclues.
Ces bornes asyncio sont coopératives : elles ne
préemptent pas du code bloquant ou une annulation ignorée.

L'arrêt vérifie le client arrêté, le propriétaire de session capturé nettoyé,
ses tâches/opérations libérées, le transport détaché, le retour de fermeture et
le stream capturé en fermeture, sans perte ni deuxième tentative. Les taps sont
restaurés sur succès/erreur/annulation. Cette preuve locale ne remplace pas la
libération physique/kill/reaping attestés indépendamment par le gardien. Un
deadline déjà dépassé peut laisser le cleanup non prouvé : aucun succès n'en
est déduit, l'enveloppe externe reste nécessaire.

Même avec l'horloge native, le résultat reste le schéma offline existant,
`boundary_proven=false`, sans identité, payload ou exception libre. Les validateurs
manuels Python/Node existants refusent son insertion dans une enveloppe manuelle,
y compris si les flags live/isolement sont forgés. Aucun module actif ne charge
le noyau ou l'adaptateur ; les trois variantes de `SourceBundle` les excluent.
Le test structurel 3A suit désormais cette paire inactive et contrôle l'absence
d'importeur actif des **deux**, sans changer de gate ou de liste de bundle.

Interface restante pour **3B2**, non commencée ici : attacher l'échéance à celle
réellement armée par le superviseur, réserver aussi l'arrêt de l'instance HA et
le kill/reaping, attester confinement effectif, provenance/permissions et canal
d'identité privé, puis définir les projections et validations Python/Node
indépendantes. Aucun booléen offline ne peut remplacer ces attestations.
**3B3** raccordera séparément la route manuelle gardée et ses tests de bout en bout
hors ligne, après revue. Aucun worker, bundle, catalogue, workflow, protection,
scénario historique ou runtime du plugin n'est modifié par 3B1. Aucun essai réel.

## 3B2 — contrat conditionnel passif, sans producteur raccordé

[Python](../scripts/ha_push_manual_report.py) et
[Node](../.github/scripts/ha-push-manual-report.cjs) implémentent séparément
`build(claim, sources)`, `validate(report, sources)`, `encode(report, sources)` et
`parse(report_text, sources_text)`. Aucun I/O, accès GitHub, lecture d'environnement,
CLI, admission ou import par une route active. `sources` contient trois entrées
**indépendantes du candidat** : `native`, `supervisor`, `guardian`. Les données du
rapport/enfant ne doivent jamais être utilisées pour fabriquer ce second argument.
Ces fonctions vérifient la forme et la concordance conditionnelle ; elles
**n'authentifient pas l'origine de sources JSON** et ne constituent pas un gate.
Un verdict golden `SUCCESS` ne prouve aucune exécution ou autorisation réelle.

Le rapport conserve `execution=passive` ; sa preuve locale garde
`execution=offline`, `boundary_proven=false`, sans la renommer « live ».
Le contexte public est limité au dépôt/acteur/ref attendus et aux SHA/run GitHub.
Aucun identifiant Hoben, conteneur/PID, URL de session, valeur domestique, payload,
chemin privé ou erreur libre. JSON canonique trié, sans clés dupliquées, nombres
entiers sûrs uniquement ; rapport et sources ≤16 Kio chacun, claim et reçu privé
≤8 Kio, au plus 64 notifications. Clés/valeurs supplémentaires ou coercibles refusées.

Le claim fermé contient le résultat logique 3B1 et ses instants monotones : début
adaptateur, initiale (nullable si absente), fin observation, fin cleanup et fin
arrêt HA. Les durées doivent correspondre exactement aux champs locaux bornés ;
on ne reconstruit pas ces instants depuis un compteur tronqué. Le gardien lie les
octets canoniques du claim par SHA-256. Le superviseur lie ceux du reçu fermé
`{schema:1, profile:ha-push-nominal, claim, guardian}`. **Ces empreintes sont des
sommes de contrôle, pas des signatures, une admission ou une nouvelle primitive
de confiance.** Tous les contenus sont validés/expurgés avant cette liaison.

| Source à fournir par son propriétaire en 3B3 | Faits disponibles et lien exigé ; refus actuel |
| --- | --- |
| Contexte natif du workflow protégé / parent `run_campaign.context` | L'acteur/événement/ref/SHA/run sont déjà vérifiés dans la voie courante. Le futur consommateur doit fournir le contexte GitHub réel, le résultat d'admission et du job protégé, SHA de workflow égal au checkout, environnement effectif `hoben-live`, et vérifier la route revue/protections/approbations. Un champ enfant ou le seul nom d'environnement n'atteste rien. Aucun fournisseur natif n'est connecté ici : absent → NOT RUN avant exécution, refus si un candidat prétend avoir exécuté. |
| Superviseur `verified_config`, propriétaire de `SourceBundle`, Engine Docker | Projection de l'inspection effective, image construite attendue, source SHA liée au contexte, mounts correspondant au bundle réellement possédé, configuration/cgroup/UID namespace, timer armé avant démarrage, puis arrêt avec PID nul et suppression attestée. Les chemins privés restent hors rapport. Ne jamais déduire cette projection d'un JSON enfant ou d'un simple succès de close. L'horloge fournit l'armement et la deadline originaux ; aucune nouvelle origine à l'initiale. |
| Gardien PID 1 `metrics`, `Popen`, `identity_pipe`, selectors/wait | Cgroup effectif et événements OOM/PID, lancement fixé/non privilégié, FD d'identité borné/fermé, octets du rapport, retour/attente du vrai processus. Le contrôle UID/GID/CapEff/NoNewPrivs devra provenir du gardien et de `/proc` du processus possédé, pas de son auto-déclaration. Cette projection supplémentaire n'est pas produite par le gardien courant ; absence → refus. Le gardien ne prétend pas prouver seul les descendants échappés : PID namespace arrêté/supprimé reste une preuve du superviseur. |
| Worker HA privé / adaptateur 3B1 | Source exacte revue et chargée depuis le bundle vérifié, instance HA neuve dans tmpfs privé, horloge native commune, timestamps explicites et publication après arrêt HA. L'adaptateur courant n'exporte pas tous ces instants : ils devront être capturés explicitement, jamais inférés de `startup_ms/elapsed_ms` tronqués. Le profil réservé `/source/scripts/ha_push_nominal_worker.py` n'existe pas dans cette tranche ; son nom seul n'est pas une preuve de code/isolement. Sans ce producteur et les observations externes, pas de résultat manuel admis. |

Le profil de configuration fermé reprend les contraintes effectives de la voie
isolée existante : mémoire 1 Gio, pas de swap, 128 PID, rootfs et source readonly,
namespace privé, privilèges/capacités réduits, logs désactivés, environnement vide
au niveau conteneur, tmpfs 32 Mio et identité uniquement par pipe. Le profil de
worker réservé attend le Python du runtime épinglé, des argv fixes et seulement
les noms des FD/deadline/PATH autorisés, jamais leurs identifiants ou contenus.
Le mode/rôle déclaré ne remplace aucune inspection, provenance de code ou source
indépendante. Aucun profil n'est ajouté au gardien ou au catalogue courant.

`budget(arm_ms, deadline_ms)` utilise des instants absolus en millisecondes dans
le même domaine monotone, pas `now + durée`. Plafond de processus existant 360 s,
éventuellement réduit par son parent, jamais augmenté. Fin worker/arrêt HA à
`deadline −20 s` (réserve gardien existante), fin adaptateur à `deadline −30 s`,
fin de collecte à `deadline −40 s`. Les 10 s d'arrêt HA sont un plafond de conception
passif à raccorder, pas une durée mesurée ; elles s'ajoutent aux 10 s de cleanup
3B1 et aux 20 s de terminaison/reaping. Cleanup et arrêt HA doivent aussi respecter
leur plafond relatif de 10 s, sans renouveler la borne absolue. Les timestamps de
lancement/réception/sortie et d'arrêt/suppression doivent être ordonnés et liés au
même armement/contexte ; reçu d'une autre exécution ou budget réarmé → refus.
Les reçus du gardien/superviseur lient seulement SHA/run/tentative, connus avant
le lancement. Les résultats des jobs restent dans la source native finale ; ils
ne sont pas demandés à un reçu produit avant la fin du job. Le domaine monotone
commun doit être établi par les producteurs ; une origine inconnue n'autorise
aucun décalage ou réarmement artificiel.

Sans admission/exécution admissible : `NOT RUN`, sans faits positifs fabriqués.
Après démarrage, un producteur/attestation obligatoire absent ou incohérent est
refusé. Un défaut mesuré produit `FAILURE`, même si le résultat local prétend
SUCCESS ; aucun drapeau ne le promeut. `INCONCLUSIVE` exige la vraie fenêtre locale
saine complète et toutes les fermetures/attentes/suppressions dans les budgets.
`SUCCESS` exige les deux applications locales et toutes les preuves concordantes
fournies indépendamment. Les anciens validateurs manuels refusent ce format,
y compris si `execution` est forgé en live.

3B3 devra raccorder ces producteurs et leurs canaux propriétaires, figer/vérifier
le code et la route native, exporter les faits réellement disponibles, puis
tester les refus/arrêts de bout en bout. Si un fait reste indisponible, refuser
sans fabriquer d'attestation ni modifier de protection pour continuer. Les
modules et le profil restent absents des bundles/entrées actuels ; aucun nouveau
worker, all, workflow, permission ou comportement du plugin n'est activé ici.
Essai réel : NOT RUN. 3B3 n'est ni commencé ni attribué par DEV.
