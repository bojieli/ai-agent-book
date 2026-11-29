-- Resolve chapterN[.locale].md links in a single Pandoc book. The web reader
-- uses GitHub heading IDs, while Pandoc's default IDs drop Tamil vowel marks,
-- Arabic diacritics, and some repeated hyphens. Keep existing print labels and
-- map the web ID for each exact heading occurrence to its actual Pandoc ID.
local M = {}
local sections, chapters = {}, {}

local function chapter_target(target)
  local number, suffix, rest = target:match('^chapter(%d+)([^/#?]*)%.md(.*)$')
  if not number or (suffix ~= '' and not suffix:match('^%.[a-z]+$')) then return nil end
  return tonumber(number), rest
end
M.chapter_target = chapter_target

local function web_slug(header)
  -- Let Pandoc's GFM identifier implementation handle Unicode and punctuation;
  -- reparsing a heading preserves inline code/emphasis rather than guessing
  -- from a string or trying to implement Unicode categories in Lua patterns.
  local heading = pandoc.Header(header.level, header.content)
  local markdown = pandoc.write(pandoc.Pandoc({heading}), 'markdown', {wrap_text = 'none'})
  return pandoc.read(markdown, 'markdown+gfm_auto_identifiers').blocks[1].identifier
end

function M.collect(doc)
  sections, chapters = {}, {}
  local input_chapters = {}
  for _, file in ipairs(PANDOC_STATE.input_files) do
    local number = chapter_target(pandoc.path.filename(file))
    if number then table.insert(input_chapters, number) end
  end
  local ordinal, current, used = 0, nil, {}
  doc:walk({Header = function(header)
    if header.level == 1 then
      current, used = nil, {}
      if not header.classes:includes('unnumbered') then
        ordinal = ordinal + 1
        current = input_chapters[ordinal] or ordinal
        chapters[current] = header.identifier
        sections[current] = {web = {}, print = {}}
      end
    elseif current then
      local base = web_slug(header)
      local slug, occurrence = base, 0
      while used[slug] do
        occurrence = occurrence + 1
        slug = base .. '-' .. occurrence
      end
      used[slug] = true
      sections[current].web[slug] = header.identifier
      sections[current].print[header.identifier] = header.identifier
    end
  end})
end

function M.Link(link)
  local number, rest = chapter_target(link.target)
  if not number then return nil end
  local anchor = rest:match('^#(.+)$')
  local target
  if anchor and sections[number] then
    target = sections[number].web[anchor] or sections[number].print[anchor]
  elseif rest == '' then
    target = chapters[number]
  end
  if target then
    link.target = '#' .. target
    return link
  end
end

return M
