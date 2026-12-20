<script lang="ts">
  import { onMount } from 'svelte';
  import {
    fetchHistory, fetchHistoryRun, fetchHistorySummary, historyDownloadUrl, historyEnabled, historyExportUrl,
    type HistoryRun, type HistorySummary,
  } from '#lib/api.js';
  import { locale, t, type TranslationKey } from '#lib/i18n.js';
  import { fmtBytes, fmtDay, fmtDecimal, fmtInt, fmtMs, fmtWhen, ruleCounts, sortedCounts } from '#lib/history.js';

  const PAGE = 50;
  const LOCAL_COMMAND = 'docker run -d --name anonshield -p 127.0.0.1:8080:8080 -v anonshield:/data anonshield/anon:web';

  let loading = $state(true);
  let enabled = $state(false);
  let error = $state('');
  let summary = $state<HistorySummary | null>(null);
  let runs: HistoryRun[] = $state([]);
  let total = $state(0);
  let options = $state<{ ext: string[]; strategy: string[] }>({ ext: [], strategy: [] });
  let q = $state('');
  let status = $state('');
  let ext = $state('');
  let strategy = $state('');
  let openId = $state<string | null>(null);
  let details: Record<string, HistoryRun> = $state({});
  let searchTimer: ReturnType<typeof setTimeout> | undefined;

  const typeMax = $derived(Math.max(1, ...(summary?.by_type ?? []).map((r) => r.n)));

  async function load(append = false) {
    try {
      const page = await fetchHistory({ limit: PAGE, offset: append ? runs.length : 0, q, status, ext, strategy });
      runs = append ? [...runs, ...page.runs] : page.runs;
      total = page.total;
      options = page.options;
      error = '';
    } catch (e) {
      error = String(e);
    }
  }

  function filtersChanged() {
    clearTimeout(searchTimer);
    searchTimer = setTimeout(() => { openId = null; load(); }, 250);
  }

  async function toggle(run: HistoryRun) {
    openId = openId === run.id ? null : run.id;
    if (openId && !details[run.id]) {
      try {
        details = { ...details, [run.id]: await fetchHistoryRun(run.id) };
      } catch (e) {
        error = String(e);
      }
    }
  }

  onMount(async () => {
    enabled = await historyEnabled().catch(() => false);
    if (enabled) {
      try {
        const [totals] = await Promise.all([fetchHistorySummary(), load()]);
        summary = totals;
      } catch (e) {
        error = String(e);
      }
    }
    loading = false;
  });

  const statusKey: Record<string, TranslationKey> = {
    done: 'history.status.done', error: 'history.status.error', cancelled: 'history.status.cancelled',
  };
  const keyKey: Record<string, TranslationKey> = {
    instance: 'history.key.instance', own: 'history.key.own', none: 'history.key.none',
  };

  function entitiesSetting(run: HistoryRun): string {
    const list = run.settings?.entities;
    return Array.isArray(list) ? (list.length ? list.join(', ') : $t('history.detail.none_selected')) : $t('history.detail.all_types');
  }

  /** Only the kinds of rule the run had: "2 forçados, 12 ignorados", never "0 listados". */
  function rulesSetting(run: HistoryRun): string {
    const r = ruleCounts(run.settings?.anonymization_config);
    const parts = [
      r.forced ? $t('history.v.forced', { n: fmtInt(r.forced, $locale) }) : '',
      r.excluded ? $t('history.v.excluded', { n: fmtInt(r.excluded, $locale) }) : '',
      r.listed ? $t('history.v.listed', { n: fmtInt(r.listed, $locale) }) : '',
    ].filter(Boolean);
    return parts.length ? parts.join(', ') : $t('history.detail.no_rules');
  }

  function count(value: unknown): number {
    return Array.isArray(value) ? value.length : 0;
  }
</script>

<svelte:head><title>AnonShield: {$t('history.title')}</title></svelte:head>

