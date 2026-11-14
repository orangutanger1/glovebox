import type { Fragment } from "../types";

/** Quebec French over fr: diesel (not gazole), autoroute, pneu à plat, entretien. */
export const warningsFrCA: Fragment = {
  "warnings.symbol.fuel_water.name": "Eau dans le carburant",
  "warnings.symbol.fuel_water.meaning": "De l’eau s’est accumulée dans le filtre à diesel. Continuer peut abîmer l’injection.",
  "warnings.symbol.tpms.action": "Ralentissez et arrêtez-vous dès que possible en sécurité. Contrôlez les pneus et gonflez-les aujourd’hui à la pression de l’étiquette de portière. Un pneu à plat ou abîmé doit d’abord passer au garage.",
  "warnings.symbol.service_wrench.meaning": "Le rappel d’entretien de la voiture : un entretien est dû ou un défaut a été enregistré.",
  "warnings.symbol.dpf.action": "15 à 20 minutes à vitesse régulière sur autoroute suffisent souvent. S’il reste allumé, faites vérifier sous une semaine environ.",
  "warnings.symbol.adblue_def.action": "Refaites le plein d’AdBlue (vendu dans les stations-service) sous une semaine environ, ou faites vérifier le système.",
  "warnings.symbol.high_beam.action": "Passez en feux de croisement face aux autres véhicules.",
  "warnings.symbol.auto_start_stop.name": "Arrêt-démarrage automatique",
};
