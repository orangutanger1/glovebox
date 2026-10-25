import * as Notifications from "expo-notifications";
import { SchedulableTriggerInputTypes } from "expo-notifications";
import { serviceName } from "../schedule/names";
import { formatDate, formatShortDate, t } from "../i18n";
import { vehicleSentenceName } from "../format";
import { isOnboarded, tNamed } from "../onboarding";
import { collectCheckins, collectDocumentAlerts, collectServiceAlerts, nextDueFor } from "./collect";
import { documentName } from "../documents/names";
import { MAX_SCHEDULED, scheduledAt } from "./select";
import { groupAlerts, type AlertGroup } from "./plan";
import { explainPath, hasExplainer } from "../explain";
import { scheduleOnboardingNudges } from "./resume";

Notifications.setNotificationHandler({
  handleNotification: async () => ({
    shouldShowBanner: true,
    shouldShowList: true,
    shouldPlaySound: false,
    shouldSetBadge: true,
  }),
});

export { MAX_SCHEDULED, selectReminders, type Reminder } from "./select";
export {
  collectReminders,
  collectCheckins,
  collectServiceAlerts,
  collectDocumentAlerts,
  nextReminder,
  nextReminders,
} from "./collect";
export { scheduleOnboardingNudges, cancelOnboardingNudges, RESUME_NUDGE_IDS } from "./resume";

export type ReminderStatus = {
  permission: "granted" | "denied" | "undetermined";
  count: number;
  nextAt?: string;
};

export async function requestPermission(): Promise<boolean> {
  const { status } = await Notifications.requestPermissionsAsync();
  return status === "granted";
}

/**
 * Whether asking iOS would actually put an alert on the glass.
 *
 * iOS is the only honest record of this. The app used to keep its own flag and
 * skip the request whenever the flag was set, which is how "Turn on reminders"
 * came to do nothing visible: an earlier build stamped the flag on a screen
 * that only recorded an intention and deferred the real prompt, so the tap that
 * promises the alert found the flag already set and asked for nothing. A local
 * flag can only ever be a guess about a fact the system already holds.
 *
 * `canAskAgain` is false once the user has denied, and `requestPermissionsAsync`
 * would return denied without prompting in that case anyway; this just means the
 * caller can tell "nothing will appear" from "nothing appeared".
 */
export async function canAskPermission(): Promise<boolean> {
  const { status, canAskAgain } = await Notifications.getPermissionsAsync();
  return status !== "granted" && canAskAgain;
}

/**
 * The rebuild in progress, if any. Each call queues behind the previous one.
 *
 * Fifteen call sites fire `rescheduleAll` without awaiting it — a logged
 * service and a Back, a delete and another delete, Settings mounting while
 * its reminder row is tapped. Two rebuilds in flight at once interleaved as
 * clear, clear, schedule, schedule: the second clear wiped the first run's
 * half-built queue and then both runs scheduled the rest, so iOS ended up
 * holding every reminder twice. Service reminders carry no identifier, so
 * nothing on the OS side collapsed the copies.
 *
 * Queued rather than coalesced: the later call was made after a later write,
 * and it must run against those rows. A run that fails does not poison the
 * chain — the next caller starts fresh.
 */
let queue: Promise<void> = Promise.resolve();

/**
 * Clears and rebuilds every scheduled notification from the current records.
 * Cheap enough to call after any write; avoids drift between DB and OS state.
 * Runs are serialised; see `queue`.
 */
export function rescheduleAll(): Promise<void> {
  // The widget reads the same records and goes stale on the same writes, so
  // it is refreshed from here, ahead of the permission check that ends the
  // rebuild early: a user who said no to notifications can still have the
  // widget. Required here rather than imported: the widget module pulls in
  // react-native and the database, which the notification tests run without.
  try {
    (require("../widget") as typeof import("../widget")).syncWidget();
  } catch {
    // Never let the widget block a reminder rebuild.
  }
  const run = queue.then(rebuild);
  queue = run.catch(() => {});
  return run;
}

