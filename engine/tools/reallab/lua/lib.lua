LABX = LABX or {}
local X = LABX
function X.valid(o) return o ~= nil and o:IsValid() end
local valid = X.valid
function X.path(o) return valid(o) and o:GetFullName():match("^%S+ (.+)$") or nil end
function X.gp() return StaticFindObject("/Script/Engine.Default__GameplayStatics") end
function X.pms() return StaticFindObject("/Script/Prometheus.Default__PMGameplayStatics") end
function X.gi()
    if not X.light then return FindFirstOf("PMGameInstance") end
    if not valid(X.giKept) then X.giKept = FindFirstOf("PMGameInstance") end
    return X.giKept
end
local function enc(v, out)
    local t = type(v)
    if t == "nil" then out[#out + 1] = "null"
    elseif t == "boolean" then out[#out + 1] = v and "true" or "false"
    elseif t == "number" then
        if v ~= v or v == math.huge or v == -math.huge then out[#out + 1] = "null"
        elseif math.type(v) == "integer" then out[#out + 1] = tostring(v)
        else out[#out + 1] = string.format("%.6g", v) end
    elseif t == "string" then
        out[#out + 1] = '"' .. v:gsub('[%c"\\]', function(c)
            return string.format("\\u%04x", c:byte()) end) .. '"'
    elseif t == "table" then
        if #v > 0 or next(v) == nil then
            out[#out + 1] = "["
            for i = 1, #v do if i > 1 then out[#out + 1] = "," end enc(v[i], out) end
            out[#out + 1] = "]"
        else
            out[#out + 1] = "{"
            local first = true
            for k, x in pairs(v) do
                if not first then out[#out + 1] = "," end
                first = false
                enc(tostring(k), out); out[#out + 1] = ":"; enc(x, out)
            end
            out[#out + 1] = "}"
        end
    else out[#out + 1] = '"' .. tostring(v) .. '"' end
end
function X.json(v) local out = {} enc(v, out) return table.concat(out) end
function X.ctx()
    local gi = X.gi()
    if not valid(gi) then return nil, "no game instance" end
    local pc = X.pms():GetLocalPMPlayerControllerGame(gi)
    if not valid(pc) then return nil, "no player controller" end
    local gs, gm = X.gp():GetGameState(gi), X.gp():GetGameMode(gi)
    return {pc = pc, gs = gs, gm = gm, gi = gi, practice = pc:IsInPracticeGameMode(), authority = pc:HasAuthority(),
            phase = valid(gs) and gs.CurrentMatchPhase or nil}
end
function X.speed(s)
    local c, e = X.ctx()
    if not c then return e end
    if not (c.practice and c.authority) then return "not the local practice world" end
    X.gp():SetGlobalTimeDilation(c.pc, s)
    return X.gp():GetGlobalTimeDilation(c.pc)
end
function X.now(c) return X.gp():GetTimeSeconds(c.pc) end
function X.xyz(v) return {v.X, v.Y, v.Z} end
function X.characters(c)
    local out = {}
    for _, a in ipairs(FindAllOf("PMCharacter") or {}) do
        if valid(a) and not a:IsActorBeingDestroyed() and a:GetWorld():GetFullName() == c.pc:GetWorld():GetFullName() then
            out[#out + 1] = a
        end
    end
    return out
end
function X.core(c) local r = c.gs:GetCurrentRock() return valid(r) and r or nil end
function X.ensureCore(c)
    local r = X.core(c)
    if r then return r end
    c.gm:SpawnRockAtPosition({X = 600, Y = -800, Z = 60}); c.gs:ResetCachedActorMaps()
    return X.core(c)
end
function X.actorState(a)
    local s = {name = a:GetClass():GetFName():ToString(), p = X.xyz(a:K2_GetActorLocation()), v = X.xyz(a:GetVelocity()),
               yaw = a:K2_GetActorRotation().Yaw}
    local ps = a.PlayerState
    if valid(ps) then
        s.team = ps.AssignedTeam
        s.stun = ps:IsStunned()
        s.stag = ps.bStaggered
        local at = ps.AttributeSet
        if valid(at) then
            s.dmg, s.maxdmg, s.en = at.Damage.CurrentValue, at.MaxDamage.CurrentValue, at.Energy.CurrentValue
            pcall(function() s.maxen = at.MaxEnergy.CurrentValue end)
            s.spd, s.slow, s.res = at.FinalMoveSpeed.CurrentValue, at.SlowAmount.CurrentValue, at.KnockBackResistance.CurrentValue
            s.haste, s.xspd = at.HasteAmount.CurrentValue, at.ExtraMoveSpeed.CurrentValue
            pcall(function() s.pw = at.PowerStat.CurrentValue end)
            pcall(function() s.ah = at.AbilityHaste.CurrentValue end)
            pcall(function() s.sz = at.Size.CurrentValue end)
        end
        s.lp = ps.Level
        local okn, n = pcall(function() return #ps.EquippedTrainings end)
        s.nt = okn and n or nil
    end
    s.kbt = a:GetRemainingKnockBackDuration()
    s.dead = a:IsDead()
    s.key = X.keyOf and X.keyOf(a) or nil
    return s
end
X.THINGS = {Proj_Flay_Ludwig_C = "log", Proj_BarrageWall_C = "block", HV_SlamWall_C = "pillar",
            Proj_Volley_C = "thorn", Proj_BlinkShot_C = "shot",
            Proj_Blast_C = "blast", Proj_BigBlast_C = "bigblast",
            Proj_HomingMissile_C = "missile", Proj_BigRocket_C = "rocket"}
local THING_OF = {Proj_Flay_Ludwig_C = "C_StalwartProtector_C", Proj_BarrageWall_C = "C_StalwartProtector_C", HV_SlamWall_C = "C_StalwartProtector_C",
                  Proj_Volley_C = "C_TempoSniper_C", Proj_BlinkShot_C = "C_TempoSniper_C", Proj_Blast_C = "C_SpeedySkirmisher_C",
                  Proj_BigBlast_C = "C_SpeedySkirmisher_C", Proj_HomingMissile_C = "C_ChaoticRocketeer_C", Proj_BigRocket_C = "C_ChaoticRocketeer_C"}
local STRIKERS = {C_StalwartProtector_C = true, C_TempoSniper_C = true, C_SpeedySkirmisher_C = true, C_ChaoticRocketeer_C = true,
                  C_FlexibleBrawler_C = true, C_HulkingBeast_C = true}
function X.things(chars)
    local out, here = {}, nil
    if chars then
        here = {}
        for _, ch in ipairs(chars) do
            here[ch.name] = true
            if not STRIKERS[ch.name] then here = nil break end
        end
    end
    for cls, kind in pairs(X.THINGS) do
        for _, a in ipairs((not here or here[THING_OF[cls]]) and FindAllOf(cls) or {}) do
            if valid(a) and not a:IsActorBeingDestroyed() then
                local p = a:K2_GetActorLocation()
                if math.abs(p.X) + math.abs(p.Y) > 1 then
                    local who
                    pcall(function() local i = a:GetInstigator(); if valid(i) then who = X.keyOf(i) end end)
                    if who and who ~= "player" then
                        local v = a:GetVelocity()
                        out[#out + 1] = {k = kind, o = who, p = {p.X, p.Y}, v = {v.X, v.Y}, yaw = a:K2_GetActorRotation().Yaw,
                                         age = a:GetGameTimeSinceCreation()}
                    end
                end
            end
        end
    end
    return out
end
X.GIM_CLASSES = {"GTV_UnstableAnomaly_C", "GTV_TemporarySplitGateSpeedZone_C", "GTV_ActivationPad_C",
                 "GTV_SummerSplashBlast_C", "Terrain_Map_Drum_C", "Terrain_Map_Drum_Side_C", "TeleportVolume_C"}
function X.gimmicks(c)
    local g = X.gimCache
    local t = X.now(c)
    local world = c.pc:GetWorld():GetFullName()
    if not g or g.world ~= world or (t - g.t > 2 and not X.light) or t < g.t then
        g = {t = t, world = world, list = {}}
        local seen = {}
        for _, cls in ipairs(X.GIM_CLASSES) do
            for _, a in ipairs(FindAllOf(cls) or {}) do
                if valid(a) and not a:IsActorBeingDestroyed() then
                    local n = a:GetFName():ToString()
                    if not seen[n] then seen[n] = true; g.list[#g.list + 1] = {a = a, n = n} end
                end
            end
        end
        X.gimCache = g
    end
    local out = {}
    for _, e in ipairs(g.list) do
        if valid(e.a) then
            local r = {n = e.n}
            pcall(function() local v = e.a.Enabled; if type(v) == "boolean" then r.en = v end end)
            pcall(function() local v = e.a.bIsEnabled; if type(v) == "boolean" then r.en = v end end)
            pcall(function() local v = e.a.ServerRechargeTimeRemaining; if type(v) == "number" then r.rem = v end end)
            pcall(function() local v = e.a.OnCooldown; if type(v) == "boolean" then r.cd = v end end)
            pcall(function() local v = e.a.IsActivating; if type(v) == "boolean" then r.act = v end end)
            out[#out + 1] = r
        end
    end
    return out
end
local function light(c, lean)
    local s = {t = X.now(c), core = nil, chars = {}}
    X.names = {}
    local ok, e = pcall(function()
        local all = {}
        local function add(k)
            local a = X.bot(k)
            if a and not a:IsActorBeingDestroyed() then X.names[a:GetFullName()] = k; all[#all + 1] = a end
        end
        for k in pairs(X.bots) do if k ~= X.me then add(k) end end
        add(X.me)
        local core = X.core(c)
        if core then
            s.core = {p = X.xyz(core:K2_GetActorLocation()), v = X.xyz(core:GetVelocity())}
            local lh = core.LastCharacterToHitRock
            pcall(function() if valid(lh) then s.core.last = X.keyOf(lh) end end)
        end
        for _, a in ipairs(all) do s.chars[#s.chars + 1] = X.actorState(a) end
        if lean then return end
        pcall(function() s.bar = X.barrierStates(X.piecesKept) end)
        pcall(function() local gm = X.gimmicks(c); if #gm > 0 then s.gim = gm end end)
        pcall(function() s.th = X.things(s.chars) end)
        if X.OIA_READ then pcall(function() s.oia = X.oiaStacks(X.oiaKept) end) end
    end)
    X.names = nil
    if not ok then error(e, 0) end
    return s
end
function X.snapshot(c, lean)
    if X.light and X.me then return light(c, lean) end
    local s = {t = X.now(c), core = nil, chars = {}}
    local core = X.core(c)
    if core then
        s.core = {p = X.xyz(core:K2_GetActorLocation()), v = X.xyz(core:GetVelocity())}
        local lh = core.LastCharacterToHitRock
        pcall(function() if valid(lh) then s.core.last = X.keyOf(lh) end end)
    end
    for _, a in ipairs(X.characters(c)) do s.chars[#s.chars + 1] = X.actorState(a) end
    pcall(function() s.bar = X.barrierStates() end)
    pcall(function() local gm = X.gimmicks(c); if #gm > 0 then s.gim = gm end end)
    pcall(function() s.th = X.things() end)
    if X.OIA_READ then pcall(function() s.oia = X.oiaStacks() end) end
    return s
end
local OIA_TRN = "TRN_AvoidKnockoutGainSpeed_C"
local OIA_GE = "/Game/Prometheus/Blueprints/GameplayEffects/Trainings/GE_AvoidKnockOutGainSpeed.GE_AvoidKnockOutGainSpeed_C"
local function oiaOwned()
    local out = {}
    for _, t in ipairs(FindAllOf(OIA_TRN) or {}) do
        pcall(function()
            local ps = t:GetOwnerPlayerState()
            if not valid(ps) then return end
            local a = ps:GetPawn()
            local k = valid(a) and X.keyOf and X.keyOf(a) or nil
            if k and k ~= "player" then out[#out + 1] = {t = t, ps = ps, k = k} end
        end)
    end
    return out
end
function X.oiaStacks(kept)
    local out, owned = {}, kept or oiaOwned()
    if #owned == 0 then return out end
    local ge = StaticFindObject(OIA_GE)
    if not valid(ge) then return out end
    local lib = StaticFindObject("/Script/GameplayAbilities.Default__AbilitySystemBlueprintLibrary")
    for _, o in ipairs(owned) do
        pcall(function()
            if not valid(o.ps) then return end
            local asc = lib:GetAbilitySystemComponent(o.ps)
            if valid(asc) then out[o.k] = asc:GetGameplayEffectCount(ge, nil, true) end
        end)
    end
    return out
end
function X.oiaHolders() return oiaOwned() end
function X.oiaRoundReset(part)
    local n = 0
    for _, o in ipairs(oiaOwned()) do
        if pcall(function() if part == 1 then o.t:MatchPhaseChanged(7, 4) else o.t:MatchPhaseChanged(3, 5) end end) then n = n + 1 end
    end
    return n
end
X.TRN_ROUND = {
    {cls = "TRN_ResistFirstHit_C", part = 1, fn = "OnRoundEnded"},
    {cls = "TRN_HitStaggerEnemyCooldownReduction_C", part = 2, fn = "OnPlayerRespawned", ps = true},
    {cls = "TRN_HitStaggerEnemyCooldownReduction_C", part = 3, fn = "OnPlayerRespawned", ps = true},
}
function X.trnRoundReset(part)
    local out = {}
    for _, e in ipairs(X.TRN_ROUND) do
        if e.part == part then
            local ok, n = 0, 0
            for _, t in ipairs(FindAllOf(e.cls) or {}) do
                if valid(t) then
                    n = n + 1
                    local good = pcall(function()
                        if e.ps then
                            local ps = t:GetOwnerPlayerState()
                            t[e.fn](t, ps, true)
                        else
                            t[e.fn](t)
                        end
                    end)
                    if good then ok = ok + 1 end
                end
            end
            if n > 0 then out[#out + 1] = e.cls:gsub("^TRN_", ""):gsub("_C$", "") .. "." .. e.fn .. " " .. ok .. "/" .. n end
        end
    end
    return #out > 0 and table.concat(out, ", ") or "none"
end
function X.record(path, seconds, extra)
    local c = assert(X.ctx())
    if X.rec and X.rec.f then X.rec.f:close() end
    local f = assert(io.open(path, "wb"))
    local t0 = X.now(c)
    X.rec = {f = f, t0 = t0, stop = t0 + (seconds or 10), n = 0}
    LAB.onFrame = function()
        local r = X.rec
        if not r or not r.f then LAB.onFrame = nil return end
        local cc = X.ctx()
        if not cc then return end
        local s = X.snapshot(cc)
        if extra then extra(cc, s) end
        r.f:write(X.json(s), "\n")
        r.n = r.n + 1
        if s.t >= r.stop then r.f:close(); r.f = nil; LAB.onFrame = nil end
    end
    return "recording"
end
function X.recording() return X.rec ~= nil and X.rec.f ~= nil end
X.bots = X.bots or {}
function X.cd(name) return StaticFindObject("/Game/Prometheus/DataAssets/CharacterData/CD_" .. name .. ".CD_" .. name) end
function X.spawnBot(key, name, x, y, team)
    local c = assert(X.ctx())
    local cd = assert(X.cd(name), "no character data " .. name)
    local controller = c.gm:SpawnBot(cd, CreateInvalidObject(), {X = x, Y = y, Z = 62}, team or 2, {}, true, false)
    assert(valid(controller), "bot not spawned")
    controller:ConfirmChosenCharacter(cd, X.gi():GetDefaultSkinDataForCharacter(cd))
    X.bots[key] = {controller = controller, name = name}
    return X.path(controller)
end
function X.pawn()
    local c = X.ctx()
    local a = c and c.pc:GetCurrentCharacter() or nil
    return valid(a) and a or nil
end
function X.keyOf(a)
    local name = a:GetFullName()
    if X.names then return X.names[name] or "player" end
    if X.me then
        local p = X.pawn()
        if p and p:GetFullName() == name then return X.me end
    end
    for k, b in pairs(X.bots) do
        if valid(b.controller) then
            local x = b.controller:GetCurrentCharacter()
            if valid(x) and x:GetFullName() == name then return k end
        end
    end
    return "player"
end
function X.choose(name)
    local c = assert(X.ctx())
    local cd = assert(X.cd(name), "no character data " .. name)
    local ps = c.pc.PlayerState
    local now = ps:GetChosenCharacterData()
    if not valid(now) or now:GetFullName() ~= cd:GetFullName() then
        c.pc:PracticeModeRequestChosenCharacter_Server(cd)
        return "asked"
    end
    local a = X.pawn()
    local ready = a and valid(a.PlayerState) and a:IsFullyInitialized()
    return (ready and "ready " or "waiting ") .. tostring(ps.AssignedTeam) .. " " .. now:GetFName():ToString()
end
function X.sound(floor, want)
    local gi = FindFirstOf("PMGameInstance")
    if not valid(gi) then return "no game instance" end
    local now = gi:GetMasterVolumePercent()
    if want >= 0 then gi:SetMasterVolume(want) elseif now <= 0 then gi:SetMasterVolume(floor) end
    gi:SetMuteIfNotFocused(true)
    return string.format("%.0f%% (was %.0f%%)", gi:GetMasterVolumePercent(), now)
end
function X.countdown(n)
    if n > 0 and X.holding then X.holding.walk = true end
    local m = FindFirstOf("WBP_InGameMenu_PC_C")
    local w = valid(m) and m.WBP_FaceOffCountdown
    if not (w and valid(w)) then return "no countdown widget" end
    if n > 0 then
        m:ShowFaceOffCountdown()
        w:MatchPaseChanged(3, 4)
        w.TimerUpdateQueued = false
        w:UpdateTime(n)
    else
        w:MatchPaseChanged(4, 5)
    end
    return "ok"
end
local BOX_X, BOX_Y, BOX_W, BOX_H = 471.5, -1275, 546, 475
function X.inBox(x, y, r)
    local dx, dy = math.max(math.abs(x) - BOX_X, 0), y - BOX_Y
    if dy <= 0 then return x, y end
    local k = math.sqrt((dx / (BOX_W - r)) ^ 2 + (dy / (BOX_H - r)) ^ 2)
    if k <= 1 then return x, y end
    return x - (x < 0 and -1 or 1) * dx * (1 - 1 / k), BOX_Y + dy / k
end
function X.silence(on)
    return pcall(function()
        local pc = X.ctx().pc
        for slot = 1, 5 do pc:SetAbilityInputEnabled(slot, not on) end
    end)
end
local function stay(a, x, y)
    local p, v = a:K2_GetActorLocation(), a:GetVelocity()
    if math.abs(p.X - x) + math.abs(p.Y - y) > .5 or math.abs(v.X) + math.abs(v.Y) > 1 then X.place(a, x, y) end
end
function X.holdMe(x, y, cx, cy, r)
    X.holding = {walk = false}
    X.silence(true)
    LAB.onFrame = function()
        pcall(X.cdTick)
        pcall(function()
            local c = X.core(X.ctx())
            if c then stay(c, cx, cy); X.setVelocity(c, 0, 0) end
        end)
        pcall(function()
            local a = X.pawn()
            if not a then return end
            if not X.holding.walk then return stay(a, x, y) end
            pcall(X.walkMe)
            local p = a:K2_GetActorLocation()
            local nx, ny = X.inBox(p.X, p.Y, r or 46)
            if nx ~= p.X or ny ~= p.Y then a:K2_SetActorLocation({X = nx, Y = ny, Z = p.Z}, false, {}, true) end
        end)
    end
    return "held"
end
function X.bot(key)
    if X.me and key == X.me then return X.pawn() end
    local b = X.bots[key]
    if not b or not valid(b.controller) then return nil end
    local a = b.controller:GetCurrentCharacter()
    return valid(a) and a or nil
end
function X.removeBots()
    for k, b in pairs(X.bots) do
        if valid(b.controller) then
            local a = b.controller:GetCurrentCharacter()
            b.controller:SetLifeSpan(.01)
            if valid(a) then a:K2_DestroyActor() end
            b.controller:K2_DestroyActor()
        end
        X.bots[k] = nil
    end
end
function X.place(a, x, y, z)
    local m = a.CharacterMovement
    if valid(m) then m:StopMovementImmediately() end
    a:K2_SetActorLocation({X = x, Y = y, Z = z or a:K2_GetActorLocation().Z}, false, {}, true)
    if valid(m) then m:StopMovementImmediately() end
end
function X.setVelocity(a, vx, vy) a.CharacterMovement.Velocity = {X = vx, Y = vy, Z = 0} end
function X.face(a, dx, dy) a:K2_SetActorRotation({Pitch = 0, Yaw = math.deg(math.atan(dy, dx)), Roll = 0}, true) end
function X.resetCooldowns(a) a.PlayerState:ReduceAllCoolDownsBySeconds(86400, false) end
local function attribute(a, name, v)
    local at = a.PlayerState.AttributeSet
    local old = {BaseValue = at[name].BaseValue, CurrentValue = at[name].CurrentValue}
    at[name].BaseValue = v; at[name].CurrentValue = v
    pcall(function() at["OnRep_" .. name](at, old) end)
end
function X.heal(a) attribute(a, "Damage", 0) end
local HOLD_STEP, SPECIAL_SLOT = .1, 4
local function cdSlots(a)
    local ps, out = a.PlayerState, {}
    for i = 1, #ps.AbilityChargesInfos do
        local c = ps.AbilityChargesInfos[i]
        if c.Slot > 0 and valid(c.AbilityClass) then
            out[c.Slot] = out[c.Slot] or {}
            table.insert(out[c.Slot], c)
        end
    end
    return out
end
local function eachBot(fn)
    for k in pairs(X.bots) do local a = X.bot(k); if a then fn(k, a) end end
    if X.me and not X.bots[X.me] then local a = X.bot(X.me); if a then fn(X.me, a) end end
end
function X.cdHold()
    X.pup.queue, X.pup.wait, X.pup.pressed = {}, {}, X.pup.pressed or {}
    X.cds, X.cdNext = {}, 0
    eachBot(function(k, a)
        local s = {en = a.PlayerState.AttributeSet.Energy.CurrentValue, left = {}, re = {}, n = {}}
        for slot, list in pairs(cdSlots(a)) do
            s.left[slot] = X.cooldown(a, slot)
            for _, c in ipairs(list) do
                if c.MaxCharges > 1 then s.re[slot], s.n[slot] = c.CurrentRechargeTime, c.CurrentCharges end
            end
        end
        X.cds[k] = s
    end)
    return "ok"
end
local function cdPut(a, s)
    local ps = a.PlayerState
    for slot, list in pairs(cdSlots(a)) do
        local want, left = s.left[slot] or 0, X.cooldown(a, slot)
        for _, c in ipairs(list) do
            if c.MaxCharges > 1 and s.re[slot] then
                c.CurrentCharges, c.CurrentRechargeTime = s.n[slot], s.re[slot]
            end
        end
        if left > 0 and math.abs(left - want) > .02 then
            for _, c in ipairs(list) do ps:ReduceCoolDownForAbilityBySeconds(c.AbilityClass, want > 0 and left - want or 86400, true) end
        end
    end
end
function X.cdTick()
    if not X.cds or os.clock() < X.cdNext then return end
    X.cdNext = os.clock() + HOLD_STEP
    for k, s in pairs(X.cds) do pcall(function() local a = X.bot(k); if a then cdPut(a, s) end end) end
end
function X.cdDone()
    if not X.cds then return "none held" end
    local out = {}
    for k, s in pairs(X.cds) do
        local ok, e = pcall(function()
            local a = assert(X.bot(k), "gone")
            if X.equipped(k):find("TD_SpecialCooldownAfterRounds", 1, true) then s.left[SPECIAL_SLOT] = 0 end
            cdPut(a, s)
            if a.PlayerState.AttributeSet.Energy.CurrentValue ~= s.en then attribute(a, "Energy", s.en) end
            local t, off = {}, 0
            for slot = 1, 5 do
                local left = X.cooldown(a, slot)
                off = math.max(off, math.abs(left - (s.left[slot] or 0)))
                t[slot] = string.format("%.1f", left)
            end
            out[#out + 1] = k .. " " .. table.concat(t, "/") .. string.format(" en %.1f", s.en) .. (off > .15 and string.format(" OFF BY %.1f", off) or "")
        end)
        if not ok then out[#out + 1] = k .. " FAILED " .. tostring(e) end
    end
    X.cds = nil
    table.sort(out)
    return table.concat(out, ", ")
end
local function castTask(actor)
    if valid(X.task) then return X.task end
    local asset = '/Game/Prometheus/AI/BTT_HitTowardsEnemyGoal.BTT_HitTowardsEnemyGoal_C'
    local cls = StaticFindObject(asset)
    if not valid(cls) then cls = LoadAsset(asset) end
    X.task = StaticConstructObject(cls, actor)
    return X.task
end
function X.cast(actor, slot, dx, dy, target, dist)
    local p = actor:K2_GetActorLocation()
    local len = math.sqrt(dx * dx + dy * dy)
    local ux, uy = dx / len, dy / len
    dist = dist or len
    local ability = actor:GetAbilityCDOFromSlot(slot)
    local mode = valid(ability) and ability.InputCastType or 1
    local combo = 0
    actor.AbilityComboInfos:ForEach(function(k, v) if k:get() == slot then combo = v:get().CurrentComboCount end end)
    local data = castTask(actor).CastData
    data.CastOrigin = {X = p.X, Y = p.Y, Z = p.Z}
    data.NormalizedCastDirection = {X = ux, Y = uy, Z = 0}
    data.GlobalCastPosition = {X = p.X + ux * dist, Y = p.Y + uy * dist, Z = p.Z}
    data.AbilitySlot = slot
    data.InputEvent = mode == 0 and 2 or 1
    data.CurrentComboCount = combo
    data.bIsRecast = combo > 0
    return actor:AITryToActivateAbilityInSlot(slot, data, valid(target) and target or CreateInvalidObject())
end
function X.move(a, dx, dy)
    local len = math.sqrt(dx * dx + dy * dy)
    if len > 0 then a:AddMovementInput({X = dx / len, Y = dy / len, Z = 0}, 1, false) end
end
function X.probe(path, seconds, steps, every)
    local c = assert(X.ctx())
    local t0 = X.now(c)
    local done = {}
    X.record(path, seconds, function(cc, s)
        local t = s.t - t0
        for i, st in ipairs(steps or {}) do
            if not done[i] and t >= st.at then
                done[i] = true
                local ok, res = pcall(st.fn, cc, t)
                s.ev = s.ev or {}
                s.ev[#s.ev + 1] = {i = i, ok = ok, res = ok and res or tostring(res)}
            end
        end
        if every then every(cc, t) end
    end)
    return "probe started"
end
function LABX.cooldown(a, slot)
    local out = {}
    LABX.pms():GetRemainingCooldownForAbility(a.PlayerState, slot, out, out, out)
    return out.OutIsOnCooldown and out.OutRemainingSeconds or 0
end
function LABX.setEnergy(a, e) attribute(a, "Energy", e) end
X.SUBLEVEL = {AhtenCity = "MapAhtenCity", AtlasLab = "MapLab", DigitalWorld = "MapDigitalWorld", MusicStage = "MapMusicStage",
              NightMarket = "MapNightMarket", OniVillage = "MapOniVillage", SummerSplash = "MapSummerSplash",
              Obscura = "MapObscura", Drums = "MapDrums"}
function X.ofThisMap(cls)
    local wid, wname, sub = nil, "", nil
    pcall(function() local w = X.ctx().pc:GetWorld(); wid = w:GetAddress(); wname = w:GetFullName() end)
    for k, v in pairs(X.SUBLEVEL) do if wname:find("GameMap" .. k, 1, true) then sub = "/" .. v .. "." end end
    local live, mine = {}, {}
    for _, a in ipairs(FindAllOf(cls) or {}) do
        local ok, alive = pcall(function() return valid(a) and not a:IsActorBeingDestroyed() end)
        if ok and alive then
            live[#live + 1] = a
            local ok2, keep = pcall(function()
                local w = a:GetWorld()
                return w:GetAddress() == wid or (sub ~= nil and w:GetFullName():find(sub, 1, true) ~= nil)
            end)
            if ok2 and keep then mine[#mine + 1] = a end
        end
    end
    X.unfiltered = X.unfiltered or {}
    X.unfiltered[cls] = (#mine == 0 and #live > 0) or nil
    return #mine > 0 and mine or live
end
local function pieces() return X.ofThisMap("Terrain_Breakout_Base_C") end
function X.barrierPieces() return pieces() end
local function pieceUp(a)
    local ok, s, c, h = pcall(function() return a.TerrainBreakoutState, a:GetActorEnableCollision(), a.bHidden end)
    if not ok then return false, "?" end
    return s == 0 and c and not h, string.format("%d%s%s", s, c and "c" or "-", h and "-" or "v")
end
function X.barriersReset()
    local parts = {}
    for _, a in ipairs(pieces()) do
        pcall(function() a:TryResetBetweenRounds() end)
        local up, txt = pieceUp(a)
        if not up then
            pcall(function() a:SetTerrainBreakoutState(0) end)
            up = pieceUp(a)
            if not up then pcall(function() a:SetActorEnableCollision(true); a:SetActorHiddenInGame(false) end) end
            up, txt = pieceUp(a)
            txt = txt .. " fixed"
        end
        local team = "?"; pcall(function() team = tostring(a.AssignedTeam) end)
        parts[#parts + 1] = "t" .. team .. " " .. txt
    end
    table.sort(parts)
    return #parts .. " pieces: " .. table.concat(parts, ", ")
end
function X.reviveBots()
    local c = X.ctx()
    if not c or not valid(c.gm) then return "no game mode" end
    local function out()
        local t = {}
        for k, b in pairs(X.bots) do
            pcall(function()
                local a = valid(b.controller) and b.controller:GetCurrentCharacter() or nil
                if not valid(a) or a:IsDead() then t[#t + 1] = k end
            end)
        end
        if X.me then local a = X.pawn(); if not a or a:IsDead() then t[#t + 1] = X.me end end
        table.sort(t)
        return t
    end
    local before = out()
    local ok, e = pcall(function()
        c.gm:RespawnAllBots()
        if X.me then for _, k in ipairs(before) do if k == X.me then c.gm:RespawnAllPlayers() end end end
    end)
    if not ok then return "RespawnAllBots failed: " .. tostring(e) end
    if X.me then pcall(X.respawnsOff) end
    local after = out()
    local still = {}
    for _, k in ipairs(after) do still[k] = true end
    local back = {}
    for _, k in ipairs(before) do if not still[k] then back[#back + 1] = k end end
    return "revived " .. (#back > 0 and table.concat(back, ",") or "none")
        .. (#after > 0 and ("; still out " .. table.concat(after, ",")) or "")
end
function X.splashReset()
    local n = 0
    for _, a in ipairs(FindAllOf("GTV_ActivationPad_C") or {}) do
        if valid(a) and not a:IsActorBeingDestroyed() and pcall(function() a:ResetPad() end) then n = n + 1 end
    end
    for _, a in ipairs(FindAllOf("KOV_Box_Dynamic_C") or {}) do
        if valid(a) and not a:IsActorBeingDestroyed() and pcall(function() a:SetEnabled(false) end) then n = n + 1 end
    end
    return n
end
local function call(a, fn, ...)
    local args = {...}
    return pcall(function() local f = a[fn]; f(a, table.unpack(args)) end)
end
local function cv(a)
    local c, h = false, true
    pcall(function() c = a:GetActorEnableCollision() end)
    pcall(function() h = a.bHidden end)
    return (c and "c" or "-") .. (h and "-" or "v")
end
function X.gateState(a)
    local team, opening, far = "?", true, 9999
    pcall(function() team = tostring(a.GateTeam) end)
    pcall(function() opening = a.IsCurrentlyOpening end)
    pcall(function()
        local p, q = a:K2_GetActorLocation(), a.InitialLocation
        far = math.sqrt((p.X - q.X) ^ 2 + (p.Y - q.Y) ^ 2)
    end)
    return "t" .. team .. " " .. ((not opening and far < 5) and "shut" or string.format("OPEN(%.0f)", far)) .. " " .. cv(a)
end
local function closing(a)
    local yes = false
    pcall(function()
        local f, q = a.FinalLocation, a.InitialLocation
        yes = a.IsCurrentlyOpening and math.abs(f.X - q.X) + math.abs(f.Y - q.Y) < 5
    end)
    return yes
end
X.gateClosing = closing
function X.gateHold()
    local n = 0
    for _, a in ipairs(X.ofThisMap("Terrain_MovingGoalWall_C")) do
        if closing(a) and call(a, "MatchPhaseChanged", 4, 3) then n = n + 1 end
    end
    return n
end
function X.gateStates()
    local g = {}
    for _, a in ipairs(X.ofThisMap("Terrain_MovingGoalWall_C")) do g[#g + 1] = X.gateState(a) end
    table.sort(g)
    return "gates " .. #g .. (#g > 0 and (": " .. table.concat(g, ", ")) or "")
end
function X.roundReset(part)
    local gates = X.ofThisMap("Terrain_MovingGoalWall_C")
    local pads = X.ofThisMap("GTV_ActivationPad_C")
    local ctl = X.ofThisMap("TeleportVolumeController_C")
    local wells = X.ofThisMap("GTV_UnstableAnomaly_C")
    local koz = X.ofThisMap("KOV_Box_Dynamic_C")
    local bad = {}
    local function each(list, fn, a1, a2, alt)
        for _, a in ipairs(list) do
            if not call(a, fn, a1, a2) and not (alt and alt(a)) then bad[#bad + 1] = fn end
        end
    end
    local gaia = function(new)
        return function(a)
            return pcall(function() a:DisableEnabledTeleporters(); if new == 4 then a:EnableRandomTeleporter() end end)
        end
    end
    if part ~= 2 then
        each(gates, "MatchPhaseChanged", 5, 7)
        each(pads, "OnMatchPhaseChanged", 5, 7)
        each(ctl, "On Match Phase Changed", 5, 7, gaia(7))
        X.barsPart1 = X.barriersReset()
        each(ctl, "On Match Phase Changed", 7, 4, gaia(4))
        X.badPart1 = bad
        if part == 1 then return X.barsPart1 end
    end
    if part == 2 then for _, f in ipairs(X.badPart1 or {}) do bad[#bad + 1] = f end end
    X.badPart1 = nil
    local bars = X.barsPart1 or "?"
    if part == 2 then
        local parts = {}
        for _, a in ipairs(pieces()) do
            local _, txt = pieceUp(a)
            local team = "?"; pcall(function() team = tostring(a.AssignedTeam) end)
            parts[#parts + 1] = "t" .. team .. " " .. txt
        end
        table.sort(parts)
        bars = #parts .. " pieces: " .. table.concat(parts, ", ")
    end
    each(gates, "MatchPhaseChanged", 4, 3)
    each(wells, "OnMatchPhseChanged", 4, 3)
    each(koz, "OnMatchPhseChanged", 4, 3)
    each(gates, "MatchPhaseChanged", 3, 5)
    each(wells, "OnMatchPhseChanged", 3, 5)
    local out = {"barriers " .. bars}
    local g = {}
    for _, a in ipairs(gates) do g[#g + 1] = X.gateState(a) end
    table.sort(g)
    out[#out + 1] = "gates " .. #g .. (#g > 0 and (": " .. table.concat(g, ", ")) or "")
    if #wells > 0 then
        local w = {}
        for _, a in ipairs(wells) do
            local sonic, en = false, nil
            pcall(function() sonic = a:GetClass():GetFName():ToString():find("SonicBuffer", 1, true) ~= nil end)
            pcall(function() en = a.Enabled end)
            w[#w + 1] = (sonic and "sonic " or "well ") .. (en and "on" or "off")
        end
        table.sort(w)
        out[#out + 1] = "wells " .. #w .. ": " .. table.concat(w, ", ")
    end
    local function onoff(name, list, field)
        if #list == 0 then return end
        local t = {}
        for _, a in ipairs(list) do local v; pcall(function() v = a[field] end); t[#t + 1] = v and "on" or "off" end
        out[#out + 1] = name .. " " .. #t .. ": " .. table.concat(t, ", ")
    end
    onoff("pads", pads, "Enabled")
    onoff("kozones", koz, "Enabled")
    if #ctl > 0 then
        local n = 0
        for _, a in ipairs(X.ofThisMap("TeleportVolume_C")) do pcall(function() if a.bIsEnabled then n = n + 1 end end) end
        out[#out + 1] = "gaia " .. n .. " live"
    end
    local uf = {}
    for k in pairs(X.unfiltered or {}) do uf[#uf + 1] = k end
    if #uf > 0 then table.sort(uf); out[#out + 1] = "UNFILTERED " .. table.concat(uf, ",") end
    if #bad > 0 then out[#out + 1] = "FAILED " .. table.concat(bad, ",") end
    return table.concat(out, " | ")
end
function X.barrierStates(kept)
    local t, each = {}, {}
    for _, a in ipairs(kept and #kept > 0 and kept or pieces()) do
        pcall(function()
            if kept and not valid(a) then X.piecesKept = nil return end
            local team, s = tostring(a.AssignedTeam), a.TerrainBreakoutState
            t["t" .. team] = math.min(t["t" .. team] or 9, s)
            each[team] = each[team] or {}
            table.insert(each[team], tostring(s))
        end)
    end
    for team, v in pairs(each) do table.sort(v); t["p" .. team] = table.concat(v) end
    return t
end
function X.barriersDrawn()
    local parts = {}
    for _, a in ipairs(pieces()) do
        local team, s, seen = "?", "?", nil
        pcall(function() team = tostring(a.AssignedTeam); s = tostring(a.TerrainBreakoutState) end)
        pcall(function() seen = a:WasRecentlyRendered(.5) end)
        parts[#parts + 1] = "t" .. team .. " " .. s .. " " .. (seen == true and "drawn" or seen == false and "NOT DRAWN" or "unread")
    end
    table.sort(parts)
    return "barriers drawn " .. #parts .. ": " .. table.concat(parts, ", ")
end
function X.realRules(rewards)
    local n = 0
    X.rewardsSet = nil
    if rewards then
        local done = {}
        pcall(function()
            for _, sc in ipairs(FindAllOf("PMGameModeScoringComponent") or {}) do
                if sc:IsValid() then
                    local r = sc.PlayerLevelRewards
                    for k, v in pairs(rewards) do r[k] = v; done[#done + 1] = k .. "=" .. tostring(r[k]) end
                end
            end
        end)
        X.rewardsSet = table.concat(done, " ")
    end
    for _, cls in ipairs({"GTV_UnstableAnomaly_Child_SonicBuffer_C", "GTV_UnstableAnomaly_Child_SonicBufferB_C"}) do
        local all = FindAllOf(cls)
        if all then
            for _, a in ipairs(all) do
                if a:IsValid() then a:SetEnabled(false); n = n + 1 end
            end
        end
    end
    return n
end
local TD = "/Game/Prometheus/DataAssets/TrainingData/"
function X.td(id) local o = StaticFindObject(TD .. id .. "." .. id) return valid(o) and o or nil end
function X.avatars(show)
    local c = assert(X.ctx())
    for _, a in ipairs(X.characters(c)) do
        if not valid(a.PlayerState) and a ~= c.pc.Pawn then
            a:SetActorHiddenInGame(not show)
            pcall(function() a.Mesh:SetVisibility(show, true) end)
        end
    end
end
function X.watchMode()
    local c = assert(X.ctx())
    X.avatars(false)
    local me = c.pc.Pawn
    if X.me then
        if valid(me) then me:SetActorHiddenInGame(false); me:SetActorEnableCollision(true) end
    elseif valid(me) then me:SetActorHiddenInGame(true); me:SetActorEnableCollision(false); X.place(me, 0, -1600) end
    local m = FindFirstOf("WBP_InGameMenu_PC_C")
    if m then
        pcall(function() m:HidePracticeModeIntroText() end)
        if not X.me then pcall(function() m["Try Hide Ability Buttons"](m) end) end
        local shown = false
        for _, w in ipairs(FindAllOf("WBP_GameScoreHUD_C") or {}) do
            if w:IsValid() and w:IsInViewport() then shown = true end
            pcall(function() w.GameStateSubtitle:SetVisibility(1) end)
        end
        if not shown then pcall(function() m:ShowGameScoreModal() end) end
    end
    return "ok"
end
function X.findHud()
    local ok_vp = function(h) local ok, v = pcall(function() return h:IsInViewport() end); return ok and v end
    if X.scoreW and X.scoreW:IsValid() and ok_vp(X.scoreW) then X.hudCount = -1; return X.scoreW end
    local any, shown = nil, nil
    X.hudCount = 0
    for _, h in ipairs(FindAllOf("WBP_GameScoreHUD_C") or {}) do
        if h:IsValid() and h:GetFullName():find("/Engine/Transient", 1, true) then
            any = h; X.hudCount = X.hudCount + 1
            if ok_vp(h) then shown = h end
        end
    end
    X.scoreW = shown or any
    return X.scoreW
end
function X.hud()
    if X.light and valid(X.scoreW) then return X.scoreW end
    return X.findHud()
end
function X.otShow(on)
    local h = X.hud()
    if not h then return end
    pcall(function()
        local want_text, want_clock = on and 0 or 1, on and 1 or 3
        if h.OvertimeTextblock:GetVisibility() ~= want_text then h.OvertimeTextblock:SetVisibility(want_text) end
        if h.WBP_GameTime:GetVisibility() ~= want_clock then h.WBP_GameTime:SetVisibility(want_clock) end
        h.WBP_GameTime:SetRenderOpacity(on and 0 or 1)
    end)
end
function X.otGuard()
    X.otTick = (X.otTick or 0) + 1
    local c = X.ctx()
    X.otShow(true)
end
function X.overtime(on)
    local c = assert(X.ctx())
    X.otOn = on and true or false
    if on then
        for _, w in ipairs(FindAllOf("WBP_GameTime_C") or {}) do pcall(function() w:UpdateTime(0, true) end) end
    end
    c.gm:RequestNewMatchIntensity(on and 1 or 0)
    local ok, e
    if on then ok, e = pcall(function() c.gm:ApplyMatchEffect(2, 1) end)
    else ok, e = pcall(function() c.gm:RemoveMatchEffect(2, -1) end) end
    X.otShow(on)
    return tostring(c.gs.CurrentMatchIntensity) .. (ok and "" or (" effect: " .. tostring(e)))
end
function X.clock(t)
    local gs = X.ctx().gs
    gs.MatchPhaseRemainingTime = t
    pcall(function() gs:OnRep_MatchPhaseRemainingTime() end)
    if X.light and gs.CurrentMatchPhase == 5 and valid(X.scoreW) and pcall(function() X.scoreW.WBP_GameTime:UpdateTime(t, true) end) then return end
    for _, w in ipairs(FindAllOf("WBP_GameTime_C") or {}) do pcall(function() w:UpdateTime(t, true) end) end
end
function X.showPoints(force)
    if X.otOn then pcall(X.otGuard) end
    local x, w = X.want, X.scoreW
    if not x or not (w and w:IsValid()) or os.time() > (X.scoreUntil or 0) then return end
    if not force then
        local ok, same = pcall(function()
            return w.YourTeamScoreText:GetText():ToString() == tostring(x[1])
                and w.TheirTeamScoreText:GetText():ToString() == tostring(x[2])
        end)
        if ok and same then return end
    end
    pcall(function() w:UpdateScorePoints(x[1], 1, true); w:UpdateScorePoints(x[2], 2, true) end)
end
if not OSBOT_SCORE_LOOP then
    OSBOT_SCORE_LOOP = true
    LoopInGameThreadWithDelay(100, function()
        if LAB.online and LAB.online() then return end
        if LABX and LABX.showPoints then pcall(LABX.showPoints) end
    end)
end
function X.goalSeen(s)
    local g = X.pup
    if not X.want or g.goal then return end
    local scorer
    if s.core then
        g.cy, g.vy = s.core.p[2], s.core.v[2]
    elseif g.cy then
        local e = g.cy + .25 * g.vy
        if math.abs(g.cy) > 900 then scorer = g.cy > 0 and 1 or 2
        elseif math.abs(e) > 1420 then scorer = e > 0 and 1 or 2 end
    end
    if scorer then
        g.goal = scorer
        X.want = {X.want[1], X.want[2]}
        X.want[scorer] = X.want[scorer] + 1
        X.showPoints(true)
    end
end
function X.score(p1, p2, s1, s2, clock)
    local gs = X.ctx().gs
    X.want = {p1, p2}
    X.scoreUntil = os.time() + 900
    X.pup.goal, X.pup.cy, X.pup.vy = nil, nil, nil
    X.findHud()
    local si = gs.MatchScoreInfo
    si.NumPointsToWinSet = 3; si.NumSetsToWinMatch = 3
    si.TeamOneInfo.NumPointsThisSet = p1; si.TeamOneInfo.NumGoalsThisSet = p1; si.TeamOneInfo.NumSetsThisMatch = s1
    si.TeamTwoInfo.NumPointsThisSet = p2; si.TeamTwoInfo.NumGoalsThisSet = p2; si.TeamTwoInfo.NumSetsThisMatch = s2
    pcall(function() gs:OnRep_MatchScoreInfo(gs.MatchScoreInfo) end)
    X.showPoints(true)
    if clock then X.clock(clock) end
    local w = X.scoreW
    local ok, txt = pcall(function()
        local vp = false
        pcall(function() vp = w:IsInViewport() end)
        return "hud " .. w.YourTeamScoreText:GetText():ToString() .. "-" .. w.TheirTeamScoreText:GetText():ToString() .. " inview=" .. tostring(vp) .. " huds=" .. tostring(X.hudCount)
    end)
    return ok and txt or "hud none"
end
function X.draftOpen(ids, each, order, first, gap)
    local c = assert(X.ctx())
    local gs = c.gs
    gs.CommonTrainings:Empty()
    for i, id in ipairs(ids) do gs.CommonTrainings[i] = {TrainingData = assert(X.td(id), id), MaxNumOfChosenByPlayers = each} end
    gs.IntermissionPlayerData:Empty()
    for i, k in ipairs(order) do
        gs.IntermissionPlayerData[i] = {PlayerState = assert(X.bot(k), k).PlayerState, MatchPhaseRemainingTimeWhenAllowedToChoose = type(first) == "table" and first[i] or first - gap * (i - 1)}
    end
    pcall(function() gs:OnRep_CommonTrainings() end)
    pcall(function() gs:OnRep_IntermissionPlayerData() end)
    c.gm:RequestNewMatchPhase(8)
    c.gm:RequestNewMatchPhase(9)
    X.avatars(true)
    return tostring(X.ctx().gs.CurrentMatchPhase)
end
function X.picked(key)
    local gs, ps = X.ctx().gs, X.bot(key).PlayerState
    for i = 1, #gs.CommonTrainings do
        local ct = gs.CommonTrainings[i]
        if gs:IsCommonTrainingChosenByPlayer(ct, ps) then return ct.TrainingData:GetFName():ToString() end
    end
    return ""
end
function X.wanted()
    local gs, ps = X.ctx().gs, X.bot(X.me).PlayerState
    for i = 1, #gs.CommonTrainings do
        local ct = gs.CommonTrainings[i]
        if gs:IsCommonTrainingHoveredByPlayer(ct, ps) then
            local most = ct.MaxNumOfChosenByPlayers
            return (most < 0 or #ct.ChosenByPlayers < most) and ct.TrainingData:GetFName():ToString() or ""
        end
    end
    return ""
end
function X.draftPick(key, id)
    local gs = X.ctx().gs
    local td = assert(X.td(id), id)
    X.bot(key).PlayerState:RequestCommonTraining_Server(td)
    pcall(function() gs:OnRep_CommonTrainings() end)
    for i = 1, #gs.CommonTrainings do
        local ct = gs.CommonTrainings[i]
        if ct.TrainingData:GetFName():ToString() == id then return tostring(gs:IsCommonTrainingChosenByPlayer(ct, X.bot(key).PlayerState)) end
    end
    return "not offered"
end
function X.draftShow()
    local n, shown, nested, added, vis0 = 0, 0, 0, 0, {}
    for _, w in ipairs(FindAllOf("WBP_IntermissionDraftMenu_C") or {}) do
        if valid(w) then
            n = n + 1
            local okv, v = pcall(function() return w:GetVisibility() end)
            vis0[#vis0 + 1] = okv and tostring(v) or "?"
            if okv and v == 1 then w:SetVisibility(4) end
            local ok, vp = pcall(function() return w:IsInViewport() end)
            local okp, par = pcall(function() return w:GetParent() end)
            if ok and vp then shown = shown + 1
            elseif okp and par and par:IsValid() then nested = nested + 1
            else
                if pcall(function() w:AddToViewport(20) end) then added = added + 1 end
            end
        end
    end
    return "draft menus " .. n .. ", on screen " .. shown .. ", nested " .. nested .. ", added " .. added .. ", vis " .. table.concat(vis0, "/")
end
function X.draftTidy()
    local shown, offer, gs = 0, {}, X.ctx().gs
    for i = 1, #gs.CommonTrainings do offer[gs.CommonTrainings[i].TrainingData:GetFName():ToString()] = true end
    for _, m in ipairs(FindAllOf("WBP_IntermissionDraftMenu_C") or {}) do
        if valid(m) then
            local seen = {}
            for _, n in ipairs({"Awakening1", "Awakening2", "Awakening3", "Awakening4", "Awakening5", "Awakening6", "Awakening7", "AwakeningUnlimited"}) do
                pcall(function()
                    local w, id = m[n], nil
                    local t = w.IntermissionTraining.TrainingData
                    if valid(t) then id = t:GetFName():ToString() end
                    local ok = id ~= nil and offer[id] and not seen[id]
                    if ok then seen[id] = true; shown = shown + 1 end
                    w:SetVisibility(ok and 4 or 2)
                end)
            end
        end
    end
    return shown
end
function X.arrowKeys()
    local m = assert(X.ctx()).pc:GetCurrentGameMappingContext()
    local act, has = {}, {}
    for i = 1, #m.Mappings do
        local e = m.Mappings[i]
        act[e.Action:GetFName():ToString()] = e.Action
        has[e.Key.KeyName:ToString()] = true
    end
    local n = 0
    for key, name in pairs({Up = "IA_MoveForward", Down = "IA_MoveBackwards", Left = "IA_MoveLeft", Right = "IA_MoveRight"}) do
        if not has[key] and act[name] then
            m:MapKey(act[name], {KeyName = FName(key)}); n = n + 1
            X.addedKeys = X.addedKeys or {}
            X.addedKeys[key] = {m, act[name]}
        end
    end
    return n
end
function X.arrowKeysOff()
    local n = 0
    for key, e in pairs(X.addedKeys or {}) do
        if valid(e[1]) and valid(e[2]) then e[1]:UnmapKey(e[2], {KeyName = FName(key)}); n = n + 1 end
    end
    X.addedKeys = nil
    return n
end
function X.walkMe()
    local v, a = X.ctx().pc.CurrentMoveVector, X.pawn()
    if a and math.abs(v.X) + math.abs(v.Y) > .01 then X.move(a, v.X, v.Y) end
end
function X.draftHide()
    for _, w in ipairs(FindAllOf("WBP_IntermissionDraftMenu_C") or {}) do if valid(w) then w:SetVisibility(1) end end
    X.avatars(false)
    return "hidden"
end
function X.detailedStats()
    local gi = X.gi()
    if not valid(gi) then return "no game instance" end
    local ok, was = pcall(function() return gi:GetDetailedScoreboardStats() end)
    if ok and not was then pcall(function() gi:SetDetailedScoreboardStats(true) end) end
    local _, now = pcall(function() return gi:GetDetailedScoreboardStats() end)
    return tostring(now)
end
function X.tab(on, dial)
    local m = FindFirstOf("WBP_InGameMenu_PC_C")
    if not valid(m) then return "no menu" end
    local stats = on and X.detailedStats() or nil
    local ok, e = pcall(function() if on then m:ScoreboardOverlayKeyDown() else m:ScoreboardOverlayKeyUp() end end)
    local wrote = 0
    if ok and on then
        pcall(function()
            local me = X.ctx().pc.PlayerState
            local ps, ours = {}, {}
            if dial then
                for key, v in pairs(dial) do
                    pcall(function() local b = X.bot(key); if valid(b) and valid(b.PlayerState) then ps[b.PlayerState:GetAddress()] = v end end)
                end
            end
            for key in pairs(X.bots) do
                pcall(function() local b = X.bot(key); if valid(b) and valid(b.PlayerState) then ours[b.PlayerState:GetAddress()] = true end end)
            end
            for _, w in ipairs(FindAllOf("WBP_ScoreboardOverlayItem_C") or {}) do
                if valid(w) and valid(w.PlayerState) then
                    local a = w.PlayerState:GetAddress()
                    if a == me:GetAddress() then w:SetVisibility(1)
                    elseif ours[a] then pcall(function() w:UpdateStatsPanel() end) end
                    if a ~= me:GetAddress() and ps[a] then
                        pcall(function()
                            local t = w.PlayerLevelText
                            if valid(t) then
                                local lvl = (t:GetText():ToString()):match("^%s*(%d+)") or ""
                                t:SetText(FText(string.format("%s  KO %.2f", lvl, ps[a])))
                                wrote = wrote + 1
                            end
                        end)
                    end
                end
            end
        end)
    end
    return ok and ("ok" .. (dial and (" dial " .. wrote) or "") .. (stats and (" stats " .. stats) or "")) or tostring(e)
end
function X.draftClose()
    local c = assert(X.ctx())
    c.gm:RequestNewMatchPhase(10)
    c.gm:RequestNewMatchPhase(5)
    local r = X.core(c)
    if r then pcall(function() r:K2_DestroyActor() end) end
    c.gm:SpawnRockAtPosition({X = 600, Y = -800, Z = 60}); c.gs:ResetCachedActorMaps()
    X.watchMode()
    return tostring(X.ctx().gs.CurrentMatchPhase)
end
function X.equipped(key)
    local out, ps = {}, X.bot(key).PlayerState
    for i = 1, #ps.EquippedTrainings do local t = ps.EquippedTrainings[i]; out[#out + 1] = valid(t) and t:GetFName():ToString() or "?" end
    return table.concat(out, ",")
end
X.orbs = X.orbs or {}
local ORB = "/Game/Prometheus/Blueprints/Core/PowerUp_Green.PowerUp_Green_C"
function X.orbClass()
    local c = StaticFindObject(ORB)
    if not valid(c) then LoadAsset("/Game/Prometheus/Blueprints/Core/PowerUp_Green"); c = StaticFindObject(ORB) end
    return valid(c) and c or nil
end
local function alive(a)
    local ok, r = pcall(function() return valid(a) and not a:IsActorBeingDestroyed() and a:GetActorEnableCollision() end)
    return ok and r
end
local function destroy(a) pcall(function() if valid(a) and not a:IsActorBeingDestroyed() then a:K2_DestroyActor() end end) end
function X.orbSpawn(i, x, y)
    local c = assert(X.ctx())
    if alive(X.orbs[i]) then return true end
    local a = c.pc:GetWorld():SpawnActor(assert(X.orbClass(), "no orb class"), {X = x, Y = y, Z = 60}, {Pitch = 0, Yaw = 0, Roll = 0})
    X.orbs[i] = a
    return alive(a)
end
function X.orbsClear()
    for _, a in pairs(X.orbs) do destroy(a) end
    X.orbs = {}
    return "ok"
end
function X.orbsAlive()
    local out = {}
    for i, a in pairs(X.orbs) do
        if alive(a) then out[#out + 1] = i
        else
            destroy(a)
            X.orbs[i] = nil
        end
    end
    return out
end
X.pup = X.pup or {orders = {}}
local TIDY_MB = 1500
function X.tidy()
    local t, before = os.clock(), collectgarbage("count") / 1024
    collectgarbage("restart")
    collectgarbage("collect"); collectgarbage("collect")
    return string.format("mod memory %.0f -> %.0f MB in %.2f s", before, collectgarbage("count") / 1024, os.clock() - t)
end
function X.leaveKey()
    pcall(function() if X.ctx().pc:WasInputKeyJustPressed({KeyName = FName("F8")}) then X.leave = true end end)
end
function X.between()
    X.leaveKey()
    X.cdTick()
    pcall(function()
        local c = X.ctx()
        if c.gs.CurrentMatchPhase ~= 9 and c.gs.CurrentMatchPhase ~= 8 then X.marked = nil; return end
        local want = X.wanted()
        if want ~= (X.marked or "") then
            X.marked = want
            c.gs:OnRep_CommonTrainings()
            local ps = X.bot(X.me).PlayerState
            pcall(function() ps:OnRep_HoveredCommonTraining() end)
        end
    end)
end
local function spent(what, from)
    local k, d = X.cost and X.cost[what], os.clock() - from
    if k then k[1], k[2], k[3] = k[1] + 1, k[2] + d, math.max(k[3], d) end
end
function X.costLine()
    local function f(k) return string.format("%.1f ms (longest %.0f)", k[1] > 0 and 1000 * k[2] / k[1] or 0, 1000 * k[3]) end
    if not X.cost then return "?" end
    local n, sum, mid, slow = 0, 0, nil, 0
    for b = 0, 100 do n = n + (X.cost.dt[b] or 0) end
    for b = 0, 100 do
        sum = sum + (X.cost.dt[b] or 0)
        if not mid and n > 0 and sum * 2 >= n then mid = b end
        if mid and b > 1.4 * mid + 1 then slow = slow + (X.cost.dt[b] or 0) end
    end
    local ok, still = pcall(function() return X.gi():GetUseInGameFixedCamera() end)
    return "a frame " .. f(X.cost.frame) .. ", a look " .. f(X.cost.look)
        .. string.format("; %d frames, the usual one %d ms, %d much longer; camera %s", n, mid or 0, slow, not ok and "?" or still and "static" or "dynamic")
end
local TRACE_S, HIT = .045, 250
local function wanted(c, now)
    local r = X.core(c)
    local v = r and r:GetVelocity()
    local vx, vy = v and v.X, v and v.Y
    local was = X.pup.cv
    X.pup.cv = vx and {vx, vy} or nil
    if (was == nil) ~= (vx == nil) then return true end
    if was and math.abs(vx - was[1]) + math.abs(vy - was[2]) > HIT then return true end
    return now - (X.pup.wrote or 0) >= TRACE_S
end
local RETRY, BUFFER = .05, .25
local function queueEmpty() X.pup.queue, X.pup.wait, X.pup.pressed = {}, {}, {} end
function X.pupQueue(list)
    if not X.pup.queue then queueEmpty() end
    for key, o in pairs(list) do
        if key ~= X.me then
            if o[10] == 1 then X.pup.queue[key], X.pup.wait[key], X.pup.orders[key] = nil, nil, {0, 0} end
            local q = X.pup.queue[key] or {}
            q[#q + 1] = o
            X.pup.queue[key] = q
        end
    end
end
function X.pupDue(now)
    for key, q in pairs(X.pup.queue or {}) do
        while q[1] and q[1][8] <= now do
            local o = table.remove(q, 1)
            X.pup.orders[key] = {o[1], o[2]}
            if o[3] > 0 then X.pup.wait[key] = {o = o, next = now} end
        end
    end
    local ready = {}
    for key, w in pairs(X.pup.wait or {}) do
        if w.since and now - w.since >= BUFFER then X.pup.wait[key] = nil
        elseif now >= w.next then ready[#ready + 1] = key end
    end
    for i = #ready, 2, -1 do local j = math.random(i); ready[i], ready[j] = ready[j], ready[i] end
    for _, key in ipairs(ready) do
        do
            local w = X.pup.wait[key]
            local o, a, took = w.o, X.bot(key), "no bot"
            if a then
                local ok, res = pcall(X.cast, a, o[3], o[4], o[5], nil, o[6])
                took = ok and res or tostring(res)
            end
            if took == true or not w.since then
                X.pup.pressed[#X.pup.pressed + 1] = {key = key, n = math.tointeger(o[9]), took = took, age = not w.since and os.clock() - o[7] or nil}
            end
            if took == true then X.pup.wait[key] = nil else w.since, w.next = w.since or now, now + RETRY end
        end
    end
end
function X.pupStart(path)
    X.pup.orders = {}
    queueEmpty()
    X.cdLine = X.cds and X.cdDone() or nil
    if X.holding then
        X.holding = nil
        X.silence(false)
        local a = X.pawn()
        if a and not X.cdLine then X.resetCooldowns(a) end
    end
    if X.pup.f then X.pup.f:close() end
    X.pup.f = path and assert(io.open(path, "wb")) or nil
    if X.tidyOn then collectgarbage("stop") end
    local began, last = os.clock(), nil
    X.froze = {}
    X.cost = {frame = {0, 0, 0}, look = {0, 0, 0}, dt = {}}
    X.pup.cv, X.pup.wrote = nil, nil
    X.piecesKept, X.oiaKept = nil, nil
    if X.light then
        pcall(function() X.piecesKept = X.barrierPieces() end)
        pcall(function() X.oiaKept = X.oiaHolders() end)
    end
    LAB.onFrame = function()
        local now = os.clock()
        if last then
            local b = math.min(100, math.floor(1000 * (now - last)))
            X.cost.dt[b] = (X.cost.dt[b] or 0) + 1
        end
        if last and now - last > .1 then X.froze[#X.froze + 1] = string.format("%.2f at %.1f", now - last, last - began) end
        last = now
        if X.tidyOn and collectgarbage("count") > TIDY_MB * 1024 then collectgarbage("restart") end
        if X.me then
            pcall(X.walkMe)
            X.leaveKey()
        end
        X.pupDue(now)
        for key, o in pairs(X.pup.orders) do
            local a = X.bot(key)
            if a and (o[1] ~= 0 or o[2] ~= 0) then X.move(a, o[1], o[2]) end
        end
        if X.pup.f then
            local c = X.ctx()
            if c and not (X.light and X.me) then X.pup.f:write(X.json(X.snapshot(c)), "\n")
            elseif c and wanted(c, now) then
                X.pup.f:write(X.json(X.snapshot(c, true)), "\n")
                X.pup.wrote = now
            end
        end
        spent("frame", now)
    end
    return "puppets on"
end
function X.pupStop()
    X.pup.orders = {}
    queueEmpty()
    if X.strikeStop then X.strikeStop() end
    if X.holding then X.silence(false) end
    X.holding = nil
    if X.pup.f then X.pup.f:close(); X.pup.f = nil end
    LAB.onFrame = X.me and X.between or X.cds and X.cdTick or nil
    return "puppets off"
end
function X.pupSend(orders)
    assert(X.ctx())
    local cast = {}
    if X.me and orders then orders[X.me] = nil end
    for key, o in pairs(orders or {}) do
        X.pup.orders[key] = {o[1], o[2]}
        if o[3] and o[3] > 0 then
            local a = X.bot(key)
            if a then
                local ok, res = pcall(X.cast, a, o[3], o[4], o[5], nil, o[6])
                cast[key] = ok and res or tostring(res)
            end
        end
    end
    return X.json({cast = cast, n = 1})
end
X.RESPAWN_S = 12.5
local function counters()
    if not valid(X.respW) then
        X.respW = nil
        for _, w in ipairs(FindAllOf("WBP_EventRespawnCounters_C") or {}) do
            if valid(w) and valid(w:GetParent()) then X.respW = w end
        end
    end
    return X.respW
end
local function counterOf(w, ps)
    for _, panel in ipairs({w.AllyPanel, w.EnemyPanel}) do
        for i = 0, panel:GetChildrenCount() - 1 do
            local c = panel:GetChildAt(i)
            if valid(c) and valid(c.AssignedPlayerState) and c.AssignedPlayerState:GetAddress() == ps:GetAddress() then return c end
        end
    end
end
function X.respawns(chars)
    local w, now = counters(), os.clock()
    if not w then return "no counters" end
    X.outs, X.respawnLog = X.outs or {}, X.respawnLog or {}
    if next(X.outs) and not w:IsVisible() then
        w:SetVisibility(4)
        X.respawnLog[#X.respawnLog + 1] = "hidden by a banner, shown again"
    end
    for _, ch in ipairs(chars) do
        local out = ch.key and X.outs[ch.key]
        if ch.dead and ch.key then
            if not out then
                out = {since = now, ps = X.bot(ch.key).PlayerState}
                X.outs[ch.key] = out
            end
            local left, c = X.RESPAWN_S - (now - out.since), counterOf(w, out.ps)
            if left > .5 and not c then
                w:OnCharacterKnockedOut(out.ps, left, {X = 0, Y = 0, Z = 0}, {Pitch = 0, Yaw = 0, Roll = 0})
            elseif c and left > 0 and math.abs(c.RespawnTime - left) > .6 then
                X.respawnLog[#X.respawnLog + 1] = string.format("%s showed %.1f, %.1f left", ch.key, c.RespawnTime, left)
                c.RespawnTime = left
            end
        elseif out then
            local c = valid(out.ps) and counterOf(w, out.ps)
            if c then c:RemoveFromParent() end
            X.outs[ch.key] = nil
        end
    end
    return "ok"
end
function X.respawnState()
    local w, o = X.respW, {}
    if not valid(w) then return "" end
    for k, out in pairs(X.outs or {}) do
        local c = valid(out.ps) and counterOf(w, out.ps)
        o[#o + 1] = string.format("%s out %.1f, shown %s", k, os.clock() - out.since, c and c.TimeText:GetText():ToString() or "-")
    end
    table.sort(o)
    local n = w.AllyPanel:GetChildrenCount() + w.EnemyPanel:GetChildrenCount()
    return n + #o > 0 and table.concat(o, "; ") .. " [" .. n .. " counters]" or ""
end
function X.respawnsOff()
    X.outs = {}
    local w = counters()
    if not w then return "no counters" end
    w.AllyPanel:ClearChildren(); w.EnemyPanel:ClearChildren()
    return "ok"
end
function X.pupStep(orders, queued)
    local began = os.clock()
    local c = assert(X.ctx())
    local cast = {}
    if X.me and orders then orders[X.me] = nil end
    for key, o in pairs(orders or {}) do
        X.pup.orders[key] = {o[1], o[2]}
        if o[3] and o[3] > 0 then
            local a = X.bot(key)
            if a then
                local ok, res = pcall(X.cast, a, o[3], o[4], o[5], nil, o[6])
                cast[key] = ok and res or tostring(res)
            end
        end
    end
    if queued then X.pupQueue(queued); X.pupDue(os.clock()) end
    local clock = os.clock()
    local s = X.snapshot(c)
    if X.light and X.me and X.pup.f then
        X.pup.f:write(X.json(s), "\n")
        X.pup.wrote = os.clock()
    end
    pcall(X.goalSeen, s)
    s.cast = cast
    if queued then
        s.clock, s.pressed, s.waiting = string.format("%.4f", clock), X.pup.pressed or {}, {}
        for key, w in pairs(X.pup.wait or {}) do s.waiting[#s.waiting + 1] = {key = key, n = math.tointeger(w.o[9])} end
        X.pup.pressed = {}
    end
    s.orbs = X.orbsAlive()
    s.leave = X.leave
    if X.me then pcall(function() local m = c.pc.CurrentMouseWorldPosition; s.mouse = {m.X, m.Y} end) end
    if X.me then
        local ok, e = pcall(X.respawns, s.chars)
        if not ok then X.respawnErr = tostring(e) end
    end
    for _, ch in ipairs(s.chars) do
        local a = ch.key and X.bot(ch.key)
        if a then ch.cd = {X.cooldown(a, 1), X.cooldown(a, 2), X.cooldown(a, 3), X.cooldown(a, 4), X.cooldown(a, 5)} end
    end
    local line = X.json(s)
    spent("look", began)
    return line
end
return "lib loaded"
