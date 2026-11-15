"""顾客区：左墙的固定长椅和两张小桌、后墙的矮书架和墙面装饰、店门一侧的杂货陈列区。"""

import math

from geometry import box, curtain, cylinder, extrude_polygon, lathe, rotate, sphere, spin, tube
from plants import floor_plant, small_plant, trailing_plant
from props import (
    MUG_COLORS,
    bean_jar,
    book_row,
    candle,
    coffee_bag,
    cup_and_saucer,
    dried_bunch,
    framed_picture,
    kokedama,
    single_flower_vase,
    standing_frame,
    table_lamp,
    tea_canister,
    vase,
    wall_clock,
    wicker_basket,
    yunomi,
    zabuton,
)
from room import ENTRANCE_X, HALF_DEPTH, HALF_WIDTH, ROOM_HEIGHT

BENCH_START_Y = -1.35
BENCH_END_Y = 1.05
BENCH_SEAT_Z = 0.47
TABLE_X = -1.55
TABLE_YS = (-0.75, 0.45)
TABLE_TOP_Z = 0.72
# 矮书架沿后墙的起止 x 和顶面高度。
BOOKSHELF_START_X = -2.33
BOOKSHELF_END_X = -1.27
BOOKSHELF_TOP_Z = 0.85
# 黑板菜单和上方壁灯的中心 x。
CHALKBOARD_X = -1.55
SCONCE_Z = 2.06
# 后墙串灯的起止 x 和悬挂高度，以及串灯上灯泡的间距。
STRING_LIGHT_START_X = -2.3
STRING_LIGHT_END_X = 0.1
STRING_LIGHT_Z = 2.26
# 店门右侧陈列架的中心 x、尺寸，以及四层搁板的上表面高度。
DISPLAY_SHELF_X = 1.8
DISPLAY_SHELF_WIDTH = 1.1
DISPLAY_SHELF_ZS = (0.04, 0.52, 1.0, 1.48)


def _wall_sconce(m, x, wall_y, z):
    """后墙上的壁灯：黄铜底座，一根向前弯出的灯臂，末端挂一只小灯罩。灯光在 lighting 里加。"""
    rotate(lathe("SconcePlate", m["brass"], [(0, 0), (0.045, 0), (0.045, 0.01), (0.03, 0.018), (0, 0.018)], (x, wall_y, z), segments=20), x=90)
    tube("SconceArm", m["brass"], [(x, wall_y - 0.015, z), (x, wall_y - 0.1, z + 0.02), (x, wall_y - 0.17, z - 0.01), (x, wall_y - 0.19, z - 0.06)], 0.007, segments=8)
    lathe("SconceShade", m["lampshade"], [(0.075, -0.07), (0.03, 0.0), (0.012, 0.012), (0.026, 0.0), (0.07, -0.07)], (x, wall_y - 0.19, z - 0.07), segments=20)
    sphere("SconceBulb", m["bulb"], 0.018, (x, wall_y - 0.19, z - 0.115), segments=10)


def _string_lights(m, wall_y):
    """沿后墙上沿挂的一串小灯：电线在几个挂点之间自然下垂，每隔一段挂一只小灯泡。"""
    hooks = 5
    span = (STRING_LIGHT_END_X - STRING_LIGHT_START_X) / (hooks - 1)
    wire = []
    bulbs = []
    steps = 12
    for hook in range(hooks - 1):
        for step in range(steps + (1 if hook == hooks - 2 else 0)):
            t = step / steps
            x = STRING_LIGHT_START_X + (hook + t) * span
            sag = 4 * t * (1 - t) * 0.07
            wire.append((x, wall_y - 0.03, STRING_LIGHT_Z - sag))
            if step % 3 == 1:
                bulbs.append((x, wall_y - 0.03, STRING_LIGHT_Z - sag - 0.022))
    tube("StringLightWire", m["black_metal"], wire, 0.003, segments=5)
    for position in bulbs:
        lathe("StringLightBulb", m["string_bulb"], [(0, -0.018), (0.012, -0.01), (0.014, 0.0), (0.007, 0.014), (0, 0.016)], position, segments=8)