async function rebuild(): Promise<void> {
  const { status } = await Notifications.getPermissionsAsync();
  if (status !== "granted") return;

  await Notifications.cancelAllScheduledNotificationsAsync();

  // Rebuilt here rather than only where onboarding grants permission, because
  // this function clears the queue: any other caller — a logged service, a cold
  // start — would otherwise silently delete the nudges an unfinished flow is
  // relying on. A no-op once onboarding is done.
  await scheduleOnboardingNudges();

  const now = Date.now();

  // Document expiries first: a lapsed insurance policy is a legal problem and
  // a late oil change is not, so when the 64-slot queue is short these are the
  // last to be dropped. Capped at half the queue so a glovebox full of papers
  // can never crowd the service schedule out entirely.
  const documents = collectDocumentAlerts(now).slice(0, MAX_SCHEDULED / 2);
  for (const d of documents) {
    const vehicle = vehicleSentenceName(d.vehicleName);
    await Notifications.scheduleNotificationAsync({
      content: {
        title: t("documents.notify.title", {
          document: documentName(d),
          date: formatDate(d.expiresAt),
        }),
        body: t("documents.notify.body", { vehicle }),
        data: {
          dueAt: d.at,
          kind: "document",
          documentKind: d.kind,
          daysLeft: d.daysLeft,
          url: `/vehicle/${d.vehicleId}/document?doc=${d.documentId}`,
        },
      },
      trigger: { type: SchedulableTriggerInputTypes.DATE, date: new Date(d.at) },
    });
  }

  const checkins = collectCheckins(now);
  for (const c of checkins) {
    await Notifications.scheduleNotificationAsync({
      content: {
        title: tNamed("checkin.notify.title"),
        body: checkinBody(c.vehicleId, c.vehicleName, new Date(c.at).getTime()),
        data: {
          dueAt: c.at,
          kind: "checkin",
          url: `/checkin?vehicle=${c.vehicleId}&source=notification`,
        },
      },
      trigger: { type: SchedulableTriggerInputTypes.DATE, date: new Date(c.at) },
    });
  }

  const room = Math.max(0, MAX_SCHEDULED - documents.length - checkins.length);
  // While a setup is unfinished the resume nudges own the first week; a
  // service banner landing among them is the fourth notification in a day.
  const quietUntil = isOnboarded() ? now : now + 8 * 86400000;
  const alerts = collectServiceAlerts(now).filter((a) => new Date(a.at).getTime() > quietUntil);
  for (const group of groupAlerts(alerts).slice(0, room)) {
    await Notifications.scheduleNotificationAsync({
      content: serviceContent(group),
      trigger: { type: SchedulableTriggerInputTypes.DATE, date: new Date(group.at) },
    });
  }
}

/**
 * The banner for one car's reminders on one day.
 *
 * Addressed to the driver by name where the app has one. The name is baked in
 * at schedule time rather than at delivery time, which is the only option iOS
 * gives — a pending notification is a fixed string — and is harmless here:
 * `rescheduleAll` runs on every launch and after every write, so a name typed
 * today is in every reminder by tomorrow. The service leads, because it is the
 * payload and the title is the line iOS truncates; the car is in the body.
 *
 * A single service opens its explainer, so a reminder for something the owner
 * doesn't recognise answers "what is this?" on the tap. A group opens the car.
 */
function serviceContent(group: AlertGroup): Notifications.NotificationContentInput {
  const vehicle = vehicleSentenceName(group.vehicleName);
  const first = group.alerts[0];
  const date = formatShortDate(first.dueAt);
  // iOS keeps a `DATE` trigger only as seconds-from-now, so the firing time
  // has to ride along for `reminderStatus` to read back.
  const data = {
    dueAt: group.at,
    alert: group.kind,
    serviceTypes: group.alerts.map((a) => a.serviceType),
  };
  if (group.alerts.length === 1) {
    const service = serviceName(first.serviceType);
    return {
      title:
        group.kind === "soon"
          ? tNamed("system.notify.soon.title", { service })
          : tNamed("system.notify.overdue.title", { service }),
      body: t(group.kind === "soon" ? "system.notify.soon.body" : "system.notify.overdue.body", {
        vehicle,
        due: date,
        date: formatDate(first.lastPerformedAt),
      }),
      data: {
        ...data,
        serviceType: first.serviceType,
        ...(hasExplainer(first.serviceType)
          ? { url: explainPath(first.serviceType, "notification", first.vehicleId) }
          : {}),
      },
    };
  }
  const count = group.alerts.length;
  return {
    title:
      group.kind === "soon"
        ? tNamed("system.notify.group.soon.title", { count })
        : tNamed("system.notify.group.overdue.title", { count }),
    body: t("system.notify.group.body", {
      vehicle,
      services: group.alerts.map((a) => serviceName(a.serviceType)).join(", "),
    }),
    data: { ...data, url: `/vehicle/${group.vehicleId}` },
  };
}

/** The check-in leads with what is coming up, which is the reason to answer
 *  it; the plain ask is for a car with nothing dated ahead. */
function checkinBody(vehicleId: string, vehicleName: string, at: number): string {
  const vehicle = vehicleSentenceName(vehicleName);
  const next = nextDueFor(vehicleId, at);
  return next
    ? t("checkin.notify.body.next", {
        vehicle,
        service: serviceName(next.serviceType),
        date: formatShortDate(next.dueAt),
      })
    : t("checkin.notify.body", { vehicle });
}

/**
 * What iOS is actually holding, as opposed to what the app believes it
 * scheduled. Settings shows this so that "are my reminders working" has an
 * answer that does not involve waiting six months for one to fire.
 */
export async function reminderStatus(): Promise<ReminderStatus> {
  const { status } = await Notifications.getPermissionsAsync();
  const permission =
    status === "granted" ? "granted" : status === "denied" ? "denied" : "undetermined";

  if (permission !== "granted") return { permission, count: 0 };

  const pending = await Notifications.getAllScheduledNotificationsAsync();
  const times = pending
    .map((n) => scheduledAt(n))
    .filter((at): at is number => at !== undefined)
    .sort((a, b) => a - b);

  return {
    permission,
    count: pending.length,
    nextAt: times.length ? new Date(times[0]).toISOString() : undefined,
  };
}
