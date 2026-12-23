-- VC2VI: names of places. The name on screen when you arrive, and the game's own icons on the pause map.
local GameUI = require("game_ui")
local PLACES = { -- name, x, y, z, radius of the arrival notice, district?
    { "Sandy Shores", 4250.0, 3860.0, 3.0, 420.0, true },
    { "Alamo Sea", 3250.0, 4150.0, 0.0, 520.0, true },
    { "Grapeseed", 4100.0, 4980.0, 12.0, 330.0, true },
    { "Stab City", 2465.0, 3850.0, 10.0, 130.0, true },
    { "Galilee", 3720.0, 4490.0, 8.0, 120.0, true },
    { "Sandy Shores Airfield", 4020.0, 3390.0, 11.0, 210.0, true },
    { "McKenzie Airfield", 4510.0, 4950.0, 11.0, 130.0, true },
    { "Trevor's Trailer", 4375.0, 3968.0, 3.0, 28.0 },
    { "Sheriff's Office", 4254.0, 3836.0, 4.0, 26.0 },
    { "24/7 Supermarket", 4361.0, 3892.0, 2.0, 20.0 },
    { "Sandy Shores Medical Center", 4238.0, 3822.0, 4.0, 24.0 },
    { "Ace Liquor", 3793.0, 3755.0, 5.0, 24.0 },
    { "Ammu-Nation", 4094.0, 3906.0, 4.0, 18.0 },
    { "O'Sheas Barbers", 4332.0, 3880.0, 2.0, 14.0 },
    { "Body Art and Piercing", 4264.0, 3898.0, 3.0, 14.0 },
    { "O'Neil Ranch", 4840.0, 5125.0, 16.0, 60.0 },
    { "Paleto Bay", 2250.0, 6500.0, 31.0, 480.0, true },
    { "Mount Chiliad", 2901.0, 5754.0, 780.5, 260.0, true },
    { "Paleto Forest", 1840.0, 5800.0, 31.7, 200.0, true },
    { "Procopio Beach", 3600.0, 6740.0, 3.0, 230.0, true },
    { "Dignity Village", 3830.0, 6490.0, 24.0, 90.0, true },
    { "Paleto Sheriff's Office", 1958.0, 6162.0, 31.0, 28.0 },
    { "Blaine County Savings Bank", 2288.0, 6617.0, 31.0, 24.0 },
    { "Cluckin' Bell Farms", 2330.0, 6400.0, 31.0, 90.0 },
    { "Paleto Fire Station", 2020.0, 6268.0, 31.0, 26.0 },
    { "Ammu-Nation", 2070.0, 6233.0, 31.0, 18.0 },
    { "24/7 Supermarket", 4129.0, 6564.0, 35.0, 22.0 },
    { "Willie's Supermarket", 2343.0, 6673.0, 31.0, 26.0 },
    { "Bayview Lodge", 1700.0, 5950.0, 12.9, 50.0 },
    { "Chiliad Cable Car", 1659.0, 5745.0, 23.9, 32.0 },
    { "Beeker's Garage", 2510.0, 6777.0, 31.0, 22.0 },
    { "Donkey Punch Farm", 2820.0, 6650.0, 28.0, 70.0 },
    { "Herr Kutz Barber", 2122.0, 6378.0, 31.0, 14.0 },
    { "The Bay Care Center", 2153.0, 6481.0, 32.0, 26.0 },
    { "Discount Store", 2405.0, 6662.0, 31.0, 18.0 },
}
-- The game's own map icons (sprites, by hash). A stock style other than the safehouse draws nothing here, so each icon gets a style of its own with
-- the safehouse as parent. The game has room for about 60 of those. The name shows when the cursor is on the icon.
local SPRITE = {
    gun = 0x66DB6F9D, piercing = 0x6A1DF6AB, liquor = 0xD78F60F5, food = 0x849B1D6F, market = 0x48B01986, police = 0xD244B25D, garage = 0x81D65F88,
    hotel = 0xB70DBA22, rail = 0xC55BD936, home = 0x2ACF9578, barber = 0x93B89D7C, medical = 0x46D5D7EC,
}
local styles = {}
local function style(kind)
    if not styles[kind] then
        styles[kind] = GameUI.map.style("vc2vi_" .. kind, { parent = 0xFA79D23F, sprite = SPRITE[kind], sprite_color = 0xFFFFFF, frame_color = 0x202020 })
    end
    return styles[kind]