def _hanging_plant(m, x, y, pot_z):
    """从天花板吊下来的一盆藤蔓：三根细绳吊着花盆。"""
    for index in range(3):
        angle = math.radians(index * 120 + 30)
        tube("HangingCord", m["paper"], [(x + math.cos(angle) * 0.055, y + math.sin(angle) * 0.055, pot_z + 0.07), (x, y, pot_z + 0.36), (x, y, ROOM_HEIGHT)], 0.0025, segments=5)
    trailing_plant(m, (x, y, pot_z), "ceramic_cream", [0.5, 0.32, 0.62, 0.4], (1, 0.3))


def _ukulele(m, x, wall_y, z):
    """挂在前墙上的尤克里里：梨形琴身、琴颈、琴头和音孔。(x, z) 是琴身中心，琴面朝 +y。"""
    outline = []
    for step in range(24):
        t = 2 * math.pi * step / 24
        along = -math.cos(t) * 0.105
        waist = 1 - 0.14 * math.exp(-(((along - 0.025) / 0.03) ** 2))
        outline.append((math.sin(t) * (0.076 - 0.016 * math.cos(t)) * waist, along))
    body = extrude_polygon("UkuleleBody", m["oak"], outline, 0, 0.05, bevel=0.008, grain_axis=1)
    body.location = (x, wall_y + 0.004, z)
    # 多边形建在 xy 平面里向 +z 拉伸；转过来让轮廓立起来、厚度朝 +y。
    rotate(body, x=90, z=180)
    box("UkuleleNeck", m["wood_dark"], (0.034, 0.018, 0.2), (x, wall_y + 0.05, z + 0.19), bevel=0.004)
    box("UkuleleHead", m["oak"], (0.05, 0.016, 0.075), (x, wall_y + 0.048, z + 0.325), bevel=0.006, grain_axis=2)
    rotate(lathe("UkuleleHole", m["black_metal"], [(0, 0), (0.024, 0), (0.024, 0.003), (0, 0.003)], (x, wall_y + 0.055, z + 0.03), segments=20), x=-90)
    box("UkuleleBridge", m["wood_dark"], (0.06, 0.008, 0.014), (x, wall_y + 0.058, z - 0.045), bevel=0.002)


def _watering_can(m, location):
    """搪瓷浇水壶：桶形壶身、长壶嘴和拱形提手。location 是壶底中心，壶嘴朝 -x。"""
    x, y, z = location
    lathe("WateringCanBody", m["enamel_cream"], [(0, 0), (0.085, 0), (0.09, 0.01), (0.085, 0.17), (0.075, 0.18), (0.07, 0.18), (0.08, 0.17), (0.08, 0.012), (0, 0.012)], location, segments=24)
    tube("WateringCanSpout", m["enamel_cream"], [(x - 0.07, y, z + 0.05), (x - 0.16, y, z + 0.13), (x - 0.25, y, z + 0.21)], [0.016, 0.012, 0.01], segments=8)
    rotate(lathe("WateringCanRose", m["enamel_cream"], [(0, 0), (0.012, 0), (0.03, 0.03), (0, 0.032)], (x - 0.245, y, z + 0.205), segments=12), y=-48)
    tube("WateringCanHandle", m["enamel_cream"], [(x + 0.07, y, z + 0.16), (x + 0.09, y, z + 0.25), (x, y, z + 0.29), (x - 0.06, y, z + 0.2)], 0.008, segments=8)


def _wall_shelf(m, start_x, end_x, wall_y, top_z):
    """钉在前墙上的一条木搁板，下面两个三角托架。返回搁板上表面放东西的 y（离墙的中线）。"""
    depth = 0.18
    center_y = wall_y + depth / 2
    box("WallShelf", m["oak"], (end_x - start_x, depth, 0.03), ((start_x + end_x) / 2, center_y, top_z - 0.015), bevel=0.006, grain_axis=0)
    for x in (start_x + 0.1, end_x - 0.1):
        box("WallShelfBracket", m["wood_dark"], (0.025, 0.02, 0.14), (x, wall_y + 0.01, top_z - 0.1), bevel=0.004, grain_axis=2)
        rotate(box("WallShelfBrace", m["wood_dark"], (0.022, 0.16, 0.025), (x, wall_y + 0.075, top_z - 0.085), bevel=0.004), x=-38)
    return center_y


