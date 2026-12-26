#!/usr/bin/env bash
# Etape 5b - WordCount fourni par Hadoop (TP01), puis tri par frequence.
set -euo pipefail
cd "$(dirname "$0")"
DONNEES=${EFM_DONNEES:-$(cd ../.. && pwd)/donnees}
R=$DONNEES/resultats
HDFS=/user/$USER/efm_navettes
JAR=$(find "$HADOOP_HOME/share/hadoop/mapreduce" -maxdepth 1 -name 'hadoop-mapreduce-examples-*.jar' -print -quit)

python3 preparer.py
hdfs dfs -mkdir -p "$HDFS/wordcount" "$HDFS/resultats"
hdfs dfs -put -f "$DONNEES/nettoye/mots.txt" "$HDFS/wordcount/mots.txt"
hdfs dfs -rm -r -f -skipTrash "$HDFS/resultats/wordcount"
hadoop jar "$JAR" wordcount "$HDFS/wordcount/mots.txt" "$HDFS/resultats/wordcount" 2>&1 | tee "$R/log_wordcount.txt"

hdfs dfs -cat "$HDFS/resultats/wordcount/part-*" > "$R/wordcount_non_trie.tsv"
LC_ALL=C sort -t$'\t' -k2,2nr -k1,1 "$R/wordcount_non_trie.tsv" > "$R/wordcount_trie.tsv"
echo "Dix mots les plus frequents :"; head -n 10 "$R/wordcount_trie.tsv"
echo "Verification sur la ligne 28 :"
echo "  WordCount : $(awk -F'\t' '$1=="ligne_28"{print $2}' "$R/wordcount_trie.tsv") ; grep : $(grep -c '^ligne_28 ' "$DONNEES/nettoye/mots.txt")"
