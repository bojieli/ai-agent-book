import { withBase } from './site-path.mjs';
import { availableDocuments, documentPath, documentTitle } from './reader-documents.mjs';
import { editions, translator, type Locale } from './i18n';
import type { MarkdownInstance } from 'astro';

// Use the same compiled Markdown and heading slugs for navigation and pages.
// In particular an appendix entry must use its translated heading's real slug,
// including any collision suffix, rather than a separately guessed identifier.
export const documentSources = import.meta.glob<MarkdownInstance<Record<string, unknown>>>(
  [
    '../../../book*/chapter*.md',
    '../../../book*/introduction*.md',
    '../../../book*/afterword*.md',
  ],
  { eager: true },
);

export function getDocument(locale: Locale, document: string) {
  const edition = editions[locale];
  const source = documentSources[`../../../${edition.directory}/${document}${edition.suffix}.md`];
  if (!source) throw new Error(`Missing ${locale} reader document: ${document}`);
  return source;
}

export const repo = 'https://github.com/bojieli/ai-agent-book';
const descriptions = [
  'The model, the context, the tools—and the loop that brings them together.',
  'Build the working context that makes an agent effective.',
  'Connect agents to what they know and what they remember.',
  'Give agents reliable interfaces to act on the world.',
  'Use code as a tool for creating new capabilities.',
  'Extend agents across voice, vision, interfaces, and time.',
  'Measure behavior, compare systems, and learn from failures.',
  'Understand how supervised learning and reinforcement learning shape models.',
  'Turn execution experience into lasting improvements.',
  'Coordinate agents, share context, and divide complex work.',
];

export function getBook(locale: Locale, document = 'chapter1') {
  const edition = editions[locale];
  const t = translator(locale);
  const documents = availableDocuments.map((id) => {
    const source = getDocument(locale, id);
    const number = /^chapter(\d+)$/.test(id) ? Number(id.slice(7)) : undefined;
    return {
      id,
      number,
      label: number ? String(number).padStart(2, '0') : '',
      kind: number ? '' : t(id === 'introduction' ? 'Preface' : 'Afterword'),
      title: documentTitle(source.rawContent()),
      description: number ? t(descriptions[number - 1]) : '',
      href: withBase(documentPath(edition, id)),
      external: false,
    };
  });
  const afterword = getDocument(locale, 'afterword');
  // The updates appendix is the final level-2 section of each afterword.
  const appendixHeading = afterword.getHeadings().filter(({ depth, slug }) => depth === 2 && slug !== 'footnote-label').at(-1);
  if (!appendixHeading) throw new Error(`Missing ${locale} afterword appendix`);
  const appendix = {
    id: 'appendix',
    number: undefined,
    label: '',
    kind: t('Appendix'),
    title: appendixHeading.text,
    description: '',
    href: `${documents.at(-1)!.href}#${appendixHeading.slug}`,
    external: false,
  };
  const contents = [...documents, appendix];
  const index = documents.findIndex(({ id }) => id === document);
  if (index === -1) throw new Error(`Unknown reader document: ${document}`);
  const current = documents[index];
  const source = getDocument(locale, document).rawContent();
  // CJK prose has no spaces between words; estimate characters and Latin words separately.
  const cjk = source.match(/[぀-ヿ㐀-鿿가-힯]/g)?.length ?? 0;
  const words = source.replace(/[぀-ヿ㐀-鿿가-힯]/g, ' ').split(/\s+/).filter(Boolean).length;
  const readingMinutes = Math.max(1, Math.ceil(cjk / 400 + words / 220));
  return {
    documents,
    contents,
    current,
    previous: documents[index - 1],
    next: documents[index + 1],
    startPath: documents[0].href,
    readingMinutes,
  };
}
