# #258 — preuve HA push, exclusivement hors ligne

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
