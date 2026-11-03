import type { Fragment } from "../types";

/**
 * One vehicle: the cluster, what is due, the service history, and the delete.
 *
 * The history row has a key per combination of the facts it can show rather
 * than a separator glued between them in the screen. The middot is punctuation,
 * which a translator has to be able to change, and a row assembled in code
 * cannot be reordered for a language that dates differently.
 */
export const vehicle: Fragment = {
  "vehicle.title": "Vehicle",

  "vehicle.body.sedan": "Sedan",
  "vehicle.body.hatchback": "Hatchback",
  "vehicle.body.coupe": "Coupe",
  "vehicle.body.wagon": "Wagon",
  "vehicle.body.suv": "SUV",
  "vehicle.body.pickup": "Pickup",
  "vehicle.body.van": "Van",

  "vehicle.odometer": "Odometer",
  "vehicle.odometer.notSet": "Not set",
  "vehicle.lastService": "Last service",
  "vehicle.lastService.none": "None yet",

  "vehicle.due": "Due now",
  "vehicle.history": "History",
  "vehicle.history.empty": "No service logged yet. Log the last thing you had done.",
  "vehicle.recalls.legend": "Safety recalls",
  "vehicle.recalls.found": {"one": "{count} recall covers the {vehicle}", "other": "{count} recalls cover the {vehicle}"},
  "vehicle.recalls.none": "No recalls on NHTSA’s list for the {vehicle}.",
  "vehicle.recalls.parkIt": "Don’t drive it until it’s fixed",
  "vehicle.recalls.risk": "The risk",
  "vehicle.recalls.remedy": "The fix",
  "vehicle.recalls.details": "Details",
  "vehicle.recalls.hide": "Hide",
  "vehicle.recalls.check": "Check your VIN on nhtsa.gov",
  "vehicle.recalls.note": "From NHTSA’s public recall list, for the model year — not your car’s VIN. Only the make, model and year leave this phone.",

  // `{distance}` is formatted and unit-labelled before it gets here.
  "vehicle.over": "{distance} over",
  "vehicle.dueOn": "due {date}",
  "vehicle.dueNow": "due now",
  "vehicle.dueSoon": "due soon",

  "vehicle.badge.overdue": "Overdue",
  "vehicle.badge.soon": "Soon",

  "vehicle.row.dateDistance": "{date} · {distance}",
  "vehicle.row.dateCost": "{date} · {cost}",
  "vehicle.row.dateDistanceCost": "{date} · {distance} · {cost}",
  "vehicle.row.withTread": "{base} · tread {tread}",
  "vehicle.tread.title": "Tire tread",
  "vehicle.tread.replaceSoon": "{depth} left — replace soon",
  "vehicle.tread.replaceNow": "{depth} left — replace now",

  "vehicle.swipe.delete": "Delete",
  "vehicle.serviceDeleted": "Service deleted",
  "vehicle.undo": "Undo",
  "vehicle.logService": "Log a service",

  "vehicle.edit.title": "Edit vehicle",
  "vehicle.look.title": "Paint",
  "vehicle.look.change": "Change paint",
  "vehicle.look.factory": "Factory colours for this model",
  "vehicle.look.bodyHint": "No picture of this model yet. Pick the colour closest to yours.",
  "vehicle.look.swatch": "Colour {index} of {total}",
  /** Under the odometer field on the edit screen, the one write that may lower the reading. */
  "vehicle.edit.odometerHint": "Typed here, the reading replaces what the car has — lower is allowed. Leave it blank to keep it.",
  "vehicle.deleteVehicle": "Delete vehicle",
  "vehicle.delete.title": "Delete {name}?",
  "vehicle.delete.body":
    "It leaves your garage along with its service history. Records already exported stay in that file.",
  "vehicle.delete.cancel": "Cancel",
  "vehicle.delete.confirm": "Delete",
};
