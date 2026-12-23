-- VC2VI: the game's own icons on the pause map. The name plate above the minimap comes from vc2vi_areas.txt (plugin vc2vi_map).
local GameUI = require("game_ui")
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
local tick = 0
local function log(fmt, ...) vise.log("vc2vi places: " .. string.format(fmt, ...)) end
local made = 0

vise.on_tick(function()
    tick += 1
    if tick < 600 then return end
    if made < #ICONS and tick % 5 == 0 then -- one icon at a time
        made += 1
        local p = ICONS[made]
        local id, err = GameUI.blip({ coords = { x = p[2], y = p[3], z = p[4] }, style = style(p[1]), text = p[5] })
        if not id then log("icon %s: %s", p[5], tostring(err)) elseif made == #ICONS then log("%d map icons", made) end
    end
end)
