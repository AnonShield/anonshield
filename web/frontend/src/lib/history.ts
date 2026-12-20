/** Formatting for the history page (local version), in the interface language. */
import type { Locale } from '#lib/i18n.js';

const LOCALE_TAGS: Record<Locale, string> = { en: 'en-GB', pt: 'pt-BR', es: 'es-ES' };

/** A number with the separators of the interface language; without one, English. */
function num(n: number, decimals: number, locale?: Locale): string {
  return new Intl.NumberFormat(locale ? LOCALE_TAGS[locale] : 'en-GB', {
    minimumFractionDigits: decimals, maximumFractionDigits: decimals, useGrouping: true,
  }).format(n);
}

export function fmtInt(n: number | null | undefined, locale?: Locale): string {
  return n == null ? '-' : num(n, 0, locale);
}

/** A setting such as the NER confidence: up to two decimals, with the language's separator. */
export function fmtDecimal(n: number | null | undefined, locale?: Locale): string {
  if (n == null || Number.isNaN(n)) return '-';
  return new Intl.NumberFormat(locale ? LOCALE_TAGS[locale] : 'en-GB', { maximumFractionDigits: 2 }).format(n);
}

export function fmtBytes(n: number | null | undefined, locale?: Locale): string {
  if (n == null) return '-';
  if (n >= 1e9) return num(n / 1e9, 1, locale) + ' GB';
  if (n >= 1e6) return num(n / 1e6, 1, locale) + ' MB';
  if (n >= 1e3) return num(n / 1e3, 1, locale) + ' KB';
  return num(n, 0, locale) + ' B';
}

export function fmtMs(n: number | null | undefined, locale?: Locale): string {
  if (n == null) return '-';
  if (n >= 3600000) return num(n / 3600000, 1, locale) + ' h';
  if (n >= 60000) return num(n / 60000, 1, locale) + ' min';
  if (n >= 1000) return num(n / 1000, 1, locale) + ' s';
  return num(n, 0, locale) + ' ms';
}

/** Date and time of a Unix timestamp, in the interface language and the browser's time zone. */
export function fmtWhen(ts: number | null | undefined, locale: Locale): string {
  if (ts == null) return '-';
  return new Intl.DateTimeFormat(LOCALE_TAGS[locale], { dateStyle: 'short', timeStyle: 'medium' }).format(new Date(ts * 1000));
}

/** The date alone, for the start of the history. */
export function fmtDay(ts: number | null | undefined, locale: Locale): string {
  if (ts == null) return '-';
  return new Intl.DateTimeFormat(LOCALE_TAGS[locale], { dateStyle: 'short' }).format(new Date(ts * 1000));
}

/** Entity counts, largest first; ties by name so the order never jumps. */
export function sortedCounts(counts: Record<string, number> | null | undefined): [string, number][] {
  return Object.entries(counts ?? {}).sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]));
}

/** Field rules of a structured file, as counts: forced, skipped and the rest detected. */
export function ruleCounts(config: unknown): { forced: number; excluded: number; listed: number } {
  const c = (config ?? {}) as Record<string, unknown>;
  const size = (v: unknown) => (Array.isArray(v) ? v.length : v && typeof v === 'object' ? Object.keys(v).length : 0);
  return { forced: size(c.force_anonymize), excluded: size(c.fields_to_exclude), listed: size(c.fields_to_anonymize) };
}