<div class="history-page">
  <div class="page-header">
    <div>
      <h1 class="page-title">{$t('history.title')}</h1>
      <p class="page-sub">{$t('history.subtitle')}</p>
    </div>
    <div class="head-actions">
      {#if enabled && total > 0}
        <a class="btn btn-ghost history-export" href={historyExportUrl()} download>{$t('history.export')}</a>
      {/if}
      <a href="/app" class="btn btn-ghost">{$t('metrics.back')}</a>
    </div>
  </div>

  {#if loading}
    <div class="empty"><div class="spinner"></div></div>
  {:else if !enabled}
    <div class="card local-only">
      <h2 class="section-title">{$t('history.local_only.title')}</h2>
      <p>{$t('history.local_only.body')}</p>
      <pre class="command"><code>{LOCAL_COMMAND}</code></pre>
    </div>
  {:else}
    {#if error}
      <div class="card error-box" role="alert"><p>{error}</p></div>
    {/if}

    {#if summary}
      <div class="kpi-grid">
        <div class="kpi-card kpi-runs">
          <span class="kpi-v">{fmtInt(summary.runs, $locale)}</span>
          <span class="kpi-l">{$t('history.kpi.runs')}</span>
          {#if summary.errors || summary.cancelled}
            <span class="kpi-note">{$t('history.kpi.not_done', { errors: summary.errors, cancelled: summary.cancelled })}</span>
          {/if}
        </div>
        <div class="kpi-card">
          <span class="kpi-v">{fmtInt(summary.entities, $locale)}</span>
          <span class="kpi-l">{$t('history.kpi.entities')}</span>
        </div>
        <div class="kpi-card">
          <span class="kpi-v">{fmtBytes(summary.input_bytes, $locale)}</span>
          <span class="kpi-l">{$t('history.kpi.data')}</span>
        </div>
        <div class="kpi-card">
          <span class="kpi-v">{fmtInt(summary.kept_files, $locale)}</span>
          <span class="kpi-l">{$t('history.kpi.kept')}</span>
          <span class="kpi-note">{fmtBytes(summary.kept_bytes, $locale)}</span>
        </div>
        <div class="kpi-card kpi-period">
          <span class="kpi-v kpi-date">{fmtDay(summary.first_at, $locale)}</span>
          <span class="kpi-l">{$t('history.kpi.since')}</span>
          {#if summary.last_at}<span class="kpi-note">{$t('history.kpi.last', { when: fmtWhen(summary.last_at, $locale) })}</span>{/if}
        </div>
      </div>

      {#if summary.by_type.length}
        <section class="card" aria-label={$t('history.replaced')}>
          <h2 class="section-title">{$t('history.replaced')}</h2>
          <div class="hbars">
            {#each summary.by_type.slice(0, 10) as row (row.entity)}
              <div class="hbar">
                <span class="hbar-key mono" title={row.entity}>{row.entity}</span>
                <span class="hbar-track"><span class="hbar-fill" style="--w:{(100 * row.n) / typeMax}%"></span></span>
                <span class="hbar-val mono">{fmtInt(row.n, $locale)}</span>
              </div>
            {/each}
          </div>
          <p class="more-link"><a href="/app/metrics">{$t('history.metrics_link')}</a></p>
        </section>
      {/if}
    {/if}

    <section class="card">
      <div class="filters" role="search">
        <input class="history-search" type="search" bind:value={q} oninput={filtersChanged}
               placeholder={$t('history.search')} aria-label={$t('history.search')} />
        <select bind:value={ext} onchange={filtersChanged} aria-label={$t('history.col.format')}>
          <option value="">{$t('history.filter.all_formats')}</option>
          {#each options.ext as e (e)}<option value={e}>{e.toUpperCase()}</option>{/each}
        </select>
        <select bind:value={strategy} onchange={filtersChanged} aria-label={$t('history.col.strategy')}>
          <option value="">{$t('history.filter.all_strategies')}</option>
          {#each options.strategy as s (s)}<option value={s}>{s}</option>{/each}
        </select>
        <select bind:value={status} onchange={filtersChanged} aria-label={$t('history.col.status')}>
          <option value="">{$t('history.filter.all_status')}</option>
          {#each Object.keys(statusKey) as s (s)}<option value={s}>{$t(statusKey[s])}</option>{/each}
        </select>
      </div>

      {#if runs.length === 0}
        <p class="no-data">{q || status || ext || strategy ? $t('history.empty.filtered') : $t('history.empty.none')}</p>
      {:else}
        <div class="table-wrap">
          <table class="data-table history-table">
            <thead>
              <tr>
                <th>{$t('history.col.when')}</th>
                <th>{$t('history.col.file')}</th>
                <th>{$t('history.col.format')}</th>
                <th>{$t('history.col.strategy')}</th>
                <th class="num">{$t('history.col.entities')}</th>
                <th class="num">{$t('history.col.duration')}</th>
                <th>{$t('history.col.status')}</th>
                <th><span class="visually-hidden">{$t('history.download')}</span></th>
              </tr>
            </thead>
            <tbody>
              {#each runs as run (run.id)}
                <tr class="run-row" class:is-open={openId === run.id}>
                  <td class="mono dim">
                    <button type="button" class="run-toggle" aria-expanded={openId === run.id}
                            aria-controls="run-{run.id}" onclick={() => toggle(run)}>
                      <span class="chevron" aria-hidden="true">▸</span>{fmtWhen(run.started_at, $locale)}
                    </button>
                  </td>
                  <td class="run-file" title={run.filename ?? ''}>{run.filename ?? '-'}</td>
                  <td><span class="ext-badge">{(run.ext ?? '?').toUpperCase()}</span></td>
                  <td class="mono">{run.strategy ?? '-'}</td>
                  <td class="mono num accent">{fmtInt(run.entity_count, $locale)}</td>
                  <td class="mono num">{fmtMs(run.ms, $locale)}</td>
                  <td><span class="status status-{run.status}">{$t(statusKey[run.status])}</span></td>
                  <td>
                    {#if run.output_available}
                      <a class="row-download" href={historyDownloadUrl(run.id)} download
                         aria-label="{$t('history.download')} {run.output_name}" title={run.output_name}>↓</a>
                    {/if}
                  </td>
                </tr>
                {#if openId === run.id}
                  <tr class="detail-row">
                    <td colspan="8">
                      <div class="run-detail" id="run-{run.id}">
                        {#if details[run.id]}
                          {@const d = details[run.id]}
                          <div class="flow">
                            <section class="file-card">
                              <h4 class="detail-h">{$t('history.detail.input')}</h4>
                              <p class="file-name">{d.filename ?? '-'}</p>
                              <p class="file-meta">{fmtBytes(d.input_bytes, $locale)}</p>
                              {#if d.input_sha256}
                                <p class="hash-line"><span class="hash-label">SHA-256</span><code class="hash">{d.input_sha256}</code></p>
                              {/if}
                            </section>
                            <span class="flow-arrow" aria-hidden="true">→</span>
                            <section class="file-card">
                              <h4 class="detail-h">{$t('history.detail.output')}</h4>
                              {#if d.output_name}
                                <p class="file-name">{d.output_name}</p>
                                <p class="file-meta">{fmtBytes(d.output_bytes, $locale)}</p>
                                <p class="hash-line"><span class="hash-label">SHA-256</span><code class="hash hash-output">{d.output_sha256}</code></p>
                                {#if d.output_available}
                                  <a class="btn btn-primary run-download" href={historyDownloadUrl(d.id)} download>{$t('history.download')}</a>
                                {:else}
                                  <p class="file-meta">{$t('history.detail.gone')}</p>
                                {/if}
                              {:else}
                                <p class="file-meta">{d.status === 'error' ? $t('history.detail.failed') : $t('history.detail.no_output')}</p>
                              {/if}
                            </section>
                          </div>
                          {#if d.error}<p class="detail-error" role="note">{d.error}</p>{/if}
                          <div class="facts">
                            <section>
                              <h4 class="detail-h">{$t('history.detail.settings')}</h4>
                              <dl class="kv">
                                <dt>{$t('history.k.strategy')}</dt>
                                <dd>{$t('history.v.strategy', { strategy: d.strategy ?? '-', lang: d.lang ?? '-' })}</dd>
                                {#if d.model}<dt>{$t('history.k.model')}</dt><dd class="mono small">{d.model}</dd>{/if}
                                <dt>{$t('history.k.types')}</dt><dd>{entitiesSetting(d)}</dd>
                                <dt>{$t('history.k.rules')}</dt><dd>{rulesSetting(d)}</dd>
                                {#if count(d.settings?.custom_patterns)}
                                  <dt>{$t('history.k.patterns')}</dt><dd>{fmtInt(count(d.settings?.custom_patterns), $locale)}</dd>
                                {/if}
                                {#if count(d.settings?.allow_list)}
                                  <dt>{$t('history.k.allow')}</dt><dd>{$t('history.v.values', { n: fmtInt(count(d.settings?.allow_list), $locale) })}</dd>
                                {/if}
                                {#if count(d.settings?.preserve_entities)}
                                  <dt>{$t('history.k.preserved')}</dt><dd>{(d.settings?.preserve_entities as string[]).join(', ')}</dd>
                                {/if}
                                {#if d.strategy !== 'regex' && d.settings?.ner_score_threshold != null}
                                  <dt>NER</dt>
                                  <dd>{$t('history.v.ner', { threshold: fmtDecimal(Number(d.settings.ner_score_threshold), $locale), aggregation: String(d.settings.ner_aggregation_strategy ?? '-') })}</dd>
                                {/if}
                                <dt>{$t('history.k.key')}</dt>
                                <dd>{d.key_source ? $t(keyKey[d.key_source]) : '-'}{#if d.key_fingerprint}<span class="fp mono dim small" title={$t('history.v.fingerprint')}>{d.key_fingerprint}</span>{/if}</dd>
                                {#if d.settings?.slug_length != null && d.key_source !== 'none'}
                                  <dt>{$t('history.k.slug')}</dt><dd>{$t('history.v.slug', { n: String(d.settings.slug_length) })}</dd>
                                {/if}
                              </dl>
                            </section>
                            <section>
                              <h4 class="detail-h">{$t('history.detail.replaced')}</h4>
                              {#if sortedCounts(d.entity_counts).length}
                                <ul class="chips">
                                  {#each sortedCounts(d.entity_counts) as [entity, n] (entity)}
                                    <li class="chip"><span class="mono">{entity}</span> <b>{fmtInt(n, $locale)}</b></li>
                                  {/each}
                                </ul>
                              {:else}
                                <p class="file-meta">{$t('history.detail.nothing_replaced')}</p>
                              {/if}
                              {#if d.files_processed != null}
                                <p class="file-meta zip-line">{$t('history.detail.zip', { done: d.files_processed, skipped: d.files_skipped ?? 0 })}</p>
                              {/if}
                            </section>
                          </div>
                        {:else}
                          <div class="spinner small-spinner"></div>
                        {/if}
                      </div>
                    </td>
                  </tr>
                {/if}
              {/each}
            </tbody>
          </table>
        </div>
        <div class="list-foot">
          <span class="dim small">{$t('history.shown', { n: runs.length, total })}</span>
          {#if runs.length < total}
            <button type="button" class="btn btn-ghost" onclick={() => load(true)}>{$t('history.more')}</button>
          {/if}
        </div>
      {/if}
    </section>
  {/if}
</div>

<style>
  .history-page { display: flex; flex-direction: column; gap: var(--space-6); }
  .page-header { display: flex; justify-content: space-between; align-items: flex-start; gap: var(--space-4); flex-wrap: wrap; }
  .head-actions { display: flex; gap: var(--space-2); flex-wrap: wrap; }
  .head-actions .btn { white-space: nowrap; }
  .page-title { margin: 0; font-size: var(--text-xl); font-weight: 800; letter-spacing: -0.03em; }
  .page-sub { margin: var(--space-1) 0 0; max-width: 70ch; font-size: var(--text-xs); font-family: var(--font-mono); color: var(--color-text-secondary); }
  .section-title { margin: 0 0 var(--space-4); font-size: var(--text-sm); font-weight: 700; letter-spacing: -0.01em; }

  .kpi-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(160px, 1fr)); gap: var(--space-3); }
  .kpi-card {
    display: flex; flex-direction: column; gap: var(--space-1);
    padding: var(--space-5) var(--space-4) var(--space-4);
    border: 1px solid var(--color-border); border-radius: var(--radius-md);
    background: var(--color-surface-raised);
    animation: fade-up 420ms var(--ease-out) both;
  }
  .kpi-v {
    font-size: 1.75rem; font-weight: 900; letter-spacing: -0.04em; line-height: 1;
    color: var(--color-text-primary); font-variant-numeric: tabular-nums; white-space: nowrap;
  }
  .kpi-date { font-size: var(--text-xl); }
  .kpi-l {
    margin-top: var(--space-2); font-size: var(--text-xs); font-weight: 600;
    color: var(--color-text-secondary); text-transform: uppercase; letter-spacing: 0.08em;
  }
  .kpi-note { font-size: var(--text-xs); color: var(--color-text-secondary); font-family: var(--font-mono); }

  .hbars { display: flex; flex-direction: column; gap: var(--space-2); }
  .hbar { display: grid; grid-template-columns: minmax(120px, 200px) minmax(0, 1fr) 72px; gap: var(--space-3); align-items: center; }
  .hbar-key { font-size: var(--text-xs); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .hbar-track { height: 10px; border-radius: 5px; background: color-mix(in srgb, var(--color-border) 60%, transparent); overflow: hidden; }
  .hbar-fill { display: block; height: 100%; width: var(--w); border-radius: 5px; background: var(--color-accent); }
  .hbar-val { font-size: var(--text-xs); text-align: right; }
  .more-link { margin: var(--space-4) 0 0; font-size: var(--text-xs); }
  .more-link a { color: var(--color-accent); }

  .filters { display: flex; flex-wrap: wrap; gap: var(--space-2); margin-bottom: var(--space-4); }
  .filters input, .filters select {
    padding: var(--space-2) var(--space-3); border: 1px solid var(--color-border); border-radius: var(--radius-sm);
    background: var(--color-surface); color: var(--color-text-primary); font: inherit; font-size: var(--text-sm);
  }
  .filters input { flex: 1 1 220px; min-width: 0; }
  .filters input:focus-visible, .filters select:focus-visible { outline: 2px solid var(--color-accent); outline-offset: 1px; }

  /* positioned, so the visually hidden header text (absolute) stays inside the scroll box
     instead of widening the page on a phone */
  .table-wrap { overflow-x: auto; position: relative; }
  .data-table { width: 100%; border-collapse: collapse; font-size: var(--text-sm); }
  .data-table th {
    text-align: left; padding: var(--space-2) var(--space-3); white-space: nowrap;
    font-size: var(--text-xs); font-weight: 600; color: var(--color-text-secondary);
    border-bottom: 1px solid var(--color-border);
  }
  .data-table td { padding: var(--space-2) var(--space-3); border-bottom: 1px solid var(--color-border); vertical-align: middle; }
  .num { text-align: right; }
  /* no border at all (not a transparent one): the file cell clips its overflow, so it would not paint
     its background under a transparent border and a dark line showed under the file name */
  .run-row.is-open td { border-bottom: none; background: color-mix(in srgb, var(--color-accent) 6%, transparent); }
  .run-file { max-width: 280px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .run-toggle {
    display: inline-flex; align-items: center; gap: var(--space-2); padding: 0; border: none; background: none;
    color: inherit; font: inherit; cursor: pointer; white-space: nowrap;
  }
  .run-toggle:focus-visible { outline: 2px solid var(--color-accent); outline-offset: 2px; border-radius: var(--radius-sm); }
  .chevron { display: inline-block; transition: transform var(--duration-fast) var(--ease-out); }
  .run-toggle[aria-expanded='true'] .chevron { transform: rotate(90deg); }
  .row-download { display: inline-block; padding: 0 var(--space-2); color: var(--color-accent); font-weight: 700; text-decoration: none; }
  .row-download:focus-visible { outline: 2px solid var(--color-accent); outline-offset: 2px; }

  .ext-badge {
    display: inline-block; padding: 1px 6px; border-radius: 4px; font-family: var(--font-mono); font-size: var(--text-xs);
    border: 1px solid var(--color-border);
  }
  .status { display: inline-block; padding: 1px 8px; border-radius: 999px; font-size: var(--text-xs); font-weight: 600; white-space: nowrap; }
  .status-done { color: var(--color-success, #16a34a); background: color-mix(in srgb, var(--color-success, #16a34a) 12%, transparent); }
  .status-error { color: var(--color-error); background: color-mix(in srgb, var(--color-error) 12%, transparent); }
  .status-cancelled { color: var(--color-text-secondary); background: color-mix(in srgb, var(--color-border) 60%, transparent); }

  .detail-row td { padding: 0 var(--space-3) var(--space-4); background: color-mix(in srgb, var(--color-accent) 6%, transparent); }
  .run-detail { display: flex; flex-direction: column; gap: var(--space-5); padding: var(--space-3) var(--space-2) var(--space-2); }
  .detail-h {
    margin: 0 0 var(--space-2); font-size: var(--text-xs); font-weight: 700;
    text-transform: uppercase; letter-spacing: 0.08em; color: var(--color-text-secondary);
  }
  /* original → resultado */
  .flow { display: grid; grid-template-columns: minmax(0, 1fr) auto minmax(0, 1fr); gap: var(--space-3); align-items: stretch; }
  .flow-arrow { align-self: center; font-size: var(--text-xl); color: var(--color-text-secondary); }
  .file-card {
    display: flex; flex-direction: column; gap: var(--space-1); min-width: 0;
    padding: var(--space-4); border: 1px solid var(--color-border); border-radius: var(--radius-md);
    background: var(--color-surface);
  }
  .file-name { margin: 0; font-size: var(--text-base); font-weight: 600; overflow-wrap: anywhere; }
  .file-meta { margin: 0; font-size: var(--text-xs); color: var(--color-text-secondary); }
  .hash-line { display: flex; flex-direction: column; gap: 2px; margin: var(--space-2) 0 0; }
  .hash-label { font-size: 10px; font-weight: 700; letter-spacing: 0.08em; color: var(--color-text-secondary); }
  .hash { font-family: var(--font-mono); font-size: 11px; line-height: 1.5; color: var(--color-text-primary); overflow-wrap: anywhere; user-select: all; }
  .run-download { align-self: flex-start; margin-top: var(--space-3); }
  /* configuração e o que foi trocado */
  .facts { display: grid; grid-template-columns: minmax(0, 3fr) minmax(0, 2fr); gap: var(--space-6); }
  .kv { display: grid; grid-template-columns: max-content minmax(0, 1fr); gap: var(--space-2) var(--space-5); margin: 0; font-size: var(--text-sm); }
  .kv dt { color: var(--color-text-secondary); }
  .kv dd { margin: 0; overflow-wrap: anywhere; }
  .zip-line { margin-top: var(--space-3); }
  .fp { margin-left: var(--space-2); }
  .detail-error { margin: 0; padding: var(--space-2) var(--space-3); border-radius: var(--radius-sm); font-size: var(--text-sm); background: color-mix(in srgb, var(--color-error) 10%, transparent); }
  .chips { display: flex; flex-wrap: wrap; gap: var(--space-2); margin: 0; padding: 0; list-style: none; }
  .chip { padding: 2px 8px; border: 1px solid var(--color-border); border-radius: 999px; font-size: var(--text-xs); }

  .list-foot { display: flex; justify-content: space-between; align-items: center; gap: var(--space-3); margin-top: var(--space-4); flex-wrap: wrap; }
  .local-only p { margin: 0 0 var(--space-3); font-size: var(--text-sm); color: var(--color-text-secondary); }
  .command { margin: 0; padding: var(--space-3); overflow-x: auto; border-radius: var(--radius-sm); background: color-mix(in srgb, var(--color-border) 40%, transparent); font-size: var(--text-xs); }

  .mono { font-family: var(--font-mono); }
  .dim { color: var(--color-text-secondary); }
  .small { font-size: var(--text-xs); }
  .accent { color: var(--color-accent); }
  .no-data { margin: 0; font-size: var(--text-sm); color: var(--color-text-secondary); }
  .empty { display: flex; align-items: center; justify-content: center; padding: var(--space-16); }
  .error-box { background: color-mix(in srgb, var(--color-error) 8%, transparent); }
  .error-box p { margin: 0; }
  .spinner {
    width: 32px; height: 32px; border-radius: 50%;
    border: 2px solid var(--color-border); border-top-color: var(--color-accent);
    animation: spin 0.8s linear infinite;
  }
  .small-spinner { width: 18px; height: 18px; }
  @keyframes spin { to { transform: rotate(360deg); } }
  @keyframes fade-up { from { opacity: 0; transform: translateY(8px); } to { opacity: 1; transform: none; } }

  @media (max-width: 640px) {
    .hbar { grid-template-columns: 96px minmax(0, 1fr) 48px; }
    .run-file { max-width: 140px; }
    /* the detail stays in the visible part of the table, one block under the other:
       the width is the table's scroll box (page padding, card padding, cell padding) */
    .run-detail { position: sticky; left: 0; width: calc(100vw - 8.5rem); }
    .flow, .facts { grid-template-columns: minmax(0, 1fr); }
    .flow-arrow { justify-self: center; transform: rotate(90deg); }
  }
  @media (max-width: 480px) {
    .run-detail { width: calc(100vw - 6.5rem); }
  }
  @media (prefers-reduced-motion: reduce) {
    .chevron { transition: none; }
    .kpi-card, .spinner { animation: none; }
  }
</style>
