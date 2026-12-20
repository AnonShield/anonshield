import { describe, expect, it } from 'vitest';
import { fmtBytes, fmtDay, fmtDecimal, fmtInt, fmtMs, fmtWhen, ruleCounts, sortedCounts } from '#lib/history.js';

describe('history formatting', () => {
  it('sizes and durations read at a glance', () => {
    expect(fmtBytes(null)).toBe('-');
    expect(fmtBytes(512)).toBe('512 B');
    expect(fmtBytes(19_849_195)).toBe('19.8 MB');
    expect(fmtMs(850)).toBe('850 ms');
    expect(fmtMs(10_400)).toBe('10.4 s');
    expect(fmtMs(5_400_000)).toBe('1.5 h');
  });

  it('numbers follow the interface language, not the browser', () => {
    expect(fmtInt(2456, 'pt')).toBe('2.456');
    expect(fmtInt(2456, 'en')).toBe('2,456');
    expect(fmtBytes(641_500, 'pt')).toBe('641,5 KB');
    expect(fmtMs(10_400, 'es')).toBe('10,4 s');
    expect(fmtInt(null, 'pt')).toBe('-');
    expect(fmtDecimal(0.4, 'pt')).toBe('0,4');
    expect(fmtDecimal(0.4, 'en')).toBe('0.4');
  });

  it('dates follow the interface language', () => {
    const ts = Date.UTC(2026, 11, 20, 17, 15, 3) / 1000;
    expect(fmtWhen(ts, 'pt')).toMatch(/20\/12\/2026/);
    expect(fmtWhen(ts, 'en')).toMatch(/20\/12\/2026/);
    expect(fmtWhen(null, 'es')).toBe('-');
    expect(fmtDay(ts, 'pt')).toBe('20/12/2026');
  });

  it('entity counts come largest first, ties by name', () => {
    expect(sortedCounts({ URL: 2, EMAIL_ADDRESS: 5, IP_ADDRESS: 2 })).toEqual([['EMAIL_ADDRESS', 5], ['IP_ADDRESS', 2], ['URL', 2]]);
    expect(sortedCounts(null)).toEqual([]);
  });

  it('field rules count forced, skipped and listed fields', () => {
    const config = { force_anonymize: { 'asset.name': { entity_type: 'HOSTNAME' }, id: { entity_type: 'UUID' } }, fields_to_exclude: ['definition', 'state', 'vpr'] };
    expect(ruleCounts(config)).toEqual({ forced: 2, excluded: 3, listed: 0 });
    expect(ruleCounts(null)).toEqual({ forced: 0, excluded: 0, listed: 0 });
  });
});
