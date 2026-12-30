local places, seen = debug.getregistry(), {}
return function()
    local now, n = {}, 0
    for k, v in next, places do
        if math.type(k) == "integer" and k > 3 and type(v) == "table" then
            if seen[k] == v then places[k] = nil; n = n + 1 else now[k] = v end
        end
    end
    seen = now
    return n
end
