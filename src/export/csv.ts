import { t } from "../i18n";
import { distanceUnitLabel } from "../units/format";
import { volumeUnitLabel } from "../fuel/format";
import { localDay } from "../insights";

export type CsvRow = {
  vehicle_name: string;
  service_type: string;
  performed_at: string;
  odometer?: number | null;
  cost?: number | null;
  notes?: string | null;
  deleted_at?: string | null;
  tread_mm?: number | null;
};

/**
 * Only the header row is translated. The cells below it are the contract: a
 * spreadsheet someone already built against an earlier export keys off English
 * service types, ISO dates and ungrouped numbers, and a "51 771" or a localised
 * "Ölwechsel" would break it. The row a person reads is the row that is theirs.
 */
function header(): string[] {
  return [
    t("system.csv.header.vehicle"),
    t("system.csv.header.service"),
    t("system.csv.header.date"),
    t("system.csv.header.odometer", { unit: distanceUnitLabel() }),
    t("system.csv.header.cost"),
    t("system.csv.header.notes"),
    t("system.csv.header.deleted"),
    // Last, so every column before it keeps the position older exports had.
    t("system.csv.header.tread"),
  ];
}

/** What a spreadsheet reads as the start of a formula. A note is text the
 *  user typed; Excel and Sheets would otherwise evaluate "=1+1", or worse,
 *  "=HYPERLINK(...)", the moment their own export is opened. The leading
 *  apostrophe is the convention both honour for "this is text". Numbers are
 *  never touched: they arrive as numbers, and "-" cannot lead one here. */
const FORMULA_LEAD = /^[=+\-@\t\r]/;

function cell(v: Cell): string {
  if (v === null || v === undefined) return "";
  const s = typeof v === "string" && FORMULA_LEAD.test(v) ? `'${v}` : String(v);
  return /[",\r\n]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s;
}

type Cell = string | number | null | undefined;

function sheet<R>(head: string[], rows: R[], cells: (r: R) => Cell[]): string {
  const lines = [head.join(",")];
  for (const r of rows) lines.push(cells(r).map(cell).join(","));
  return lines.join("\n") + "\n";
}

function deletedCell(deletedAt: string | null | undefined): string {
  return deletedAt ? t("system.csv.cell.deleted") : "";
}

export function toCsv(rows: CsvRow[]): string {
  return sheet(header(), rows, (r) => [
    r.vehicle_name,
    r.service_type,
    localDay(r.performed_at),
    r.odometer,
    r.cost,
    r.notes,
    deletedCell(r.deleted_at),
    r.tread_mm,
  ]);
}

export type FuelCsvRow = {
  vehicle_name: string;
  filled_at: string;
  odometer: number;
  volume: number;
  cost?: number | null;
  full: number;
  deleted_at?: string | null;
};

/**
 * Fill-ups, as their own file.
 *
 * A second file rather than extra columns on the first: the service export's
 * column set is a contract, and widening it breaks exactly the spreadsheets the
 * comment above exists to protect. The same rules apply inside — English cells,
 * ISO dates, ungrouped numbers — because these cells become a contract too,
 * from this file's first release.
 *
 * `Full tank` is a column rather than something left implicit, so a spreadsheet
 * can reproduce the rule the app applies: only the interval between two full
 * fills is a measurement rather than a guess.
 */
function fuelHeader(): string[] {
  return [
    t("system.csv.header.vehicle"),
    t("system.csv.header.date"),
    t("system.csv.header.odometer", { unit: distanceUnitLabel() }),
    t("system.csv.fuel.volume", { unit: volumeUnitLabel() }),
    t("system.csv.header.cost"),
    t("system.csv.fuel.full"),
    t("system.csv.header.deleted"),
  ];
}

export function toFuelCsv(rows: FuelCsvRow[]): string {
  return sheet(fuelHeader(), rows, (r) => [
    r.vehicle_name,
    localDay(r.filled_at),
    r.odometer,
    r.volume,
    r.cost,
    r.full === 1 ? t("system.csv.cell.yes") : t("system.csv.cell.no"),
    deletedCell(r.deleted_at),
  ]);
}

export type DocumentCsvRow = {
  vehicle_name: string;
  kind: string;
  issuer?: string | null;
  number?: string | null;
  expires_at?: string | null;
  notes?: string | null;
  deleted_at?: string | null;
};

/**
 * Glovebox documents, as a third file, under the same rules: the kind cell is
 * the stored English key ("insurance"), the date is ISO, and only the header
 * row is translated.
 */
function documentHeader(): string[] {
  return [
    t("system.csv.header.vehicle"),
    t("system.csv.doc.kind"),
    t("system.csv.doc.issuer"),
    t("system.csv.doc.number"),
    t("system.csv.doc.expires"),
    t("system.csv.header.notes"),
    t("system.csv.header.deleted"),
  ];
}

export function toDocumentsCsv(rows: DocumentCsvRow[]): string {
  return sheet(documentHeader(), rows, (r) => [
    r.vehicle_name,
    r.kind,
    r.issuer,
    r.number,
    r.expires_at ? localDay(r.expires_at) : "",
    r.notes,
    deletedCell(r.deleted_at),
  ]);
}