def _display_shelf(m, wall_y):
    """靠前墙的杂货陈列架：三列三层的开放格子，正面朝 +y。"""
    depth = 0.3
    center_y = wall_y + depth / 2 + 0.01
    height = DISPLAY_SHELF_ZS[-1]
    left = DISPLAY_SHELF_X - DISPLAY_SHELF_WIDTH / 2
    for index in range(4):
        x = left + 0.015 + index * (DISPLAY_SHELF_WIDTH - 0.03) / 3
        box("DisplayShelfUpright", m["oak"], (0.03, depth, height), (x, center_y, height / 2), bevel=0.005, grain_axis=2)
    for top_z in DISPLAY_SHELF_ZS:
        box("DisplayShelfBoard", m["oak"], (DISPLAY_SHELF_WIDTH + 0.02, depth + 0.01, 0.03), (DISPLAY_SHELF_X, center_y + 0.005, top_z - 0.015), bevel=0.005, grain_axis=0)
    box("DisplayShelfBack", m["teak"], (DISPLAY_SHELF_WIDTH - 0.03, 0.012, height - 0.03), (DISPLAY_SHELF_X, wall_y + 0.016, height / 2), bevel=0, grain_axis=2)
    return center_y


def build_bench_area(m):
    wall_x = -HALF_WIDTH
    bench_length = BENCH_END_Y - BENCH_START_Y
    bench_center_y = (BENCH_START_Y + BENCH_END_Y) / 2
    # 长椅：木箱式的底座和一块厚实的木座板，靠墙三段亚麻靠垫，座板上摆四只座布团。
    box("BenchBase", m["oak"], (0.46, bench_length, 0.4), (wall_x + 0.23, bench_center_y, 0.2), bevel=0.008, grain_axis=1)
    box("BenchKick", m["wood_dark"], (0.02, bench_length - 0.02, 0.08), (wall_x + 0.455, bench_center_y, 0.04), bevel=0.004)
    box("BenchSeat", m["teak"], (0.5, bench_length + 0.02, 0.04), (wall_x + 0.25, bench_center_y, 0.42), bevel=0.012, grain_axis=1)
    segment = bench_length / 3
    for index in range(3):
        y = BENCH_START_Y + (index + 0.5) * segment
        box("BenchBackCushion", m["linen"], (0.1, segment - 0.014, 0.42), (wall_x + 0.065, y, BENCH_SEAT_Z + 0.2), bevel=0.04)
    for index, (material, turn) in enumerate([("linen_matcha", 4), ("linen_azuki", -6), ("linen", 3), ("linen_matcha", -3)]):
        zabuton(m, material, (wall_x + 0.33, BENCH_START_Y + (index + 0.5) * bench_length / 4, 0.44), rotation_z=turn)

    # 两张单柱小桌，桌上各有一支蜡烛，一张放花瓶，一张放一杯咖啡。
    for y in TABLE_YS:
        box("TableTop", m["teak"], (0.56, 0.56, 0.04), (TABLE_X, y, TABLE_TOP_Z - 0.02), bevel=0.014, grain_axis=1)
        cylinder("TableLeg", m["black_metal"], 0.028, TABLE_TOP_Z - 0.06, (TABLE_X, y, 0.02), segments=16)
        lathe("TableFoot", m["black_metal"], [(0, 0), (0.2, 0), (0.2, 0.014), (0.055, 0.034), (0, 0.034)], (TABLE_X, y, 0), segments=28)
        candle(m, (TABLE_X - 0.14, y + 0.12, TABLE_TOP_Z))
    single_flower_vase(m, (TABLE_X - 0.12, TABLE_YS[0] - 0.12, TABLE_TOP_Z))
    cup_and_saucer(m, "ceramic_sage", (TABLE_X + 0.05, TABLE_YS[1] - 0.08, TABLE_TOP_Z), handle_angle=40)
    kokedama(m, (TABLE_X - 0.14, TABLE_YS[1] - 0.14, TABLE_TOP_Z))

    # 长椅尽头的角落：一盆落地大绿植；窗边从天花板吊下一盆藤蔓。
    floor_plant(m, (wall_x + 0.34, 1.36, 0))
    _hanging_plant(m, wall_x + 0.3, 0.72, 1.84)
    # 左墙靠店门一侧挂一只钟（钟默认朝 -y，这里转去朝 +x）。
    clock_position = (wall_x, -1.52, 1.74)
    spin(lambda: wall_clock(m, clock_position), (clock_position[0], clock_position[1]), 90)


