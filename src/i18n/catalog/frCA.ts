import type { Fragment } from "./types";
import { warningsFrCA } from "./warnings/frCA";

/**
 * Quebec French (fr-CA), an overlay on `fr`: only the keys a Québécois owner
 * would not recognise as their own words. Register stays **vous**, as in `fr`.
 *
 * Three kinds of difference and nothing else.
 *
 * Vocabulary a garage here actually uses: "changement d’huile", never "vidange"
 * (which reads as draining a tank); "odomètre", not "compteur kilométrique";
 * "auto" for the neutral noun and "char" in the lines that are a complaint
 * rather than a label; "transmission", not "boîte de vitesses"; "antigel" for
 * coolant; "chiffrier" for a spreadsheet; "coffre à gants", not "boîte à gants";
 * "remorqueuse", not "dépanneuse"; "estimé", not "devis"; a car that breaks
 * down "brise" here. Snow tires are a schedule, not a season: `intervals.intro`
 * names the twice-a-year pneus d’hiver changeover as one of the intervals worth
 * editing, because that is the tire job every owner in Quebec tracks.
 *
 * Institutions: there is no contrôle technique in Quebec — no province-wide
 * periodic roadworthiness test exists for a private car — so
 * `service.Inspection` is the "inspection mécanique" a garage sells and the app
 * promises no law behind it. `service.Registration` is the yearly SAAQ
 * immatriculation renewal, which is the paperwork that actually recurs; the
 * SAAQ is named because "immatriculation" alone could be read as the one-time
 * plating of a new car.
 *
 * Typography: Canadian French sets no space before "?" (unlike France), so
 * every question the app asks is restated for that space alone.
 */
export const frCA: Fragment = {
  "garage.odometer": "Odomètre",

  "vehicle.odometer": "Odomètre",
  "vehicle.delete.title": "Supprimer {name}?",

  "vehicleForms.new.odometer": "Odomètre actuel ({unit})",
  "vehicleForms.log.odometer": "Odomètre ({unit})",

  "intervals.intro":
    "À quelle fréquence chaque entretien devient dû. Ajustez-les selon votre auto, le manuel, nos hivers (le changement de pneus d’hiver revient deux fois par année) ou l’usage que vous en faites.",

  "settings.units.title": "Passer aux {unit}?",
  "settings.units.body":
    "Chaque lecture d’odomètre et chaque intervalle déjà enregistrés seront convertis de {from} à {to}. Une lecture de 50\u00a0000 {from} devient {example}.",
  "settings.replay.title": "Refaire la présentation?",

  "system.csv.header.odometer": "Odomètre ({unit})",
  "system.vehicle.fallback": "Mon auto",

  // Garage vocabulary, not dictionary vocabulary. "Vidange" is France's word for
  // an oil change and means draining here; brakes and inspections are
  // "inspection" or "vérification" in Canada, never "contrôle".
  "service.Oil Change": "Changement d’huile",
  "service.Tire Rotation": "Rotation des pneus",
  "service.Brake Inspection": "Inspection des freins",
  "service.Coolant Flush": "Changement d’antigel",
  "service.Transmission Fluid": "Liquide de transmission",
  "service.Registration": "Immatriculation SAAQ",
  "service.Inspection": "Inspection mécanique",

  "onboardingA.welcome.headline": "Ne devinez plus la date de votre dernier changement d’huile.",
  "onboardingA.vehicle.title": "Qu’est-ce que vous conduisez?",
  "onboardingA.odometer.title.mi": "Combien de milles à l’odomètre?",
  "onboardingA.odometer.title.km": "Combien de kilomètres à l’odomètre?",
  "onboardingA.odometer.field": "Odomètre ({unit})",
  "onboardingA.drive.title": "Combien roulez-vous?",

  "onboardingB.service.title": "Quel a été votre dernier entretien?",
  // "votre" keeps the sentence out of the service name's gender, which the chip
  // labels do not agree with.
  "onboardingB.service.when": "Ça date de quand, votre {service}?",
  "onboardingB.service.whenOther": "Ça date de quand, cet entretien?",
  "onboardingB.tracking.title": "Comment faites-vous le suivi en ce moment?",
  "onboardingB.tracking.receipts": "Factures dans le char",
  "onboardingB.tracking.spreadsheet": "Un chiffrier",
  "onboardingB.worry.title": "Qu’est-ce que vous voulez éviter?",

  "pain.vehicleFallback": "auto",

  "evidence.price.answer":
    "Un abonnement, rien d'autre à acheter. Toutes les autos, tous les relevés.",

  // "voiture" is the base French word; Québec says "auto", and the paywall
  // headline is where the noun is spoken aloud.
  "offer.paywall.title": "Ne manquez plus jamais un entretien.",
  // The glovebox, in this market's words.
  "documents.kind.registration": "Certificat d'immatriculation",
  "documents.kind.inspection": "Inspection mécanique",
  "documents.empty": "Assurance, immatriculation et plus, avec un rappel avant l'échéance.",

  // explain
  "explain.Registration.what": "Le renouvellement annuel de l’immatriculation à la SAAQ, qui comprend l’assurance publique.",
  "explain.Registration.why": "Rouler avec une immatriculation non payée peut coûter une amende et le remorquage du véhicule.",
  "explain.Registration.diy": "Se paie en ligne sur SAAQclic en quelques minutes. Rangez la preuve dans la boîte à gants de l’app.",
  "explain.Inspection.what": "L’inspection mécanique de la SAAQ, exigée pour certains véhicules, par exemple d’occasion venant de l’extérieur du Québec.",
  "explain.Inspection.why": "Sans inspection quand elle est exigée, vous ne pouvez pas immatriculer ni transférer le véhicule.",
  "explain.Inspection.diy": "Dans un centre mandataire de la SAAQ. Faites réparer les voyants allumés avant.",
  ...warningsFrCA,
  "whatsnew.warnings.title": "Lire un voyant du tableau de bord",
  "whatsnew.warnings.body": "Ouvrez votre auto et prenez en photo un voyant allumé pour savoir ce qu’il signifie et quand passer au garage. Reconnaît 40 symboles, du voyant moteur à l’ABS. La photo est lue sur votre iPhone et y reste.",
  "whatsnew.warningsTodo.title": "Garder un œil sur un voyant",
  "whatsnew.warningsTodo.body": "Ajoutez-le à la liste de votre auto, ou recevez un rappel pour le faire vérifier.",
};
