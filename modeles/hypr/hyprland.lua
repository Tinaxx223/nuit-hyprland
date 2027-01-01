-- Theme "Nuit" : configuration Hyprland
-- Les valeurs viennent de reglages.lua, ecrit par l'application "Reglages".
-- Pour tes ajouts a la main, cree ~/.config/hypr/perso.lua : il n'est jamais ecrase.
local dossier = os.getenv("HOME") .. "/.config/hypr/"
local R = dofile(dossier .. "reglages.lua")
local s = "~/.config/hypr/scripts/"

hl.monitor({ output = "", mode = "preferred", position = "auto", scale = 1 })
for _, e in ipairs(R.ecrans) do hl.monitor(e) end

hl.env("XCURSOR_SIZE", tostring(R.curseur))
hl.env("QT_QPA_PLATFORM", "wayland;xcb")
hl.env("QT_QPA_PLATFORMTHEME", "gtk3")
hl.env("ELECTRON_OZONE_PLATFORM_HINT", "auto")

hl.on("hyprland.start", function() hl.exec_cmd(s .. "demarrage.sh") end)

hl.config(R.config)

local v = R.vitesse
hl.curve("doux",   { type = "bezier", points = { {0.22, 1},    {0.36, 1} } })
hl.curve("rebond", { type = "bezier", points = { {0.34, 1.25}, {0.64, 1} } })
hl.animation({ leaf = "windows",    enabled = true, speed = 4 / v, bezier = "rebond", style = "popin 85%" })
hl.animation({ leaf = "windowsOut", enabled = true, speed = 3 / v, bezier = "doux",   style = "popin 85%" })
hl.animation({ leaf = "fade",       enabled = true, speed = 3 / v, bezier = "doux" })
hl.animation({ leaf = "layers",     enabled = true, speed = 3 / v, bezier = "doux",   style = "fade" })
hl.animation({ leaf = "workspaces", enabled = true, speed = 5 / v, bezier = "doux",   style = "slide" })

-- Toutes les fenetres se rangent cote a cote, meme si l'application veut s'agrandir
if R.bloquer_agrandi then
    hl.window_rule({ name = "pas-agrandi", match = { class = ".*" }, suppress_event = "maximize" })
end
-- Corrige le glisser-deposer des anciennes applications X11
hl.window_rule({
    name = "glisser-x11", no_focus = true,
    match = { class = "^$", title = "^$", xwayland = true, float = true, fullscreen = false, pin = false },
})
for _, ns in ipairs({ "waybar", "wofi", "swaync-control-center", "swaync-notification-window", "nuit-panneau" }) do
    hl.layer_rule({ match = { namespace = ns }, blur = ns ~= "waybar" or R.flou_barre, ignore_alpha = 0.2 })
end
hl.window_rule({ match = { class = "^(thunar|Thunar)$" }, opacity = R.op_fichiers })
hl.window_rule({ match = { class = ".*(pavucontrol|blueman|nm-connection-editor|ReglagesNuit).*" }, float = true, center = true })
-- Secours si gtk4-layer-shell est absent : le panneau est une fenetre flottante
hl.window_rule({ match = { title = "^Nuit - panneau$" }, float = true, pin = true, move = "monitor_w-420 56" })
hl.window_rule({ match = { title = "^(Picture.in.[Pp]icture|Incrustation vidéo)$" }, float = true, pin = true })

-- Raccourcis modifiables dans l'application
for touche, commande in pairs(R.lancer) do hl.bind(touche, hl.dsp.exec_cmd(commande)) end
local actions = {
    fermer    = function() return hl.dsp.window.close() end,
    flottant  = function() return hl.dsp.window.float({ action = "toggle" }) end,
    plein     = function() return hl.dsp.window.fullscreen() end,
    sens      = function() return hl.dsp.layout("togglesplit") end,
}
for touche, nom in pairs(R.actions) do hl.bind(touche, actions[nom]()) end
for _, d in ipairs({ "left", "right", "up", "down" }) do
    hl.bind("SUPER" .. " + " .. d,         hl.dsp.focus({ direction = d }))
    hl.bind("SUPER" .. " + SHIFT + " .. d, hl.dsp.window.move({ direction = d }))
end
for i = 1, 10 do
    local t = i % 10
    hl.bind("SUPER" .. " + " .. t,         hl.dsp.focus({ workspace = i }))
    hl.bind("SUPER" .. " + SHIFT + " .. t, hl.dsp.window.move({ workspace = i }))
end
hl.bind("SUPER" .. " + mouse_down", hl.dsp.focus({ workspace = "e+1" }))
hl.bind("SUPER" .. " + mouse_up",   hl.dsp.focus({ workspace = "e-1" }))
hl.bind("SUPER" .. " + mouse:272",  hl.dsp.window.drag(),   { mouse = true })
hl.bind("SUPER" .. " + mouse:273",  hl.dsp.window.resize(), { mouse = true })

local tenu = { locked = true, repeating = true }
hl.bind("XF86AudioRaiseVolume",  hl.dsp.exec_cmd("wpctl set-volume -l 1 @DEFAULT_AUDIO_SINK@ 5%+"), tenu)
hl.bind("XF86AudioLowerVolume",  hl.dsp.exec_cmd("wpctl set-volume @DEFAULT_AUDIO_SINK@ 5%-"), tenu)
hl.bind("XF86AudioMute",         hl.dsp.exec_cmd("wpctl set-mute @DEFAULT_AUDIO_SINK@ toggle"), { locked = true })
hl.bind("XF86AudioPlay",         hl.dsp.exec_cmd("playerctl play-pause"), { locked = true })
hl.bind("XF86AudioNext",         hl.dsp.exec_cmd("playerctl next"), { locked = true })
hl.bind("XF86AudioPrev",         hl.dsp.exec_cmd("playerctl previous"), { locked = true })
hl.bind("XF86MonBrightnessUp",   hl.dsp.exec_cmd("brightnessctl set +5%"), tenu)
hl.bind("XF86MonBrightnessDown", hl.dsp.exec_cmd("brightnessctl set 5%-"), tenu)

local f = io.open(dossier .. "perso.lua")
if f then f:close(); dofile(dossier .. "perso.lua") end