def build_back_wall(m):
    back_y = HALF_DEPTH
    # 矮书架：侧板、顶板、底板、一层隔板和背板。
    shelf_length = BOOKSHELF_END_X - BOOKSHELF_START_X
    shelf_center_x = (BOOKSHELF_START_X + BOOKSHELF_END_X) / 2
    shelf_y = back_y - 0.17
    for x in (BOOKSHELF_START_X + 0.014, BOOKSHELF_END_X - 0.014):
        box("BookshelfSide", m["oak"], (0.028, 0.3, BOOKSHELF_TOP_Z - 0.03), (x, shelf_y, (BOOKSHELF_TOP_Z - 0.03) / 2), bevel=0.005, grain_axis=2)
    box("BookshelfTop", m["teak"], (shelf_length + 0.04, 0.32, 0.034), (shelf_center_x, shelf_y - 0.005, BOOKSHELF_TOP_Z - 0.017), bevel=0.008, grain_axis=0)
    box("BookshelfShelf", m["oak"], (shelf_length - 0.056, 0.29, 0.026), (shelf_center_x, shelf_y, 0.44), bevel=0.004, grain_axis=0)
    box("BookshelfBottom", m["oak"], (shelf_length - 0.056, 0.29, 0.06), (shelf_center_x, shelf_y, 0.03), bevel=0.004, grain_axis=0)
    box("BookshelfBack", m["wood_dark"], (shelf_length - 0.056, 0.012, BOOKSHELF_TOP_Z - 0.03), (shelf_center_x, back_y - 0.03, (BOOKSHELF_TOP_Z - 0.03) / 2), bevel=0)
    # 书架里：下层一排书和一只藤篮，上层一排书和一盆小绿植。
    book_row(m, (BOOKSHELF_START_X + 0.05, shelf_y - 0.02, 0.06), 0.58, "-y", 2)
    wicker_basket(m, (BOOKSHELF_END_X - 0.22, shelf_y, 0.06))
    book_row(m, (BOOKSHELF_START_X + 0.05, shelf_y - 0.02, 0.453), 0.5, "-y", 5)
    small_plant(m, (BOOKSHELF_END_X - 0.2, shelf_y, 0.453), "ceramic_cream", leaf_material="leaf_dark", scale=0.95)
    # 书架顶上：小台灯、立式相框、蜡烛、一只陶瓶和一小盆绿植。
    table_lamp(m, (BOOKSHELF_START_X + 0.16, shelf_y, BOOKSHELF_TOP_Z))
    standing_frame(m, "BookshelfPicture", "picture_leaves", (BOOKSHELF_START_X + 0.45, shelf_y + 0.03, BOOKSHELF_TOP_Z), rotation_z=12)
    candle(m, (BOOKSHELF_START_X + 0.66, shelf_y - 0.06, BOOKSHELF_TOP_Z))
    vase(m, "ceramic_caramel", "jug", (BOOKSHELF_END_X - 0.3, shelf_y + 0.02, BOOKSHELF_TOP_Z), 0.2)
    small_plant(m, (BOOKSHELF_END_X - 0.1, shelf_y - 0.02, BOOKSHELF_TOP_Z), "terracotta", scale=0.7)

    # 黑板菜单和上方的壁灯。
    board_width = 1.0
    framed_picture(m, "ChalkboardMenu", "chalkboard_menu", board_width, board_width * 768 / 1376, (CHALKBOARD_X, back_y, 1.6), "-y")
    _wall_sconce(m, CHALKBOARD_X, back_y, SCONCE_Z)
    _string_lights(m, back_y)

    # 挂干花的小木条和三束干花，下面两张小画。
    box("DriedRail", m["oak"], (0.62, 0.022, 0.03), (-0.5, back_y - 0.02, 1.95), bevel=0.005, grain_axis=0)
    for index, flower in enumerate(["flower_dried", "flower_purple", "flower_rose"]):
        dried_bunch(m, -0.72 + index * 0.22, back_y - 0.06, 1.94, flower)
    framed_picture(m, "PictureCup", "picture_cup", 0.3, 0.3 * 768 / 1376, (-0.66, back_y, 1.4), "-y")
    framed_picture(m, "PictureLeaves", "picture_leaves", 0.24, 0.24 * 768 / 1376, (-0.28, back_y, 1.28), "-y")


