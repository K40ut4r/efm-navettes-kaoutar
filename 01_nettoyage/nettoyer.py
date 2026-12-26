"""Etape 1b - Nettoyer les passages bruts. Le fichier brut n'est jamais modifie.

Chaque ligne supprimee est comptee sous un seul motif : le premier rencontre.
"""
import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from commun.config import CSV_BRUT, PASSAGES, RESULTATS

RETARD_MIN, RETARD_MAX = -30, 120  # minutes ; le plus long trajet prevu dure 98 minutes
CLE = ["service_date", "half_trip_id"]
COLONNES = ["service_date", "route_id", "direction_id", "half_trip_id", "stop_id", "time_point_order",
            "point_type", "standard_type", "scheduled", "actual"]


def nettoyer(brut):
    df = brut.copy()
    motifs = {}

    def retirer(masque, motif):
        nonlocal df
        motifs[motif] = int(masque.sum())
        df = df[~masque]

    retirer(df.duplicated(), "Doublon exact")
    retirer(df["half_trip_id"].isna(), "Identifiant de trajet manquant")
    retirer(df.duplicated(CLE + ["time_point_order"]), "Même trajet et même point répétés")

    prevu = pd.to_datetime(df["scheduled"], format="ISO8601", utc=True, errors="coerce")
    retirer(prevu.isna(), "Heure prévue absente ou illisible")

    # Correction : quelques trajets portent deux points "Startpoint" ou "Endpoint".
    # Le depart est le point 1 et l'arrivee le dernier point : on aligne l'etiquette sur l'ordre.
    df = df.assign(ordre=df["time_point_order"].astype(int), trajet=df.groupby(CLE, sort=False).ngroup())
    dernier = df.groupby("trajet")["ordre"].transform("max")
    etiquette = pd.Series("Midpoint", index=df.index).mask(df["ordre"].eq(1), "Startpoint").mask(df["ordre"].eq(dernier), "Endpoint")
    corrigees = int(etiquette.ne(df["point_type"]).sum())
    df["point_type"] = etiquette

    df["t_prevu"] = pd.to_datetime(df["scheduled"], format="ISO8601", utc=True)
    df["t_reel"] = pd.to_datetime(df["actual"], format="ISO8601", utc=True, errors="coerce")
    df["retard"] = (df["t_reel"] - df["t_prevu"]).dt.total_seconds() / 60
    type_point = lambda t: df["point_type"].eq(t)

    def retirer_trajets(masque, motif):
        """Supprime toutes les lignes des trajets dont une ligne verifie le masque."""
        retirer(df["trajet"].isin(df.loc[masque, "trajet"]), motif)

    retirer_trajets(type_point("Endpoint") & df["t_reel"].isna(), "Trajet sans heure réelle d'arrivée")
    hors = df["retard"].notna() & ~df["retard"].between(RETARD_MIN, RETARD_MAX)
    retirer_trajets(~type_point("Midpoint") & hors, "Trajet au retard aberrant (< -30 ou > 120 min)")
    depart = df[type_point("Startpoint")].set_index("trajet")["t_reel"]
    avant_depart = df["t_reel"] <= df["trajet"].map(depart)
    retirer_trajets(type_point("Endpoint") & avant_depart, "Trajet arrivé avant d'être parti")

    # Un point de depart sans heure reelle est garde : son heure prevue donne l'heure du creneau.
    retirer(type_point("Midpoint") & df["t_reel"].isna(), "Point intermédiaire sans heure réelle")
    retirer(type_point("Midpoint") & ~df["retard"].between(RETARD_MIN, RETARD_MAX), "Point intermédiaire au retard aberrant")
    return df, motifs, corrigees


if __name__ == "__main__":
    brut = pd.read_csv(CSV_BRUT, dtype=str)
    net, motifs, corrigees = nettoyer(brut)
    net[COLONNES].to_csv(PASSAGES, index=False, lineterminator="\n")

    # Part d'arrivees non mesurees selon l'heure de depart prevue
    b = brut.dropna(subset=["half_trip_id"]).assign(ordre=lambda x: x["time_point_order"].astype(int)).sort_values("ordre")
    g = b.groupby(CLE)
    trajets = pd.DataFrame({"heure": g["scheduled"].first().str[11:13].astype(int), "manque": g.tail(1).set_index(CLE)["actual"].isna()})
    par_heure = trajets.groupby("heure")["manque"].mean().round(4)

    rapport = {
        "fichier_brut": CSV_BRUT.name,
        "periode": [brut["service_date"].min(), brut["service_date"].max()],
        "lignes_avant": len(brut), "lignes_apres": len(net),
        "trajets_avant": len(trajets), "trajets_apres": int(net.groupby(CLE).ngroups),
        "etiquettes_corrigees": corrigees,
        "supprimees_par_motif": motifs,
        "manquants_avant": {c: int(v) for c, v in brut[COLONNES].isna().sum().items()},
        "manquants_apres": {c: int(v) for c, v in net[COLONNES].isna().sum().items()},
        "part_arrivees_manquantes_par_heure": {int(h): float(v) for h, v in par_heure.items()},
    }
    assert rapport["lignes_avant"] - sum(motifs.values()) == rapport["lignes_apres"]
    (RESULTATS / "rapport_nettoyage.json").write_text(json.dumps(rapport, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"Lignes avant : {len(brut):,}")
    for motif, n in motifs.items():
        print(f"  - {motif:<50} {n:>9,}")
    print(f"Etiquettes point_type corrigees : {corrigees}")
    print(f"Lignes apres : {len(net):,}")
    print(f"Trajets : {rapport['trajets_avant']:,} -> {rapport['trajets_apres']:,}")
