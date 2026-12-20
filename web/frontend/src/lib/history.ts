/** Formatting for the history page (local version). */
import type { Locale } from '#lib/i18n.js';

const LOCALE_TAGS: Record<Locale, string> = { en: 'en-GB', pt: 'pt-BR', es: 'es-ES' };

export function fmtBytes(n: number | null | undefined): string {
  if (n == null) return '-';
  if (n >= 1e9) return (n / 1e9).toFixed(1) + ' GB';
  if (n >= 1e6) return (n / 1e6).toFixed(1) + ' MB';
  if (n >= 1e3) return (n / 1e3).toFixed(1) + ' KB';
  return n.toFixed(0) + ' B';
}

export function fmtMs(n: number | null | undefined): string {
  if (n == null) return '-';
  if (n >= 3600000) return (n / 3600000).toFixed(1) + ' h';
  if (n >= 60000) return (n / 60000).toFixed(1) + ' min';
  if (n >= 1000) return (n / 1000).toFixed(1) + ' s';
  return Math.round(n) + ' ms';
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
