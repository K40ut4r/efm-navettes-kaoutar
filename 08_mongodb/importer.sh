#!/usr/bin/env bash
# Etape 8b - Importer les creneaux dans MongoDB, creer l'index, lancer les requetes et les controles.
set -euo pipefail
cd "$(dirname "$0")"
DONNEES=${EFM_DONNEES:-$(cd ../.. && pwd)/donnees}
export EFM_RESULTATS=$DONNEES/resultats
URI=${EFM_MONGO:-mongodb://127.0.0.1:27017}/efm_navettes
{
  python3 tsv_vers_json.py
  mongosh "$URI" --quiet --eval 'db.creneaux.drop()' > /dev/null
  mongoimport --uri "$URI" --collection creneaux --file "$EFM_RESULTATS/creneaux.jsonl" --mode upsert --stopOnError
  if [ -s "$EFM_RESULTATS/modeles.jsonl" ]; then
    mongoimport --uri "$URI" --collection modeles --file "$EFM_RESULTATS/modeles.jsonl" --mode upsert --stopOnError
  fi
  mongosh "$URI" --quiet --file requetes.js
} 2>&1 | tee "$EFM_RESULTATS/mongodb.txt"
