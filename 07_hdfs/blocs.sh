#!/usr/bin/env bash
# Etape 7 - Deposer les trajets nettoyes avec des blocs de 4 Mio et 2 repliques demandees (TP03).
set -euo pipefail
cd "$(dirname "$0")"
DONNEES=${EFM_DONNEES:-$(cd ../.. && pwd)/donnees}
SRC=$DONNEES/nettoye/trajets_clean.csv
DOSSIER=/user/$USER/efm_navettes/nettoye
F=$DOSSIER/trajets_clean.csv
{
  set -x
  hdfs dfs -mkdir -p "$DOSSIER"
  hdfs dfs -D dfs.blocksize=4194304 -D dfs.replication=2 -put -f "$SRC" "$F"
  hdfs dfs -ls "$DOSSIER"
  hdfs dfs -stat '%n | taille=%b | bloc=%o | replication demandee=%r' "$F"
  python3 -c "import math,os; n=os.path.getsize('$SRC'); print('Blocs attendus :', math.ceil(n/4194304), '; dernier bloc :', n % 4194304)"
  hdfs fsck "$F" -files -blocks -locations
  hdfs dfsadmin -report | grep -E 'Live datanodes|^Name'
  rm -f /tmp/efm_copie.csv; hdfs dfs -get "$F" /tmp/efm_copie.csv; cmp "$SRC" /tmp/efm_copie.csv && echo "Copie identique octet par octet"
} 2>&1 | tee "$DONNEES/resultats/hdfs_blocs.txt"
