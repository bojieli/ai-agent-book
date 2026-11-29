import { availableChapters } from './available-chapters.mjs';

// Stable source names double as page identities. Chapter URLs and saved reading
// positions keep their original keys; front/back matter is not Chapter 0 or 11.
export const availableDocuments = [
  'introduction',
  ...availableChapters.map((number) => `chapter${number}`),
  'afterword',
];

export function documentPath(edition, document) {
  return `/${edition.directory}/${document}${edition.suffix}/`;
}

export function documentTitle(markdown) {
  // Pandoc's heading attribute is print metadata, not part of the web title.
  const title = markdown.match(/^#\s+(.+)$/m)?.[1] ?? '';
  return title.replace(/\s*\{\.unnumbered\}\s*$/, '');
}
