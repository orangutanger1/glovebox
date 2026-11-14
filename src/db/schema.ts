export const MIGRATIONS: { version: number; sql: string }[] = [
  {
    version: 1,
    sql: `
      CREATE TABLE IF NOT EXISTS vehicles (
        id TEXT PRIMARY KEY NOT NULL,
        name TEXT NOT NULL,
        make TEXT,
        model TEXT,
        year INTEGER,
        odometer INTEGER,
        created_at TEXT NOT NULL,
        deleted_at TEXT
      );

      CREATE TABLE IF NOT EXISTS service_records (
        id TEXT PRIMARY KEY NOT NULL,
        vehicle_id TEXT NOT NULL,
        service_type TEXT NOT NULL,
        performed_at TEXT NOT NULL,
        odometer INTEGER,
        cost REAL,
        notes TEXT,
        revision INTEGER NOT NULL DEFAULT 1,
        supersedes TEXT,
        deleted_at TEXT,
        created_at TEXT NOT NULL
      );

      CREATE TABLE IF NOT EXISTS service_intervals (
        service_type TEXT PRIMARY KEY NOT NULL,
        months INTEGER,
        miles INTEGER
      );

      CREATE INDEX IF NOT EXISTS idx_records_vehicle
        ON service_records (vehicle_id, performed_at DESC);
    `,
  },
  {
    version: 2,
    sql: `
      CREATE TABLE IF NOT EXISTS app_state (
        key TEXT PRIMARY KEY NOT NULL,
        value TEXT
      );
    `,
  },
  {
    version: 3,
    sql: `
      CREATE TABLE IF NOT EXISTS review_events (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        kind TEXT NOT NULL,
        at TEXT NOT NULL
      );

      CREATE INDEX IF NOT EXISTS idx_review_events_at
        ON review_events (at DESC);
    `,
  },
  // The column held miles because the app only had miles. It now holds whatever
  // unit the user reads (see `app_state.distance_unit`), so the name was a
  // standing lie about the contents — and the one thing a maintenance log cannot
  // afford is a number whose unit you have to guess. A rename rather than a new
  // column: every existing value is already correct, only its label was wrong.
  {
    version: 4,
    sql: `
      ALTER TABLE service_intervals RENAME COLUMN miles TO distance;
    `,
  },
  // An odometer reading the app worked out rather than one the user read off
  // the dash. Onboarding lets them say "I'll add it later" instead of stopping
  // at a mandatory number, which means the garage is now holding two kinds of
  // reading and has to be able to tell them apart: an estimate is labelled as
  // one everywhere it is shown, and the first real number that arrives clears
  // the flag. A nullable column rather than a default, so every row written
  // before this migration reads as "not an estimate", which is what it is.
  {
    version: 5,
    sql: `
      ALTER TABLE vehicles ADD COLUMN odometer_estimated INTEGER;
    `,
  },
  // Nullable rather than defaulted: a row written before this column has no
  // answer, and defaulting it to "sedan" would store a guess as a fact.
  {
    version: 6,
    sql: `
      ALTER TABLE vehicles ADD COLUMN body_style TEXT;
    `,
  },
  // Fuel is logged weekly where a service is logged yearly, so these rows will
  // outnumber service_records roughly 50:1. Its own table rather than a
  // `service_type = 'fuel'` row: every existing query over service_records —
  // costedRecords(), the interval engine, the due logic — would otherwise
  // silently start counting fill-ups.
  //
  // odometer and volume are NOT NULL, the opposite of service_records and
  // deliberately so. A service with no odometer is still a record of work done;
  // a fill with no odometer can never produce a distance and corrupts the
  // efficiency of the fill after it too. Requiring them here means the math
  // never has to ask whether a row is trustworthy.
  //
  // cost stays nullable, matching the provenance rule src/insights is built on:
  // a fill nobody priced must not be summed as a zero.
  //
  // The index is on odometer rather than filled_at because efficiency is
  // computed over distance, so odometer order is the true order — someone
  // logging yesterday's fill this morning is still placed correctly.
  {
    version: 7,
    sql: `
      CREATE TABLE IF NOT EXISTS fuel_entries (
        id TEXT PRIMARY KEY NOT NULL,
        vehicle_id TEXT NOT NULL,
        filled_at TEXT NOT NULL,
        odometer INTEGER NOT NULL,
        volume REAL NOT NULL,
        cost REAL,
        full INTEGER NOT NULL DEFAULT 1,
        deleted_at TEXT,
        created_at TEXT NOT NULL
      );

      CREATE INDEX IF NOT EXISTS idx_fuel_vehicle
        ON fuel_entries (vehicle_id, odometer);
    `,
  },
  // The estimate path (migration 5) is retired. The odometer question became
  // required, so nothing could write an estimate on a fresh install, and the
  // 2026-09-17 audit found the flag's readers guarding a case that no longer
  // arose. The readers are gone with it. A row still carrying an estimate from
  // an older build is not promoted to a reading — that is the app's arithmetic
  // presented with the confidence of a number read off the dash — it becomes
  // "not set", and the edit screen is where the owner puts the real one.
  // The column stays: SQLite cannot drop one cheaply, and a NULL reads as
  // "not an estimate" to every version of the code.
  {
    version: 8,
    sql: `
      UPDATE vehicles SET odometer = NULL, odometer_estimated = NULL
       WHERE odometer_estimated = 1;
    `,
  },
  // The reading the owner typed onto the dash, kept beside the working
  // reading. `odometer` is a high-water mark over every row, and
  // `rewindOdometer` lowers it when the row that set it is deleted — but a
  // reading typed on the odometer screen or the edit screen has no row behind
  // it, and the log form prefills that same number, so the first service
  // logged *equals* the reading without having raised it. Deleting that row
  // rewound the reading to NULL: the number read off the dash, gone with a
  // row that never set it. The rewind now lands no lower than this column.
  //
  // Seeded from `odometer` for every existing car. Nothing records where an
  // installed reading came from, and the one thing this migration must not
  // do is make an owner's reading deletable by a row that never set it. The
  // cost is a typo already on the dash at upgrade time, which the edit screen
  // corrects in one field — the same place a rewound reading was recovered.
  {
    version: 9,
    sql: `
      ALTER TABLE vehicles ADD COLUMN odometer_dash INTEGER;
      UPDATE vehicles SET odometer_dash = odometer WHERE odometer IS NOT NULL;
    `,
  },
  // The glovebox: insurance, registration and the other papers a car carries,
  // kept as the facts on them (who issued it, its number, when it lapses);
  // photos came later, in migration 11. `expires_at` is nullable because a warranty booklet or a
  // roadside card may simply not lapse, and a guessed date would fire a
  // reminder about a deadline that does not exist. `vehicle_id` is required:
  // every kind here belongs to one car, and a document with no car would have
  // no screen to live on.
  {
    version: 10,
    sql: `
      CREATE TABLE IF NOT EXISTS documents (
        id TEXT PRIMARY KEY NOT NULL,
        vehicle_id TEXT NOT NULL,
        kind TEXT NOT NULL,
        issuer TEXT,
        number TEXT,
        expires_at TEXT,
        notes TEXT,
        deleted_at TEXT,
        created_at TEXT NOT NULL
      );

      CREATE INDEX IF NOT EXISTS idx_documents_vehicle
        ON documents (vehicle_id, expires_at);
    `,
  },
  // Photos of a document: the front and back of a card, as file names under
  // the app's documents directory (never a full path — the container path
  // changes between installs and restores). A JSON array in one column, at
  // most two, because nothing queries them individually.
  {
    version: 11,
    sql: `ALTER TABLE documents ADD COLUMN photos TEXT;`,
  },
  // Tread depth read at a rotation, in millimetres whatever the display unit.
  // Nullable: most records are not tire records, and most tire records will
  // not carry a reading.
  {
    version: 12,
    sql: `ALTER TABLE service_records ADD COLUMN tread_mm REAL;`,
  },
  // Dashboard warning lights read from a photo (or picked from the list), one
  // open row per car and symbol until it is marked fixed. `photo` is a file
  // name under the documents directory, like documents.photos.
  {
    version: 13,
    sql: `CREATE TABLE IF NOT EXISTS warning_lights (
        id TEXT PRIMARY KEY NOT NULL,
        vehicle_id TEXT NOT NULL,
        symbol TEXT NOT NULL,
        severity TEXT NOT NULL,
        flashing TEXT,
        colour TEXT,
        photo TEXT,
        found_at TEXT NOT NULL,
        due_at TEXT,
        remind INTEGER NOT NULL DEFAULT 1,
        resolved_at TEXT,
        resolved_how TEXT,
        created_at TEXT NOT NULL
      );
      CREATE INDEX IF NOT EXISTS idx_warning_lights_vehicle ON warning_lights (vehicle_id, resolved_at);`,
  },
];

/**
 * Applies every migration newer than `currentVersion` in order.
 * Pure orchestration: the caller supplies `exec`, so the same code runs
 * against expo-sqlite on device and better-sqlite3 in tests.
 */
export function applyMigrations(exec: (sql: string) => void, currentVersion: number): number {
  let version = currentVersion;
  for (const m of MIGRATIONS) {
    if (m.version <= version) continue;
    exec(m.sql);
    version = m.version;
  }
  return version;
}
