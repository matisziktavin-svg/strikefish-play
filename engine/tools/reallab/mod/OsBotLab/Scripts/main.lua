local dir = debug.getinfo(1, "S").source:sub(2):match("^(.*[/\\])")
local root = dir .. "../"
local inbox, outbox = root .. "inbox.txt", root .. "outbox.txt"
LAB = LAB or {}
LAB.root = root
for _, path in ipairs({inbox, outbox}) do
    local f = io.open(path, "wb")
    if f then f:close() end
end
local offset = 0
local inFile, outFile
local gi
function LAB.online()
    local ok, on = pcall(function()
        if not gi or not gi:IsValid() then gi = FindFirstOf("PMGameInstance") end
        if not gi or not gi:IsValid() then return false end
        local mode = StaticFindObject("/Script/Engine.Default__GameplayStatics"):GetGameMode(gi)
        if not mode or not mode:IsValid() then return true end
        local pc = StaticFindObject("/Script/Prometheus.Default__PMGameplayStatics"):GetLocalPMPlayerControllerGame(gi)
        if not pc or not pc:IsValid() then return false end
        return not (pc:HasAuthority() and pc:IsInPracticeGameMode())
    end)
    return not ok or on
end
function LAB.reply(id, ok, text)
    outFile = outFile or io.open(outbox, "ab")
    if not outFile then return end
    text = tostring(text):gsub("\r", ""):gsub("\n", "\\n")
    outFile:write(id, "\t", ok and "ok" or "err", "\t", text, "\n")
    outFile:flush()
end
local ESC = {["\\n"] = "\n", ["\\r"] = "\r", ["\\\\"] = "\\"}
local function run(what, rest)
    if LAB.online() then error("offline only: this is not the local practice world", 0) end
    local chunk, why
    if what == "run" then chunk, why = load((rest:gsub("\\[nr\\]", ESC)), "=inbox") else chunk, why = loadfile(rest) end
    if not chunk then error(why, 0) end
    local result = chunk()
    if result == nil then return "" end
    return result
end
LoopInGameThreadWithDelay(15, function()
    if not inFile then
        inFile = io.open(inbox, "rb")
        if not inFile then return end
        inFile:setvbuf("no")
    end
    local size = inFile:seek("end")
    if size == offset then return end
    if size < offset then offset = 0 end
    inFile:seek("set", offset)
    local text = inFile:read("a")
    local consumed = 0
    for line, finish in text:gmatch("([^\n]*)\n()") do
        consumed = finish - 1
        local id, what, rest = line:gsub("\r$", ""):match("^(%S+)%s+(%a+)%s+(.+)$")
        if id and (what == "exec" or what == "run") then
            local ok, result = pcall(run, what, rest)
            LAB.reply(id, ok, result)
        end
    end
    offset = offset + consumed
end)
LoopInGameThreadAfterFrames(1, function()
    local fn = LAB.onFrame
    if not fn or LAB.online() then return end
    local ok, err = pcall(fn)
    if not ok then
        LAB.onFrame = nil
        LAB.reply("frame", false, err)
    end
end)
LoopInGameThreadWithDelay(1000, dofile(dir .. "release.lua"))
print("[OsBotLab] loaded\n")
