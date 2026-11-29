-- The Hebrew PDF keeps its existing RTL typography and numbering. Only the
-- cross-chapter Markdown links need conversion to internal Pandoc targets.
local chapter_links = dofile(pandoc.path.join({pandoc.path.directory(PANDOC_SCRIPT_FILE), '..', 'book_chapter_links.lua'}))

return {
  { Pandoc = chapter_links.collect },
  { Link = chapter_links.Link },
}
