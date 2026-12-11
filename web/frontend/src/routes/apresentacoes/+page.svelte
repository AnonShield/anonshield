<script lang="ts">
  import { t, type TranslationKey } from '#lib/i18n.js';

  type Talk = {
    id: string;
    href: string;
    short: string;            // the address as people type it
    external: boolean;        // served outside this app (its own Cloudflare Worker): a full page load, never the router
    date: TranslationKey;
    title: TranslationKey;
    work?: string;            // the thesis title, the same in every language
    what: TranslationKey;
    format: TranslationKey;
    pdf?: string;
    latest?: boolean;
  };

  // The two 3D presentations live only on anonshield.org, so the local image links there too.
  const talks: Talk[] = [
    {
      id: 'tool', href: 'https://anonshield.org/slides', short: 'anonshield.org/slides', external: true,
      date: 'talks.tool.date', title: 'talks.tool.title', what: 'talks.tool.what', format: 'talks.tool.format', latest: true,
    },
    {
      id: 'tcc2', href: 'https://anonshield.org/apresentacao-tcc2/', short: 'anonshield.org/apresentacao-tcc2', external: true,
      date: 'talks.tcc2.date', title: 'talks.tcc2.title', what: 'talks.tcc2.what', format: 'talks.tcc2.format',
      work: 'AnonShield e Modelos de Linguagem Locais: Memorização no Ajuste Fino e Leitura de Documentos em Dados de CSIRTs',
    },
    {
      id: 'tcc1', href: '/apresentacoes/tcc1', short: 'anonshield.org/apresentacoes/tcc1', external: false,
      date: 'talks.tcc1.date', title: 'talks.tcc1.title', what: 'talks.tcc1.what', format: 'talks.tcc1.format',
      work: 'AnonShield: Arquitetura Extensível e Escalável para Pseudonimização de Dados de Incidentes e Vulnerabilidades em CSIRTs',
      pdf: '/deck/AnonShield-slides.pdf',
    },
  ];

  type Pub = { title: string; url: string; venue: string; note?: TranslationKey; award?: boolean; authors: string };
  type Group = { id: string; heading: TranslationKey; items: Pub[] };

  // Titles and authors as the publishers list them; links checked on 11/12/2026.
  const groups: Group[] = [
    {
      id: 'tool', heading: 'talks.pubs.tool', items: [
        {
          title: 'AnonShield: Scalable On-Premise Pseudonymization for CSIRT Network Vulnerability Data',
          url: 'https://doi.org/10.5753/sbrc_estendido.2026.23154', venue: 'SBRC 2026', note: 'talks.pubs.track_tools', award: true,
          authors: 'Cristhian Kapelinski, Douglas Lautert, Beatriz Machado, Diego Kreutz, Isadora Garcia Ferrão',
        },
        {
          title: 'AnonLFI 2.0: Extensible Architecture for PII Pseudonymization in CSIRTs with OCR and Technical Recognizers',
          url: 'https://doi.org/10.5753/errc.2025.17784', venue: 'WRSeg 2025', note: 'talks.pubs.errc',
          authors: 'Cristhian Kapelinski, Douglas Lautert, Beatriz Machado, Diego Kreutz',
        },
        {
          title: 'Anonimização de Incidentes de Segurança com Reidentificação Controlada',
          url: 'https://sol.sbc.org.br/index.php/sbseg/article/view/36614', venue: 'SBSeg 2025', note: 'talks.pubs.anonlfi1',
          authors: 'Carolina Tompsen Bandel, João Pedro Ramires Esteves, Kalian Pereira Guerra, Leandro M. Bertholdo, Diego Kreutz, Rodrigo S. Miani',
        },
      ],
    },
    {
      id: 'studies', heading: 'talks.pubs.studies', items: [
        {
          title: 'Decomposing Memorization Reduction in Privacy-Preserving Fine-Tuning of SLMs for CSIRTs',
          url: 'https://doi.org/10.1007/978-3-032-39898-7_43', venue: 'BRACIS 2026', note: 'talks.pubs.main_track',
          authors: 'Cristhian Kapelinski, Diego Kreutz',
        },
        {
          title: 'Not All 4-bit Quantizers Are Equal: Deployment-Time Mitigation of PII Leakage in Fine-Tuned Small Language Models',
          url: 'https://doi.org/10.5753/sbseg.2026.28064', venue: 'SBSeg 2026', note: 'talks.pubs.full_paper',
          authors: 'Cristhian Kapelinski, Diego Kreutz',
        },
        {
          title: 'Reading Brazil: A Local Cost-versus-Accuracy Benchmark of Open OCR Engines on Brazilian Documents',
          url: 'https://doi.org/10.5753/eniac.2026.31378', venue: 'ENIAC 2026',
          authors: 'Cristhian Kapelinski, Aline Lunkes, Daniel Welfer, Dionatan Schmidt, Beatriz Machado, Diego Kreutz',
        },
      ],
    },
    {
      id: 'chapter', heading: 'talks.pubs.chapter', items: [
        {
          title: 'Inteligência Artificial aplicada à Resposta a Incidentes',
          url: 'https://books-sol.sbc.org.br/index.php/sbc/catalog/view/217/977/2106', venue: 'SBSeg 2026', note: 'talks.pubs.chapter_in',
          authors: 'Rodrigo Sanches Miani, Sebastião Alves de Jesus Filho, Diego Kreutz, Cristhian Kapelinski, Lourenço Alves Pereira Júnior, Sidnei Barbieri, Murray Evangelista de Souza',
        },
      ],
    },
    {
      id: 'uses', heading: 'talks.pubs.uses', items: [
        {
          title: 'LLMs e Engenharia de Prompt para Classificação Automatizada de Incidentes em SOCs',
          url: 'https://sol.sbc.org.br/index.php/sbseg_estendido/article/view/36789', venue: 'SBSeg 2025',
          authors: 'Severo et al.',
        },
        {
          title: 'On-Premise SLMs vs. Commercial LLMs: Prompt Engineering and Incident Classification in SOCs and CSIRTs',
          url: 'https://sol.sbc.org.br/index.php/errc/article/view/39193', venue: 'ERRC 2025',
          authors: 'Almeida et al.',
        },
      ],
    },
  ];

  const code: { label: TranslationKey; url: string }[] = [
    { label: 'talks.code.anonshield', url: 'https://github.com/AnonShield/anonshield' },
    { label: 'talks.code.anonlfi2', url: 'https://github.com/AnonShield/AnonLFI2.0' },
    { label: 'talks.code.vulnlab', url: 'https://github.com/AnonShield/LabVulnerabilities' },
    { label: 'talks.code.cta', url: 'https://doc-artefatos.github.io/sbrc2026/results.html' },
    { label: 'talks.code.memo', url: 'https://github.com/CristhianKapelinski/csirt-slm-memorization' },
    { label: 'talks.code.ocr', url: 'https://github.com/CristhianKapelinski/ocr-ptbr-benchmark' },
  ];
