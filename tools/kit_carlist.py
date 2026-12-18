"""Which free model becomes which car of the kit. turn = degrees that bring its front to +x; regular expressions look at "object mesh|material".
clear = clear covers (lamp glass: closes the shell, but is left out of the pictures); drop = not needed (interior, logos, number plates)."""
INT = r"(?i)interior|salon|seat|steer|leather|panel|gauge|pedal|shadow|license|numplate|logo|lable|emblem|antenna|void|Nomer|nomera"
CARS = {
    "logan": dict(id="e4f94", L=4.25, turn=90, paint="Kuzov1", clear="Fara_1", plate_rear=.29, fix=[("front", .47, .5, .53, .7, (.02, .02, .022)), ("rear", .035, .31, .165, .56, "keep"), ("rear", .835, .31, .965, .56, "keep"), ("side", .94, .33, .985, .57, "keep")], drop=INT + "|Sidenie|Dno_|Vihlop|Antana|Dop_Pod|Bolt|Bak_low|Podkril"),
    "punto": dict(fix=[("front", .475, .54, .525, .61, "paint")], id="48db6", L=3.77, turn=90, paint="gt_body", all=1, plate_front=.275, plate_rear=.575, drop=INT),
    "vaz": dict(fix=[("front", .48, .485, .525, .57, (.12, .11, .1)), ("rear", .475, .04, .525, .11, "paint")], id="91270", L=4.13, turn=90, paint="CarBody", all=1, clear="Transparent", plate_front=.287, plate_rear=.458, drop=INT),
    "suzuki": dict(id="72f36", L=4.35, turn=90, paint="paint_low", all=1, clear="front_(light_cover|side_light)_l_plastic_trans", plate_front=.3, plate_rear=.52, drop=INT + "|glass_trim|radiator|wire_|exhaust|Wiper|Int_plastic|int_mirror|doors?_int|door_int|car_bottom"),
    "tucson": dict(badge=[(1, -.13, .13, .7, .88), (-1, -.13, .13, 1.04, 1.2)], glass=r"exterior_glass", plate_rear=.456, fix=[("front", .43, .47, .56, .57, (.03, .03, .032)), ("rear", .43, .28, .57, .38, "paint"), ("rear", .04, .285, .31, .4, "red"), ("rear", .69, .285, .96, .4, "red"), ("side", .86, .25, .995, .42, "red")], id="7674a", L=4.48, turn=90, paint="varnish", clear=r"(lights|lamps)_glass_0|blinker_glass", drop=INT + "|tucson-15_interior"),
    "q7": dict(badge=[(1, -.2, .2, .77, .93), (-1, -.17, .17, .96, 1.13)], glass=r"exterior_glass", plate_rear=.505, fix=[("front", .4, .465, .6, .56, (.1, .1, .1)), ("rear", .41, .355, .59, .445, "paint"), ("rear", .04, .35, .31, .46, "red"), ("rear", .69, .35, .96, .46, "red"), ("side", .91, .33, .995, .45, "red")], id="65917", L=5.05, turn=90, paint="varnish", clear=r"(lights|lamps)_glass_0", drop=INT + "|q7-15_interior"),
    "ducato": dict(glass=r"exterior_glass", plate_rear=.39, plate_x=.295, fix=[("front", .455, .58, .545, .66, (.03, .03, .032)), ("rear", .26, .43, .33, .5, "paint")], id="8a651", L=5.41, turn=90, paint="varnish", clear=r"(lights|lamps)_glass_0", drop=INT + "|ducato-14_interior"),
    "hatch": dict(id="055ff", L=4.1, turn=180, paint="MODERNHATCH_body", plate_rear=.52, clear="headlights_GLASS", drop="INTERIOR"),
    "saloon": dict(fix=[("front", .15, .07, .85, .23, "glass"), ("top", .6, .3, .76, 1, "glass")], id="7fd6e", L=4.75, turn=180, paint="solar_body", plate_rear=.54, clear="(headlight_left|stoplights)_solar_glass", drop=INT),
    "merc": dict(hull0=1, clearx=1.5, plate_rear=.55, fix=[("front", .42, .47, .58, .68, (.03, .03, .032)), ("rear", .455, .29, .545, .385, "paint")], id="119c5", L=4.87, turn=-90, paint="mat_body", clear="lights_glass", drop=INT + "|inside|mat_bottom|Brake"),
    "wagon": dict(flip=1, plate_front=0.3, plate_rear=.33, id="20f9a", L=4.75, turn=54.6, keep="Wagon Body|Wheel_A00?.?_Wheel_0.*", paint="Body", drop=INT),
    "compact": dict(hue=.3, flip=1, plate_front=0.36, plate_rear=.33, id="20f9a", L=3.9, turn=126.7, keep="Compact|Wheel_C", paint="Body", drop=INT),
    "hatch5": dict(flip=1, plate_front=0.36, plate_rear=.33, id="20f9a", L=4.25, turn=-124.4, keep="Hatchback|Wheel_B", paint="Body", drop=INT),
    "minivan": dict(flip=1, plate_front=0.36, plate_rear=.33, id="20f9a", L=4.75, turn=-162.1, keep="minivan|Wheel_D", paint="Body", drop=INT),
}
# texture layers: (name, cars, palette)
LAYERS = [("a", ["logan", "suzuki"], "car"), ("b", ["punto", "vaz"], "car"), ("c", ["tucson", "q7"], "car"), ("d", ["hatch", "saloon"], "car"), ("e", ["merc", "wagon"], "car"), ("f", ["compact", "hatch5"], "car"), ("g", ["ducato", "minivan"], "van")]
PALETTES = dict(bus=[["#e9e8e3", 1]], tram=[["#a3201b", 1]],
                car=[["#dcdcd8", 20], ["#b3b6b9", 17], ["#8a8e92", 11], ["#5c6064", 10], ["#1d1f22", 15], ["#26324a", 8], ["#34567f", 5], ["#7c1f1b", 6], ["#4d1719", 2], ["#b9ad92", 2], ["#23382f", 2], ["#5a4636", 1], ["#a9c0cc", 1]],
                van=[["#e2e2de", 60], ["#b3b6b9", 12], ["#5c6064", 8], ["#26324a", 6], ["#1d1f22", 6], ["#7c1f1b", 4], ["#34567f", 4]])
