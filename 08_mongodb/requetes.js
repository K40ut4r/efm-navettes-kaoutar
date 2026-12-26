// Etape 8c - Index, requetes et controles (mongosh).
const fs = require("fs");
const c = db.creneaux;
const titre = (t) => print("\n=== " + t);

titre("Un document : un creneau, c'est-a-dire une ligne et une heure de depart");
printjson(c.findOne({ _id: "28_17" }));
print("Types : _id " + typeof c.findOne()._id + ", heure " + c.aggregate([{ $limit: 1 }, { $project: { t: { $type: "$heure" } } }]).next().t);

titre("F4 : autant de documents que de lignes dans la sortie Hadoop");
const tsv = fs.readFileSync(process.env.EFM_RESULTATS + "/resultat_retards.tsv", "utf8").trim().split("\n");
print("documents = " + c.countDocuments({}) + " ; lignes Hadoop = " + tsv.length);

titre("Valeur importee comparee a la sortie Hadoop (28|17)");
const h = tsv.find((l) => l.startsWith("28|17\t")).split("\t");
const d = c.findOne({ _id: "28_17" });
print("Hadoop " + h[1] + " trajets, " + h[2] + " retards ; MongoDB " + d.nb_trajets + " trajets, " + d.nb_retards + " retards : " +
  (Number(h[1]) === d.nb_trajets && Number(h[2]) === d.nb_retards ? "IDENTIQUE" : "DIFFERENT"));

titre("F5 : creneaux de la ligne 28 tries par heure, avant et apres l'index");
const plan = () => {
  const e = c.find({ ligne_id: "28" }).sort({ heure: 1 }).explain("executionStats");
  const etapes = []; let s = e.queryPlanner.winningPlan;
  while (s) { etapes.push(s.stage); s = s.inputStage; }
  return etapes.join(" <- ") + " ; documents examines = " + e.executionStats.totalDocsExamined + " ; renvoyes = " + e.executionStats.nReturned;
};
print("avant : " + plan());
print("index : " + c.createIndex({ ligne_id: 1, heure: 1 }));
print("apres : " + plan());

titre("Requete principale : les creneaux de la ligne 28");
c.find({ ligne_id: "28" }, { _id: 0, heure: 1, nb_trajets: 1, nb_retards: 1, taux_retard: 1 }).sort({ heure: 1 }).forEach((x) => print(JSON.stringify(x)));

titre("Dix taux de retard les plus eleves (30 trajets au moins, toutes les heures)");
c.find({ nb_trajets: { $gte: 30 } }, { nb_trajets: 1, nb_retards: 1, taux_retard: 1 }).sort({ taux_retard: -1 }).limit(10).forEach((x) => print(JSON.stringify(x)));

titre("Dix creneaux avec le plus de retards (5 h a 23 h, 30 trajets au moins)");
c.find({ nb_trajets: { $gte: 30 }, heure: { $gte: 5, $lte: 23 } }, { nb_trajets: 1, nb_retards: 1, taux_retard: 1 }).sort({ nb_retards: -1 }).limit(10).forEach((x) => print(JSON.stringify(x)));

titre("Agregation : heures de pointe du soir (16 h a 18 h), cinq lignes les plus touchees");
c.aggregate([
  { $match: { heure: { $gte: 16, $lte: 18 } } },
  { $group: { _id: "$ligne_id", trajets: { $sum: "$nb_trajets" }, retards: { $sum: "$nb_retards" } } },
  { $addFields: { taux: { $round: [{ $divide: ["$retards", "$trajets"] }, 4] } } },
  { $sort: { retards: -1 } }, { $limit: 5 },
]).forEach((x) => print(JSON.stringify(x)));