</script>

<svelte:head>
  <title>AnonShield · presentations and publications</title>
  <meta name="description" content="The three AnonShield presentations (the tool, the TCC II defense and the TCC I deck), what each one covers, and the papers, book chapter and artifacts of the research line." />
  <link rel="canonical" href="https://anonshield.org/apresentacoes" />
  <meta property="og:type" content="website" />
  <meta property="og:site_name" content="AnonShield" />
  <meta property="og:url" content="https://anonshield.org/apresentacoes" />
  <meta property="og:title" content="AnonShield · presentations and publications" />
  <meta property="og:description" content="The three AnonShield presentations and the publications of the research line." />
  <meta property="og:image" content="https://anonshield.org/og-slides.jpg" />
  <meta name="twitter:card" content="summary_large_image" />
</svelte:head>

<section class="talks-page">
  <header class="t-head">
    <p class="section-label">{$t('talks.label')}</p>
    <h1 class="t-title">{$t('talks.title')}</h1>
    <p class="t-sub">{$t('talks.sub')}</p>
  </header>

  <div class="talks">
    {#each talks as k (k.id)}
      <article class="talk" class:latest={k.latest} data-talk={k.id}>
        <p class="talk-meta">
          <span class="talk-date">{$t(k.date)}</span>
          {#if k.latest}<span class="talk-tag">{$t('talks.latest')}</span>{/if}
        </p>
        <h2 class="talk-title">{$t(k.title)}</h2>
        {#if k.work}<p class="talk-work">{k.work}</p>{/if}
        <p class="talk-what">{$t(k.what)}</p>
        <p class="talk-format">{$t(k.format)}</p>
        <div class="talk-actions">
          {#if k.external}
            <a class="talk-open" href={k.href} data-sveltekit-reload data-sveltekit-preload-data="off">{$t('talks.open')} →</a>
          {:else}
            <a class="talk-open" href={k.href}>{$t('talks.open')} →</a>
          {/if}
          {#if k.pdf}<a class="talk-pdf" href={k.pdf} download>↓ {$t('slides.download')}</a>{/if}
          <code class="talk-url">{k.short}</code>
        </div>
      </article>
    {/each}
  </div>
  <p class="t-keys">{$t('talks.keys')}</p>

  <section class="pubs" aria-labelledby="pubs-title">
    <h2 class="section-title" id="pubs-title">{$t('talks.pubs.title')}</h2>
    <p class="pubs-sub">{$t('talks.pubs.sub')}</p>

    {#each groups as g (g.id)}
      <div class="pub-group" data-group={g.id}>
        <h3 class="pub-h">{$t(g.heading)}</h3>
        {#each g.items as p (p.url)}
          <a class="pub" href={p.url} target="_blank" rel="noopener noreferrer">
            <span class="pub-title">{p.title}</span>
            <span class="pub-venue">
              {p.note ? `${p.venue} · ${$t(p.note)}` : p.venue}{#if p.award}{' · '}<span class="pub-award">{$t('talks.pubs.best')}</span>{/if}{' ↗'}
            </span>
            <span class="pub-authors">{p.authors}</span>
          </a>
        {/each}
      </div>
    {/each}

    <div class="pub-group" data-group="code">
      <h3 class="pub-h">{$t('talks.pubs.code')}</h3>
      <div class="code-grid">
        {#each code as c (c.url)}
          <a class="code-link" href={c.url} target="_blank" rel="noopener noreferrer">
            <span class="pub-title">{$t(c.label)}</span>
            <span class="pub-venue">{c.url.replace(/^https:\/\//, '')} ↗</span>
          </a>
        {/each}
      </div>
    </div>
  </section>
</section>

<style>
  .talks-page {
    max-width: 960px; margin: 0 auto;
    padding: var(--space-12) var(--space-6) var(--space-16);
    display: flex; flex-direction: column; gap: var(--space-6);
  }

  .t-head { text-align: center; }
  .section-label {
    font-size: var(--text-xs); font-weight: 600; letter-spacing: 0.08em; text-transform: uppercase;
    color: var(--color-accent); margin: 0 0 var(--space-2);
  }
  .t-title {
    font-size: var(--text-2xl); font-weight: 800; letter-spacing: -0.02em;
    margin: 0 0 var(--space-2); color: var(--color-text-primary);
  }
  .t-sub { margin: 0 auto; max-width: 60ch; color: var(--color-text-secondary); font-size: var(--text-sm); }

  .talks { display: flex; flex-direction: column; gap: var(--space-4); }
  .talk {
    padding: var(--space-6);
    border: 1px solid var(--color-border); border-radius: var(--radius-md);
    background: var(--color-surface-raised);
  }
  .talk.latest { border-color: color-mix(in srgb, var(--color-accent) 55%, var(--color-border)); }
  .talk-meta {
    display: flex; align-items: center; gap: var(--space-3); margin: 0 0 var(--space-2);
    font-size: var(--text-xs); font-family: var(--font-mono); color: var(--color-text-secondary);
  }
  .talk-tag {
    padding: 2px var(--space-2); border-radius: var(--radius-sm);
    background: color-mix(in srgb, var(--color-accent) 22%, transparent);
    color: var(--color-text-primary); font-family: var(--font-sans); font-weight: 600;
  }
  .talk-title {
    font-size: var(--text-xl); font-weight: 700; letter-spacing: -0.01em;
    margin: 0 0 var(--space-2); color: var(--color-text-primary);
  }
  .talk-work { margin: 0 0 var(--space-3); font-size: var(--text-sm); font-style: italic; color: var(--color-text-primary); }
  .talk-what { margin: 0 0 var(--space-2); font-size: var(--text-sm); line-height: 1.6; color: var(--color-text-secondary); }
  .talk-format { margin: 0 0 var(--space-4); font-size: var(--text-xs); color: var(--color-text-secondary); }

  .talk-actions { display: flex; flex-wrap: wrap; align-items: center; gap: var(--space-3); }
  .talk-open, .talk-pdf {
    display: inline-flex; align-items: center; gap: var(--space-2);
    padding: var(--space-2) var(--space-4); border-radius: var(--radius-sm);
    font-size: var(--text-sm); font-weight: 600; text-decoration: none;
    transition: background var(--duration-fast) var(--ease-out), border-color var(--duration-fast) var(--ease-out);
  }
  .talk-open { background: var(--color-accent); color: #fff; }
  .talk-open:hover { background: var(--color-accent-hover); color: #fff; }
  .talk-pdf { border: 1px solid var(--color-border); color: var(--color-text-primary); }
  .talk-pdf:hover { border-color: var(--color-accent); }
  .talk-open:focus-visible, .talk-pdf:focus-visible { outline: 2px solid var(--color-accent); outline-offset: 2px; }
  .talk-url { font-family: var(--font-mono); font-size: var(--text-xs); color: var(--color-text-secondary); overflow-wrap: anywhere; }

  .t-keys { margin: calc(var(--space-2) * -1) 0 0; text-align: center; font-size: var(--text-xs); color: var(--color-text-secondary); }

  .pubs { margin-top: var(--space-8); }
  .section-title {
    font-size: var(--text-xl); font-weight: 700; letter-spacing: -0.01em;
    margin: 0 0 var(--space-1); color: var(--color-text-primary);
  }
  .pubs-sub { margin: 0 0 var(--space-5); color: var(--color-text-secondary); font-size: var(--text-sm); }
  .pub-group { margin-bottom: var(--space-6); }
  .pub-h {
    font-size: var(--text-xs); font-weight: 600; letter-spacing: 0.06em; text-transform: uppercase;
    color: var(--color-text-secondary); margin: 0 0 var(--space-3);
  }
  .pub, .code-link {
    display: flex; flex-direction: column; gap: 2px;
    padding: var(--space-3);
    border: 1px solid var(--color-border); border-radius: var(--radius-sm);
    background: var(--color-surface-raised);
    text-decoration: none; margin-bottom: var(--space-2);
    transition: border-color var(--duration-fast) var(--ease-out), transform var(--duration-fast) var(--ease-out);
  }
  .pub:hover, .code-link:hover { border-color: var(--color-accent); transform: translateY(-1px); }
  .pub:focus-visible, .code-link:focus-visible { outline: 2px solid var(--color-accent); outline-offset: 2px; }
  .pub-title { color: var(--color-text-primary); font-size: var(--text-sm); font-weight: 500; }
  .pub-venue { color: var(--color-text-secondary); font-size: var(--text-xs); font-family: var(--font-mono); overflow-wrap: anywhere; }
  .pub-award { color: var(--color-warning); font-weight: 600; }
  .pub-authors { color: var(--color-text-secondary); font-size: var(--text-xs); }
  .code-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 0 var(--space-3); }

  @media (max-width: 640px) {
    .talks-page { padding: var(--space-8) var(--space-4) var(--space-12); }
    .talk { padding: var(--space-4); }
    .code-grid { grid-template-columns: 1fr; }
  }
  @media (prefers-reduced-motion: reduce) {
    .pub, .code-link, .talk-open, .talk-pdf { transition: none; }
  }
</style>