end
local ICONS = { -- style, x, y, z, name
    { "home", 4375.0, 3985.0, 3.0, "Trevor's Trailer" },
    { "police", 4254.0, 3828.0, 4.0, "Sheriff's Office" },
    { "market", 4445.0, 3900.0, 2.0, "24/7 Supermarket" },
    { "liquor", 3793.0, 3755.0, 5.0, "Ace Liquor" },
    { "gun", 4055.0, 3906.0, 4.0, "Ammu-Nation" },
    { "piercing", 4230.0, 3932.0, 3.0, "Body Art and Piercing" },
    { "police", 1958.0, 6162.0, 31.0, "Paleto Sheriff's Office" },
    { "gun", 2070.0, 6233.0, 31.0, "Ammu-Nation" },
    { "market", 4129.0, 6564.0, 35.0, "24/7 Supermarket" },
    { "market", 2343.0, 6673.0, 31.0, "Willie's Supermarket" },
    { "food", 2330.0, 6400.0, 31.0, "Cluckin' Bell Farms" },
    { "hotel", 1700.0, 5950.0, 13.0, "Bayview Lodge" },
    { "rail", 1659.0, 5745.0, 24.0, "Chiliad Cable Car" },
    { "medical", 4225.0, 3788.0, 4.0, "Sandy Shores Medical Center" },
    { "barber", 4340.0, 3865.0, 2.0, "O'Sheas Barbers" },
    { "barber", 2122.0, 6378.0, 31.0, "Herr Kutz Barber" },
    { "medical", 2153.0, 6481.0, 32.0, "The Bay Care Center" },
    { "garage", 2510.0, 6777.0, 31.0, "Beeker's Garage" },
}
local tick, inside, last = 0, {}, -9999
local function log(fmt, ...) vise.log("vc2vi places: " .. string.format(fmt, ...)) end
local line, made = nil, 0

vise.on_tick(function()
    tick += 1
    if tick < 600 then return end
    if made < #ICONS and tick % 5 == 0 then -- one icon at a time
        made += 1
        local p = ICONS[made]
        local id, err = GameUI.blip({ coords = { x = p[2], y = p[3], z = p[4] }, style = style(p[1]), text = p[5] })
        if not id then log("icon %s: %s", p[5], tostring(err)) elseif made == #ICONS then log("%d map icons", made) end
    end
    if tick % 30 ~= 0 then return end
    if line and tick - last > 600 then -- about 5 s
        pcall(vise.native.call, "VISE::_CLEAR_OBJECTIVE", "u32->b", line)
        line = nil
    end
    local ok, me = pcall(vise.native.call, "PLAYER::PLAYER_PED_ID", "->h")
    if not ok then return end
    local ok2, x, y = pcall(vise.native.call, "ENTITY::GET_ENTITY_COORDS", "h,b->v3", me, true)
    if not ok2 then return end
    local new, small = nil, math.huge
    for i, p in ipairs(PLACES) do
        local d = math.sqrt((p[2] - x) ^ 2 + (p[3] - y) ^ 2)
        if d < p[5] and not inside[i] then
            inside[i] = true
            if p[5] < small then new, small = p, p[5] end -- the most exact name wins
        elseif d > p[5] * 1.25 + 10 then
            inside[i] = nil
        end
    end
    if new and tick - last > 120 then
        last = tick
        -- one line of text; the hint box covers half the screen
        local ok3, id = pcall(vise.native.call, "VISE::_SHOW_OBJECTIVE", "buf,i32->u32", buffer.fromstring(new[1] .. ", San Andreas\0"), 0)
        local err = not ok3 and id or nil
        line = ok3 and id or nil
        log("arrived at %s%s", new[1], err and (" (" .. tostring(err) .. ")") or "")
    end
end)
