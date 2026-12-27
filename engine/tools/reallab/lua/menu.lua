local X = LABX
local valid = X.valid
local W, H = 780, 520
local INK, WHITE = {R = .02, G = .03, B = .06, A = 1}, {R = 1, G = 1, B = 1, A = 1}
local TILE, LIT, GO = {R = .16, G = .20, B = .32, A = 1}, {R = 1, G = .32, B = .55, A = 1}, {R = .10, G = .62, B = .42, A = 1}
local function new(kind, parent) return StaticConstructObject(StaticFindObject("/Script/UMG." .. kind), parent) end
local function put(root, o, x, y, w, h, z)
    local s = root:AddChildToCanvas(o)
    s:SetPosition({X = x, Y = y}); s:SetSize({X = w, Y = h}); s:SetZOrder(z)
    return o
end
local function text(parent, words, size, color)
    local t = new("TextBlock", parent)
    local f = t.Font
    f.Size = size
    t:SetFont(f)
    t:SetText(FText(words))
    t:SetColorAndOpacity({SpecifiedColor = color, ColorUseRule = 0})
    t:SetVisibility(3)
    return t
end
local function whole(panel, o, z)
    local s = panel:AddChildToCanvas(o)
    s:SetAnchors({Minimum = {X = 0, Y = 0}, Maximum = {X = 1, Y = 1}})
    s:SetOffsets({Left = 0, Top = 0, Right = 0, Bottom = 0}); s:SetZOrder(z)
    return o
end
local function paint()
    local m = X.mn
    for r, row in ipairs(m.spec.rows) do
        for i, b in ipairs(m.cells[r]) do b:SetBackgroundColor(i == row.at and LIT or TILE) end
    end
    local a, b = m.spec.rows[1], m.spec.rows[2]
    local odd = m.spec.warn and m.spec.warn[a.options[a.at] .. "/" .. b.options[b.at]]
    m.note:SetText(FText(odd and m.spec.warning or ""))
end
function X.menuClose()
    local m = X.mn
    if not m then return "no menu" end
    if LAB.onFrame == m.tick then LAB.onFrame = nil end
    for _, o in ipairs({m.root, m.shade, m.blocker}) do if valid(o) then o:RemoveFromParent() end end
    if valid(m.pc) then
        m.pc:SetIgnoreMoveInput(false)
        for slot = 1, 5 do m.pc:SetAbilityInputEnabled(slot, true) end
    end
    X.mn = nil
    return "closed"
end
function X.menuOpen(spec)
    X.menuClose()
    local c, ui = assert(X.ctx()), FindFirstOf("OdyUIRouter")
    if not c.practice then return "not in practice" end
    if not (valid(ui) and valid(ui.MenuPanel)) then return "the game's screen is not ready" end
    local m = {spec = spec, pc = c.pc, cells = {}, buttons = {}, helps = {}, latch = true}
    X.mn = m
    m.shade = whole(ui.MenuPanel, new("Border", ui), 4000)
    m.shade:SetBrushColor({R = .01, G = .015, B = .03, A = .55}); m.shade:SetVisibility(3)
    m.blocker = whole(ui.MenuPanel, new("Button", ui), 4001)
    m.blocker:SetRenderOpacity(0)
    m.root = new("CanvasPanel", ui)
    local s = ui.MenuPanel:AddChildToCanvas(m.root)
    s:SetAnchors({Minimum = {X = .5, Y = .5}, Maximum = {X = .5, Y = .5}}); s:SetAlignment({X = .5, Y = .5})
    s:SetPosition({X = 0, Y = 0}); s:SetSize({X = W, Y = H}); s:SetZOrder(4002)
    local back = put(m.root, new("Border", m.root), 0, 0, W, H, 0)
    back:SetBrushColor({R = .035, G = .045, B = .085, A = .97}); back:SetVisibility(3)
    local function button(x, y, w, h, words, size, color, run)
        local b = put(m.root, new("Button", m.root), x, y, w, h, 2)
        b:SetBackgroundColor(color)
        b:SetContent(text(b, words, size, WHITE))
        m.buttons[#m.buttons + 1] = {b = b, run = run}
        return b
    end
    put(m.root, text(m.root, spec.title, 26, WHITE), 36, 24, W - 72, 40, 1)
    put(m.root, text(m.root, spec.news or "", 14, LIT), 36, 66, W - 72, 24, 1)
    for r, row in ipairs(spec.rows) do
        local y = 60 + r * 74
        put(m.root, text(m.root, row.label, 16, WHITE), 36, y + 12, 170, 30, 1)
        if row.help then
            local q = put(m.root, new("Button", m.root), 166, y + 11, 26, 26, 2)
            q:SetBackgroundColor(TILE)
            q:SetContent(text(q, "?", 13, WHITE))
            local box = put(m.root, new("Border", m.root), 36, 336, W - 72, 50, 6)
            box:SetBrushColor({R = .10, G = .13, B = .22, A = 1})
            local words = text(box, row.help, 12, WHITE)
            words:SetAutoWrapText(true)
            box:SetContent(words); box:SetVisibility(1)
            m.helps[#m.helps + 1] = {q = q, box = box, on = false}
        end
        m.cells[r] = {}
        local w = (W - 72 - 170) / #row.options
        for i, o in ipairs(row.options) do
            m.cells[r][i] = button(206 + (i - 1) * w, y, w - 10, 48, o, 16, TILE, function() row.at = i; paint() end)
        end
    end
    m.note = put(m.root, text(m.root, "", 14, {R = 1, G = .8, B = .3, A = 1}), 36, 352, W - 72, 24, 1)
    button(W / 2 - 150, 390, 300, 60, spec.start, 20, GO, function() m.done = true end)
    put(m.root, text(m.root, spec.foot or "", 12, {R = .7, G = .75, B = .85, A = 1}), 36, 474, W - 72, 24, 1)
    paint()
    c.pc:SetIgnoreMoveInput(true)
    for slot = 1, 5 do c.pc:SetAbilityInputEnabled(slot, false) end
    m.tick = function()
        local down
        for _, e in ipairs(m.buttons) do if valid(e.b) and e.b:IsPressed() then down = e break end end
        if down and not m.latch then down.run() end
        m.latch = down ~= nil
        for _, h in ipairs(m.helps) do
            local on = valid(h.q) and h.q:IsHovered()
            if on ~= h.on then h.on = on; h.box:SetVisibility(on and 3 or 1) end
        end
    end
    LAB.onFrame = m.tick
    return "ok"
end
function X.menuRead()
    local m = X.mn
    if not m or not valid(m.root) then return X.json({open = false}) end
    local at = {}
    for i, row in ipairs(m.spec.rows) do at[i] = row.at end
    return X.json({open = true, done = m.done or false, at = at})
end
return "menu ready"