def build_entrance_wall(m):
    front_y = -HALF_DEPTH
    # 店门左侧：挂衣钩上挂着一条围裙，下面是伞架和两把伞。
    box("HookRail", m["oak"], (0.72, 0.024, 0.09), (-1.9, front_y + 0.012, 1.66), bevel=0.006, grain_axis=0)
    for index in range(4):
        rotate(cylinder("HookPeg", m["brass"], 0.009, 0.065, (-2.17 + index * 0.18, front_y + 0.02, 1.66), segments=10), x=-78)
    rotate(curtain("Apron", m["linen_sage"], 0.32, 0.62, (-1.99, front_y + 0.08, 1.62), folds=3, amplitude=0.012), z=90)
    lathe("UmbrellaStand", m["black_metal"], [(0, 0), (0.11, 0), (0.12, 0.012), (0.12, 0.42), (0.11, 0.42), (0.108, 0.014), (0, 0.014)], (-2.2, front_y + 0.2, 0), segments=24)
    for offset_x, lean, material in [(-0.03, 5, "linen_terracotta"), (0.04, -6, "book_slate")]:
        umbrella = lathe("Umbrella", m[material], [(0, 0), (0.008, 0), (0.032, 0.08), (0.036, 0.5), (0.013, 0.62), (0.009, 0.82), (0, 0.84)], (-2.2 + offset_x, front_y + 0.2, 0.02), segments=12)
        rotate(umbrella, y=lean)
    # 门内的地垫。
    box("Doormat", m["linen_terracotta"], (0.78, 0.46, 0.016), (ENTRANCE_X, front_y + 0.32, 0.008), bevel=0.006)

    # 店门右侧的墙面：软木板和上面的便签、一把尤克里里、一幅挂画。
    box("CorkBoardFrame", m["oak"], (0.66, 0.022, 0.5), (-0.02, front_y + 0.011, 1.5), bevel=0.006, grain_axis=0)
    box("CorkBoard", m["cork"], (0.59, 0.012, 0.43), (-0.02, front_y + 0.022, 1.5), bevel=0)
    notes = [(-0.2, 0.1, 0.13, 0.1, "ceramic_cream", 4), (0.0, 0.11, 0.1, 0.14, "paper", -5), (0.19, 0.08, 0.12, 0.09, "ceramic_sage", 3), (-0.16, -0.09, 0.11, 0.14, "paper", -3), (0.05, -0.1, 0.15, 0.1, "ceramic_cream", 6), (0.2, -0.08, 0.08, 0.11, "linen_terracotta", -4)]
    for offset_x, offset_z, width, height, material, tilt in notes:
        rotate(box("CorkNote", m[material], (width, 0.003, height), (-0.02 + offset_x, front_y + 0.03, 1.5 + offset_z), bevel=0), y=tilt)
        sphere("CorkPin", m["strawberry"], 0.007, (-0.02 + offset_x, front_y + 0.034, 1.5 + offset_z + height / 2 - 0.012), segments=6)
    _ukulele(m, 0.58, front_y, 1.36)
    framed_picture(m, "PictureTown", "picture_town", 0.42, 0.42 * 768 / 1376, (1.02, front_y, 1.72), "+y")

    # 软木板上方的墙搁板：一排书、两只茶筒、一盆小绿植、一只陶瓶，一端垂下藤蔓。
    shelf_top = 2.0
    cork_shelf_y = _wall_shelf(m, -0.42, 0.42, front_y, shelf_top)
    trailing_plant(m, (-0.32, cork_shelf_y, shelf_top), "terracotta", [0.38, 0.24, 0.5], (0, 1))
    book_row(m, (-0.2, cork_shelf_y, shelf_top), 0.24, "+y", 7)
    tea_canister(m, "linen_azuki", (0.1, cork_shelf_y, shelf_top))
    tea_canister(m, "enamel_sage", (0.2, cork_shelf_y, shelf_top))
    vase(m, "ceramic_cream", "jug", (0.32, cork_shelf_y, shelf_top), 0.17)
    # 陈列架上方的墙搁板：豆罐、一只苔玉、一摞碗和一盆小绿植。
    display_shelf_y = _wall_shelf(m, 1.32, 2.3, front_y, shelf_top)
    for index in range(3):
        bean_jar(m, (1.44 + index * 0.13, display_shelf_y, shelf_top))
    kokedama(m, (1.86, display_shelf_y, shelf_top))
    for index in range(3):
        lathe("WallShelfBowl", m[MUG_COLORS[index]], [(0, 0), (0.036, 0), (0.078, 0.04), (0.072, 0.04), (0.033, 0.008), (0, 0.006)], (2.04, display_shelf_y, shelf_top + index * 0.018), segments=20)
    small_plant(m, (2.2, display_shelf_y, shelf_top), "ceramic_sage", scale=0.85)

    # 门左侧地上一盆小一些的落地绿植；门右侧一只浇水壶，上方吊一盆藤蔓。
    floor_plant(m, (-1.63, front_y + 0.24, 0), height=0.8)
    _watering_can(m, (-0.14, front_y + 0.2, 0))
    _hanging_plant(m, 0.62, front_y + 0.22, 1.98)

    # 靠右墙的杂货陈列架：摆着出售的咖啡豆、杯子、陶器和小摆件。
    shelf_y = _display_shelf(m, front_y)
    bottom_z, lower_z, upper_z, top_z = DISPLAY_SHELF_ZS
    columns = [DISPLAY_SHELF_X - 0.355, DISPLAY_SHELF_X, DISPLAY_SHELF_X + 0.355]
    # 底层：一只装着布的藤篮、几袋豆子、一只大陶罐。
    wicker_basket(m, (columns[0], shelf_y, bottom_z), height=0.22)
    lathe("DisplayBasketCloth", m["linen"], [(0, 0.2), (0.12, 0.215), (0.15, 0.24), (0.155, 0.225)], (columns[0], shelf_y, bottom_z), segments=14)
    for index in range(3):
        coffee_bag(m, (columns[1] - 0.1 + index * 0.1, shelf_y, bottom_z), rotation_z=-90)
    vase(m, "ceramic_caramel", "round", (columns[2], shelf_y, bottom_z), 0.3)
    # 第二层：一排汤吞杯、几只茶筒和一罐咖啡豆、一摞碗。
    for index in range(3):
        yunomi(m, MUG_COLORS[index], (columns[0] - 0.1 + index * 0.1, shelf_y, lower_z))
    tea_canister(m, "linen_azuki", (columns[1] - 0.1, shelf_y, lower_z))
    tea_canister(m, "enamel_sage", (columns[1] + 0.01, shelf_y, lower_z))
    bean_jar(m, (columns[1] + 0.13, shelf_y, lower_z))
    for index in range(4):
        lathe("DisplayBowl", m[MUG_COLORS[index % 3]], [(0, 0), (0.04, 0), (0.09, 0.048), (0.084, 0.048), (0.037, 0.01), (0, 0.008)], (columns[2], shelf_y, lower_z + index * 0.02), segments=20)
    # 第三层：相框、两只陶瓶、几袋豆子。
    standing_frame(m, "DisplayPicture", "picture_cup", (columns[0], shelf_y - 0.03, upper_z), rotation_z=170)
    vase(m, "ceramic_cream", "jug", (columns[1] - 0.07, shelf_y, upper_z), 0.24)
    vase(m, "ceramic_sage", "bottle", (columns[1] + 0.09, shelf_y + 0.03, upper_z), 0.17)
    for index in range(2):
        coffee_bag(m, (columns[2] - 0.06 + index * 0.12, shelf_y, upper_z), rotation_z=-90)
    # 架顶：一盆垂下藤蔓的绿植、一只苔玉、一小盆绿植。
    trailing_plant(m, (columns[0] - 0.02, shelf_y, top_z), "terracotta", [0.3, 0.45, 0.22], (0, 1))
    kokedama(m, (columns[1], shelf_y, top_z))
    small_plant(m, (columns[2], shelf_y, top_z), "ceramic_sage", scale=0.9)


def build_seating(m):
    build_bench_area(m)
    build_back_wall(m)
    build_entrance_wall(m)
