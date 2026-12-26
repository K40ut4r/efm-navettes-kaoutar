# Preuves d'exécution (partie de Kaoutar)

Fichiers produits pendant l'exécution réelle du 26 décembre 2026, sur les données complètes d'avril 2024.

| Critère du cahier des charges | Preuve | Ce qu'elle montre |
|---|---|---|
| F1. Lignes supprimées, par motif | [rapport_nettoyage.json](rapport_nettoyage.json), [avant et après](01_avant_apres.png) | 2 229 612 lignes brutes, 1 942 637 conservées |
| F2. Une ligne par trajet | Contrôle dans [transformer.py](../../02_transformation/transformer.py) | 282 301 trajets, aucun en double |
| F4. Autant de documents que de lignes Hadoop | [mongodb.txt](mongodb.txt) | 2 601 documents pour 2 601 lignes |
| F5. La requête utilise l'index | [mongodb.txt](mongodb.txt) | 2 601 documents examinés sans index, 23 avec |
| Étape 5. WordCount | [journal](log_wordcount.txt), [résultat trié](wordcount_trie.tsv), [graphique](05_wordcount.png) | Job réussi et mots les plus fréquents |
| Étape 7. Blocs et réplication | [hdfs_blocs.txt](hdfs_blocs.txt), [fsck](hdfs_blocs_fsck.png), [fichier dans HDFS](hdfs_fichier.jpg) | 5 blocs de 4 Mio au plus ; deux copies demandées, une seule réelle avec un seul DataNode |
| Jobs YARN | [yarn_jobs.png](yarn_jobs.png) | Les trois jobs terminés avec succès |
| Étape 11. Forêt aléatoire | [Importance des variables](11_foret_importance.png) | Point étudié par Kaoutar |
