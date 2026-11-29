-- Keep links to companion experiment directories usable outside the checkout.
-- In the Markdown sources, ../chapterN/... is correct relative to book-*/.
-- Those directories are not bundled into EPUB files, so make the links point
-- at the corresponding directory on GitHub before Pandoc packages the book.

-- Loaded on first use: the link-only unit tests call Link() outside Pandoc.
local chapter_links
local edition_directory = 'book'

local function shared()
  if not chapter_links then
    chapter_links = dofile(pandoc.path.join({
      pandoc.path.directory(PANDOC_SCRIPT_FILE), 'book_chapter_links.lua',
    }))
  end
  return chapter_links
end

local function collect(doc)
  shared().collect(doc)
  -- Builds pass relative files from the edition directory; tests may pass
  -- absolute paths. Keep unresolved links in their own source edition.
  for _, file in ipairs(PANDOC_STATE.input_files) do
    local directory = pandoc.path.filename(pandoc.path.directory(pandoc.path.normalize(file)))
    if directory == '.' or directory == '' then
      directory = pandoc.path.filename(pandoc.system.get_working_directory())
    end
    if directory == 'book' or directory:match('^book%-[%w-]+$') then
      edition_directory = directory
      break
    end
  end
end

local function Link(link)
  -- Links between chapter source files are valid in the repository, but the
  -- Markdown filenames are not packaged into an EPUB.  Point these links at
  -- the corresponding source file on GitHub so EPUBCheck does not reject a
  -- dangling resource (and readers can still follow the reference).
  local chapter_links = shared()
  local internal = chapter_links.Link(link)
  if internal then return internal end
  local chapter = chapter_links.chapter_target(link.target)
  if chapter then
    local chapter_file, chapter_suffix = link.target:match("^([^#?]+)(.*)$")
    if chapter_suffix == "" or chapter_suffix:match("^[#?]") then
      link.target = "https://github.com/bojieli/ai-agent-book/blob/main/" .. edition_directory .. "/" .. chapter_file .. chapter_suffix
      return link
    end
  end

  local chapter, remainder = link.target:match("^%.%./(chapter%d+)(.*)$")
  if chapter and (remainder == "" or remainder:match("^[/#?]")) then
    local project_path = chapter .. remainder
    local path, suffix = project_path:match("^([^?#]*)(.*)$")
    local clean_path = path:gsub("/+$", "")
    local is_file = clean_path:match("%.%w+$") ~= nil
    local type_path = is_file and "blob" or "tree"
    link.target = "https://github.com/bojieli/ai-agent-book/" .. type_path .. "/main/" .. clean_path .. suffix
    return link
  end
end

-- Collect every heading identifier first, then rewrite links against that set.
return {
  { Pandoc = function(doc) collect(doc) end },
  { Link = Link },
}
