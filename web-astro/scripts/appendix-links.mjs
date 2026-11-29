import assert from 'node:assert/strict';
import { readFileSync, writeFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { createMarkdownProcessor } from '@astrojs/markdown-remark';
import remarkMath from 'remark-math';
import rehypeKatex from 'rehype-katex';
import { bookMarkdown, bookFootnotes } from '../src/lib/book-markdown.mjs';
import editions from '../src/lib/editions.json' with { type: 'json' };

const root = new URL('../../', import.meta.url);
const processor = await createMarkdownProcessor({
  syntaxHighlight: false,
  remarkPlugins: [remarkMath, bookMarkdown],
  rehypePlugins: [bookFootnotes, [rehypeKatex, { strict: false }]],
});
const cache = new Map();

export async function documentHeadings(edition, document) {
  const file = new URL(`${edition.directory}/${document}${edition.suffix}.md`, root);
  if (!cache.has(file.href)) {
    const rendered = await processor.render(readFileSync(file, 'utf8'), { fileURL: file });
    // The book pipeline removes the source H1; remark adds a footnotes heading.
    cache.set(file.href, rendered.metadata.headings.filter(({ slug }) => slug !== 'footnote-label'));
  }
  return cache.get(file.href);
}

export function appendixSource(edition) {
  const file = new URL(`${edition.directory}/afterword${edition.suffix}.md`, root);
  const markdown = readFileSync(file, 'utf8');
  const headings = [...markdown.matchAll(/^## .+$/gm)];
  assert.equal(headings.length, 3, `${edition.directory}: missing updates appendix`);
  const start = headings.at(-1).index;
  const footnote = markdown.slice(start).search(/^\[\^[^\]]+\]:/m);
  assert.ok(footnote > 0, `${edition.directory}: appendix must precede trailing notes`);
  return { file, markdown, start, end: start + footnote, text: markdown.slice(start, start + footnote) };
}

export function chapterLinks(markdown) {
  return [...markdown.matchAll(/\]\((chapter(\d+)(?:\.[a-z]+)?\.md)#([^\s)]+)\)/g)].map((match) => ({
    url: `${match[1]}#${match[3]}`,
    document: `chapter${match[2]}`,
    slug: match[3],
  }));
}

// Fourteen editions predate the Chinese Chapter 10 reorganization in 470d7d72.
// These are exact, zero-based heading positions (excluding H1) in 470d7d72^,
// whose depth sequence is checked before using them. Do not synchronize whole
// chapters just to add navigation. Only context economics lacks an exact target;
// each affected appendix explicitly explains its closest-discussion fallback.
const previousChapter10Depths = [2, 3, 3, 2, 2, 2, 3, 3, 3, 4, 4, 4, 4, 4, 3, 3, 3, 2, 3, 3, 3, 3, 3, 3, 2, 3, 3, 3, 3, 3, 3, 2, 2];
const previousChapter10Indices = {
  '上下文经济学': 3, // 多 Agent 何时优于单 Agent (context-cost discussion)
  'agent-间的通信与控制': 7,
  '提议者审核者范式': 10,
  '专家小组模式': 13,
  '管理者模式集中分派与跨任务决策': 14,
};

export async function expectedAppendixLinks(edition) {
  const chinese = editions['zh-CN'];
  const links = chapterLinks(appendixSource(chinese).text);
  assert.equal(links.length, 17);
  const result = [];
  for (const link of links) {
    const original = await documentHeadings(chinese, link.document);
    const translated = await documentHeadings(edition, link.document);
    let index = original.findIndex(({ slug }) => slug === link.slug);
    assert.notEqual(index, -1, `Chinese source target is missing: ${link.url}`);
    let fallback = false;
    const sameShape = JSON.stringify(original.map(({ depth }) => depth)) === JSON.stringify(translated.map(({ depth }) => depth));
    if (!sameShape && link.document === 'chapter10') {
      assert.deepEqual(translated.map(({ depth }) => depth), previousChapter10Depths, `${edition.directory}: unexpected Chapter 10 outline`);
      index = previousChapter10Indices[link.slug];
      assert.notEqual(index, undefined, `No historical position for ${link.url}`);
      fallback = link.slug === '上下文经济学';
    } else {
      assert.ok(sameShape, `${edition.directory}/${link.document}: cannot map different outlines`);
    }
    // The slug is from this exact occurrence in the full compiled document,
    // not slug(heading.text): repeated translated headings have distinct IDs.
    const target = translated[index];
    result.push({
      document: link.document,
      slug: target.slug,
      title: target.text,
      index,
      fallback,
      url: `${link.document}${edition.suffix}.md#${target.slug}`,
    });
  }
  return result;
}

async function main() {
  const write = process.argv.includes('--write');
  let checked = 0;
  for (const [locale, edition] of Object.entries(editions)) {
    const appendix = appendixSource(edition);
    const actual = chapterLinks(appendix.text);
    const expected = await expectedAppendixLinks(edition);
    assert.deepEqual(actual.map(({ document }) => document), expected.map(({ document }) => document), `${locale}: appendix chapter links changed order or count`);
    if (write) {
      let index = 0;
      const text = appendix.text.replace(/\]\(chapter\d+(?:\.[a-z]+)?\.md#[^\s)]+\)/g, () => `](${expected[index++].url})`);
      writeFileSync(appendix.file, appendix.markdown.slice(0, appendix.start) + text + appendix.markdown.slice(appendix.end));
    } else {
      assert.deepEqual(actual.map(({ url }) => url), expected.map(({ url }) => url), `${locale}: run node scripts/appendix-links.mjs --write to map source links`);
    }
    const fallback = expected.find((link) => link.fallback);
    if (fallback) console.log(`${locale}: context-economics fallback → ${fallback.title} (${fallback.url})`);
    checked += expected.length;
  }
  console.log(`${write ? 'Mapped' : 'Verified'} ${checked} appendix chapter links across ${Object.keys(editions).length} editions.`);
}

if (process.argv[1] && fileURLToPath(import.meta.url) === process.argv[1]) await main();
