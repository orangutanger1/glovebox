import type { Fragment } from "../types";

/**
 * The warning-light reader: capture, result cards, the symbol picker, the vehicle-screen entry and open items,
 * reminders.
 *
 * Symbol copy (`warnings.symbol.<id>.*`) is written from the owner's-manual pages listed per symbol in
 * ml/warning-lights/classes.yaml; where makes disagree, the more urgent reading wins. Rules: say how soon to see
 * a mechanic, never that the car is fine or safe to drive; stop-level actions start by getting off the road and
 * say "today"; soon-level say "within about a week". Symbols whose level depends on an answer (check engine
 * flashing; a colour that decides) carry one action per level.
 */
export const warnings: Fragment = {
  // entry on the vehicle screen
  "warnings.entry.title": "Dashboard light?",
  "warnings.entry.body": "Photograph it and see what it means and how soon to get it checked.",
  "warnings.open.legend": "Dashboard lights",

  // capture
  "warnings.capture.title": "Dashboard light",
  "warnings.capture.tip": "Ignition on, lights showing, hold steady.",
  "warnings.capture.take": "Take a photo",
  "warnings.capture.choose": "Choose a photo",
  "warnings.capture.pick": "Pick from a list",
  "warnings.capture.reading": "Reading the dashboard…",
  "warnings.capture.private": "The photo is read on this iPhone and stays here.",
  "warnings.capture.failed": "Couldn't read that photo. Try another, or pick the symbol from the list.",

  // result
  "warnings.result.found": { one: "One light found", other: "{count} lights found" },
  "warnings.result.unsure": "Didn't recognise that one",
  "warnings.result.unsureBody": "Tap the symbol that matches what's lit on your dashboard.",
  "warnings.result.missing": "Another light isn't listed? Pick it from the list.",
  "warnings.result.done": "Done",
  "warnings.result.addTodo": "Add to To-do",
  "warnings.result.remind": "Remind me",
  "warnings.result.remove": "Remove",

  // picker
  "warnings.pick.title": "Which symbol is lit?",
  "warnings.pick.none": "Not here? Check the owner's manual for your car, or ask a mechanic.",

  // severity
  "warnings.severity.stop": "Get it seen today",
  "warnings.severity.soon": "Within about a week",
  "warnings.severity.info": "Just a status light",

  // questions
  "warnings.flashing.question": "Is it flashing?",
  "warnings.flashing.yes": "Yes",
  "warnings.flashing.no": "No, steady",
  "warnings.flashing.unsure": "Not sure",
  "warnings.colour.question": "What colour is it?",
  "warnings.colour.red": "Red",
  "warnings.colour.amber": "Yellow or amber",
  "warnings.colour.other": "Green, blue or white",
  "warnings.verify.hint": "Check the symbol matches the light in your photo, then tap its colour.",
  "warnings.verify.alts": "Or is it one of these?",
  "warnings.verify.none": "None of these",
  "warnings.verify.unmatched": "No light we know looks like this in that colour. Pick it from the list, or check the owner's manual.",
  "warnings.small.title": "Photo too small to read",
  "warnings.small.body": "The lights in this photo are only a few pixels across. Take a photo closer to the dashboard, or pick the symbol from the list.",

  // open items
  "warnings.item.found": "Found {date}",
  "warnings.item.due": "Get it checked by {date}",
  "warnings.item.fixed": "Mark fixed",
  "warnings.item.resolveAsk": "Is the {symbol} light fixed too?",
  "warnings.item.resolveYes": "Yes, mark it fixed",
  "warnings.item.resolveNo": "Not yet",

  // reminders
  "warnings.notify.title": "{vehicle}: {symbol}",
  "warnings.notify.stop": "Still lit? This one needs a mechanic today.",
  "warnings.notify.soon": "Time to get this light checked.",
  "warnings.credits.legend": "About",
  "warnings.credits.row": "Image and data credits",
  "warnings.credits.title": "Credits",
  "warnings.credits.body": "The dashboard-light reader learned from, and draws, these freely licensed works. Thank you to their authors.",

  // symbols ------------------------------------------------------------------
  "warnings.symbol.oil_pressure.name": "Oil pressure",
  "warnings.symbol.oil_pressure.meaning": "The engine isn't getting enough oil pressure. Running it like this can wreck the engine in minutes.",
  "warnings.symbol.oil_pressure.action": "Pull over when it's safe and switch the engine off. Check the oil level, and see a mechanic today.",

  "warnings.symbol.coolant_temp.name": "Engine temperature",
  "warnings.symbol.coolant_temp.meaning": "The engine is overheating.",
  "warnings.symbol.coolant_temp.action": "Pull over when it's safe and switch the engine off. Don't open the coolant cap while it's hot. See a mechanic today.",

  "warnings.symbol.brake_system.name": "Brake system",
  "warnings.symbol.brake_system.meaning": "In red: the parking brake is on, the brake fluid is low, or there's a fault in the brakes. In amber, on some cars: a brake system fault to have looked at.",
  "warnings.symbol.brake_system.action.stop": "Check the parking brake is fully off. If the light stays on, pull over when it's safe and see a mechanic today.",
  "warnings.symbol.brake_system.action.soon": "Have the brakes checked within about a week, sooner if the pedal feels different.",

  "warnings.symbol.charging.name": "Battery / charging",
  "warnings.symbol.charging.meaning": "The battery isn't being charged. The car runs on what's left in the battery and can stop without warning.",
  "warnings.symbol.charging.action": "Switch off what you don't need (heater fan, seat heaters, radio), head somewhere you can stop, and see a mechanic today.",

  "warnings.symbol.power_steering.name": "Power steering",
  "warnings.symbol.power_steering.meaning": "The power steering has a fault. Steering can get much heavier.",
  "warnings.symbol.power_steering.action.stop": "Pull over when it's safe. The steering may be very heavy. See a mechanic today.",
  "warnings.symbol.power_steering.action.soon": "Have it checked within about a week, sooner if steering feels heavier.",

  "warnings.symbol.master_warning.name": "General warning",
  "warnings.symbol.master_warning.meaning": "The car has a message for you. Another light or a message on the display says what it is.",
  "warnings.symbol.master_warning.action.stop": "Read the message on the instrument display. In red, pull over when it's safe and see a mechanic today.",
  "warnings.symbol.master_warning.action.soon": "Read the message on the instrument display, and have it checked within about a week.",

  "warnings.symbol.fuel_water.name": "Water in fuel",
  "warnings.symbol.fuel_water.meaning": "Water has collected in the diesel fuel filter. Driving on can damage the fuel system.",
  "warnings.symbol.fuel_water.action": "Stop driving when it's safe and have the fuel filter drained today.",

  "warnings.symbol.tpms.name": "Tire pressure",
  "warnings.symbol.tpms.meaning": "One or more tires is low on air, or the tire pressure system has a fault.",
  "warnings.symbol.tpms.action": "Slow down and stop when it's safe. Check the tires and pump them to the pressure on the driver's door sticker today. A flat or damaged tire needs a mechanic first.",

  "warnings.symbol.check_engine.name": "Check engine",
  "warnings.symbol.check_engine.meaning": "The engine computer has found a fault, often in the emissions system. Flashing means the engine is misfiring now.",
  "warnings.symbol.check_engine.action.stop": "Flashing: ease off, pull over when it's safe, and see a mechanic today. Misfiring can damage the catalytic converter.",
  "warnings.symbol.check_engine.action.soon": "Steady: have it checked within about a week. Any auto parts store can read the code for free.",

  "warnings.symbol.abs.name": "ABS",
  "warnings.symbol.abs.meaning": "The anti-lock brakes are off because of a fault. Normal braking still works, but wheels can lock in a hard stop.",
  "warnings.symbol.abs.action": "Leave extra room to stop, and have it checked within about a week.",

  "warnings.symbol.airbag.name": "Airbags",
  "warnings.symbol.airbag.meaning": "The airbag or seat belt pre-tensioner system has a fault, so airbags may not deploy in a crash.",
  "warnings.symbol.airbag.action": "Have it checked within about a week.",

  "warnings.symbol.traction_fault.name": "Stability control",
  "warnings.symbol.traction_fault.meaning": "Flashing briefly: the system is working to stop a wheel spinning. Staying on: it has a fault and is off.",
  "warnings.symbol.traction_fault.action": "If it stays on, drive gently on wet or icy roads and have it checked within about a week.",

  "warnings.symbol.low_fuel.name": "Low fuel",
  "warnings.symbol.low_fuel.meaning": "The tank is nearly empty.",
  "warnings.symbol.low_fuel.action": "Fill up soon. Running dry can damage the fuel pump.",

  "warnings.symbol.service_wrench.name": "Service due",
  "warnings.symbol.service_wrench.meaning": "The car's own service reminder: scheduled maintenance is due, or a fault was logged.",
  "warnings.symbol.service_wrench.action": "Book a service within about a week.",

  "warnings.symbol.glow_plug.name": "Glow plugs",
  "warnings.symbol.glow_plug.meaning": "On a diesel: the engine is pre-heating. Lit for a few seconds at start-up is normal. Flashing or staying on while driving is a fault.",
  "warnings.symbol.glow_plug.action": "If it flashes or stays on, have it checked within about a week.",

  "warnings.symbol.dpf.name": "Diesel particulate filter",
  "warnings.symbol.dpf.meaning": "The soot filter in the exhaust is getting blocked.",
  "warnings.symbol.dpf.action": "A steady drive at highway speed for 15–20 minutes often clears it. If it stays on, have it checked within about a week.",

  "warnings.symbol.adblue_def.name": "AdBlue / DEF",
  "warnings.symbol.adblue_def.meaning": "The diesel exhaust fluid is low, or its system has a fault. When it runs out, many cars won't restart.",
  "warnings.symbol.adblue_def.action": "Top up the fluid (sold at gas stations) within about a week, or have the system checked.",

  "warnings.symbol.oil_level.name": "Oil level",
  "warnings.symbol.oil_level.meaning": "The engine oil level is low.",
  "warnings.symbol.oil_level.action": "Check the dipstick and top up with the oil your manual names. Have it checked within about a week if it keeps dropping.",

  "warnings.symbol.immobiliser.name": "Key / immobiliser",
  "warnings.symbol.immobiliser.meaning": "The car doesn't recognise the key, or the anti-theft system has a fault. Flashing with the engine off is often just the alarm armed.",
  "warnings.symbol.immobiliser.action": "Try the spare key. If it stays on with the engine running, have it checked within about a week.",

  "warnings.symbol.forward_collision_off.name": "Collision braking off",
  "warnings.symbol.forward_collision_off.meaning": "Automatic emergency braking is switched off or not working, often because the sensor is dirty or blocked.",
  "warnings.symbol.forward_collision_off.action": "Clean the windshield in front of the camera and the front sensor. If it stays on, have it checked within about a week.",

  "warnings.symbol.parking_brake.name": "Parking brake",
  "warnings.symbol.parking_brake.meaning": "The parking brake is on.",
  "warnings.symbol.parking_brake.action": "Release it before driving. If it stays on with the brake released, have the brakes checked.",

  "warnings.symbol.seat_belt.name": "Seat belt",
  "warnings.symbol.seat_belt.meaning": "Someone isn't buckled up.",
  "warnings.symbol.seat_belt.action": "Fasten every seat belt in use.",

  "warnings.symbol.traction_off.name": "Stability control off",
  "warnings.symbol.traction_off.meaning": "Traction or stability control has been switched off with its button.",
  "warnings.symbol.traction_off.action": "Press the button to turn it back on unless you're stuck in snow or mud.",

  "warnings.symbol.high_beam.name": "High beams",
  "warnings.symbol.high_beam.meaning": "High beams are on.",
  "warnings.symbol.high_beam.action": "Dip them for oncoming traffic.",

  "warnings.symbol.low_beam.name": "Headlights",
  "warnings.symbol.low_beam.meaning": "The headlights are on.",
  "warnings.symbol.low_beam.action": "Nothing to do.",

  "warnings.symbol.auto_high_beam.name": "Automatic high beams",
  "warnings.symbol.auto_high_beam.meaning": "The car will switch high beams on and off by itself.",
  "warnings.symbol.auto_high_beam.action": "Nothing to do.",

  "warnings.symbol.fog_front.name": "Front fog lights",
  "warnings.symbol.fog_front.meaning": "The front fog lights are on.",
  "warnings.symbol.fog_front.action": "Turn them off when the fog clears.",

  "warnings.symbol.fog_rear.name": "Rear fog light",
  "warnings.symbol.fog_rear.meaning": "The rear fog light is on. It's bright enough to dazzle drivers behind.",
  "warnings.symbol.fog_rear.action": "Turn it off when visibility is better.",

  "warnings.symbol.turn_signal.name": "Turn signals",
  "warnings.symbol.turn_signal.meaning": "A turn signal or the hazard lights are on. Flashing faster than usual means a bulb is out.",
  "warnings.symbol.turn_signal.action": "If it flashes fast, replace the bulb.",

  "warnings.symbol.cruise.name": "Cruise control",
  "warnings.symbol.cruise.meaning": "Cruise control is on or set.",
  "warnings.symbol.cruise.action": "Nothing to do.",

  "warnings.symbol.lane_assist.name": "Lane assist",
  "warnings.symbol.lane_assist.meaning": "Lane keeping is on. In amber it's unavailable or has a fault, often a dirty windshield camera.",
  "warnings.symbol.lane_assist.action": "If it's amber and stays on, clean the windshield in front of the camera.",

  "warnings.symbol.eco_mode.name": "Eco mode",
  "warnings.symbol.eco_mode.meaning": "Eco mode is on, or you're driving economically.",
  "warnings.symbol.eco_mode.action": "Nothing to do.",

  "warnings.symbol.hill_descent.name": "Hill descent control",
  "warnings.symbol.hill_descent.meaning": "Hill descent control is on and will hold a slow speed downhill.",
  "warnings.symbol.hill_descent.action": "Nothing to do. Flashing in some cars means it's actively braking.",

  "warnings.symbol.auto_start_stop.name": "Auto start-stop",
  "warnings.symbol.auto_start_stop.meaning": "The engine switches off at stops to save fuel, and restarts when you go.",
  "warnings.symbol.auto_start_stop.action": "Nothing to do.",

  "warnings.symbol.frost_warning.name": "Ice warning",
  "warnings.symbol.frost_warning.meaning": "It's near freezing outside, so roads may be icy.",
  "warnings.symbol.frost_warning.action": "Drive gently, especially on bridges and in shade.",

  "warnings.symbol.door_open.name": "Door open",
  "warnings.symbol.door_open.meaning": "A door isn't fully closed.",
  "warnings.symbol.door_open.action": "Close every door firmly.",

  "warnings.symbol.hood_open.name": "Hood open",
  "warnings.symbol.hood_open.meaning": "The hood isn't fully latched.",
  "warnings.symbol.hood_open.action": "Stop and close it before driving on. An unlatched hood can fly up.",

  "warnings.symbol.trunk_open.name": "Trunk open",
  "warnings.symbol.trunk_open.meaning": "The trunk or tailgate isn't fully closed.",
  "warnings.symbol.trunk_open.action": "Close it firmly.",

  "warnings.symbol.washer_fluid.name": "Washer fluid",
  "warnings.symbol.washer_fluid.meaning": "The windshield washer fluid is low.",
  "warnings.symbol.washer_fluid.action": "Top it up.",

  "warnings.symbol.passenger_airbag_off.name": "Passenger airbag off",
  "warnings.symbol.passenger_airbag_off.meaning": "The front passenger airbag is switched off, usually because the seat is empty or holds a child seat.",
  "warnings.symbol.passenger_airbag_off.action": "If an adult is sitting there, check the airbag switch and have it checked if the light stays on.",
};
