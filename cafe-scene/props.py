"""道具的建模函数，以及吧台区（台面、操作台、置物架）的道具摆放。

所有道具都是自制的简化造型：轮廓清楚、边角圆润、颜色平涂，比真实尺寸略大略厚。
"""

import math

from bar import (
    CANOPY_BOTTOM_Z,
    CANOPY_INNER_X,
    CANOPY_OUTER_X,
    CANOPY_SHORT_INNER_Y,
    CANOPY_TOP_Z,
    COUNTER_BACK_X,
    COUNTER_FRONT_X,
    COUNTER_START_Y,
    COUNTER_TOP_Z,
    SHELF_FRONT_X,
    SHELF_TOP_ZS,
    WORKTOP_FRONT_X,
    WORKTOP_TOP_Z,
)
from geometry import box, cylinder, lathe, quad, rotate, sphere, spin, torus, tube
from plants import small_plant, trailing_plant

# 一排书用到的几种封面颜色，按序号轮换。
BOOK_COLORS = ["book_green", "book_brown", "book_cream", "book_red", "book_slate"]
MUG_COLORS = ["ceramic_cream", "ceramic_caramel", "ceramic_sage"]
SAUCER_PROFILE = [(0, 0), (0.04, 0), (0.078, 0.012), (0.078, 0.017), (0, 0.007)]


def _arc(center, radius, start, end, steps=8):
    """竖直平面里的一段圆弧上的点。center 是圆心，start / end 是角度（度，0 为 +x 方向，90 为 +z 方向）。

    圆弧在 xz 平面内；需要其他朝向时由调用方用 spin 整体旋转。
    """
    points = []
    for step in range(steps + 1):
        angle = math.radians(start + (end - start) * step / steps)
        points.append((center[0] + radius * math.cos(angle), center[1], center[2] + radius * math.sin(angle)))
    return points


def mug(m, material, location, handle_angle=0.0):
    """马克杯：有壁厚的杯身加一个杯把。location 是杯底中心，handle_angle 是杯把朝向（度，0 为 +x）。"""
    x, y, z = location
    lathe("Mug", m[material], [(0, 0), (0.038, 0), (0.045, 0.01), (0.047, 0.095), (0.042, 0.095), (0.04, 0.016), (0, 0.014)], location, segments=20)
    spin(lambda: tube("MugHandle", m[material], _arc((x + 0.046, y, z + 0.05), 0.026, -80, 80, steps=6), 0.007, segments=8), (x, y), handle_angle)


def cup_and_saucer(m, material, location, handle_angle=0.0, filled=True):
    """一杯咖啡：碟子、杯子，filled 为真时杯里有咖啡。location 是碟底中心。"""
    x, y, z = location
    lathe("Saucer", m[material], SAUCER_PROFILE, location, segments=24)
    mug(m, material, (x, y, z + 0.009), handle_angle)
    if filled:
        cylinder("MugCoffee", m["coffee"], 0.041, 0.004, (x, y, z + 0.094), segments=20)


def bean_jar(m, location):
    """装着咖啡豆的玻璃罐，带软木盖。location 是罐底中心。"""
    x, y, z = location
    cylinder("JarBeans", m["coffee"], 0.048, 0.11, (x, y, z + 0.005), segments=20)
    lathe("JarGlass", m["glass"], [(0, 0), (0.054, 0), (0.056, 0.012), (0.056, 0.14), (0.05, 0.156), (0.05, 0.162)], location, segments=20)
    lathe("JarLid", m["cork"], [(0, 0), (0.052, 0), (0.054, 0.006), (0.054, 0.02), (0.048, 0.026), (0, 0.026)], (x, y, z + 0.158), segments=20)


def picture_quad(name, material, corners, uv_rect=(0, 0, 1, 1)):
    """贴着一张图片的四边形。corners 是从观看方向看过去的左下、右下、右上、左上四个角点。

    uv_rect 是 (u0, v0, u1, v1)，只取图片的这一块；AI 生成的图片都是 16:9，文字通常在中间。
    """
    picture = quad(name, material, corners)
    u0, v0, u1, v1 = uv_rect
    uv_layer = picture.data.uv_layers.active.data
    for loop_index, uv in enumerate([(u0, v0), (u1, v0), (u1, v1), (u0, v1)]):
        uv_layer[loop_index].uv = uv
    return picture


def coffee_bag(m, location, rotation_z=0.0):
    """牛皮纸咖啡豆袋：袋身、折起来的袋口和一张写着「珈琲」的标签。location 是袋底中心，正面朝 -x。"""
    x, y, z = location

    def build():
        box("CoffeeBag", m["paper"], (0.07, 0.12, 0.16), (x, y, z + 0.08), bevel=0.016)
        box("CoffeeBagFold", m["paper"], (0.026, 0.12, 0.034), (x, y, z + 0.172), bevel=0.008)
        face_x = x - 0.0355
        picture_quad("CoffeeBagLabel", m["label_coffee"], [(face_x, y + 0.045, z + 0.04), (face_x, y - 0.045, z + 0.04), (face_x, y - 0.045, z + 0.13), (face_x, y + 0.045, z + 0.13)], (0.22, 0.1, 0.78, 0.95))

    spin(build, (x, y), rotation_z)


# 一排书的书脊朝向对应的整体旋转角度。
BOOK_ROW_TURNS = {"-y": 0, "-x": -90, "+y": 180}


def book(m, cover, size, center):
    """一本立着的书：封面包着书页，书页在上方和书口露出来。size 是 (厚, 宽, 高)，书脊朝 -y。"""
    thickness, width, height = size
    x, y, z = center
    box("BookCover", m[cover], size, center, bevel=0.003)
    box("BookPages", m["book_pages"], (thickness * 0.72, width * 0.96, height * 0.96), (x, y + width * 0.035, z + height * 0.03), bevel=0)


def book_row(m, start, length, facing, seed):
    """一排立着的书，书底在 start 的高度，厚度和高度按序号变化。

    facing 是书脊的朝向："-y"（靠后墙的书架，书从 start 向 +x 排开）、
    "-x"（靠右墙的置物架，向 +y 排开）或 "+y"（靠前墙的陈列架，向 +x 排开）。
    """
    # 书统一按书脊朝 -y 来建，其他朝向靠整体旋转得到；旋转后排列方向会反过来，所以先反着排。
    direction = 1 if facing == "-y" else -1

    def build():
        offset = 0.0
        index = seed
        while offset < length:
            thickness = 0.026 + ((index * 7) % 5) * 0.006
            height = 0.19 + ((index * 5) % 4) * 0.022
            center = (start[0] + direction * (offset + thickness / 2), start[1], start[2] + height / 2)
            book(m, BOOK_COLORS[index % len(BOOK_COLORS)], (thickness, 0.15, height), center)
            offset += thickness + 0.003
            index += 1

    spin(build, (start[0], start[1]), BOOK_ROW_TURNS[facing])


def candle(m, location):
    """玻璃杯蜡烛：蜡、玻璃杯和一点烛火。location 是杯底中心。烛火的光源在 lighting 里统一加。"""
    x, y, z = location
    cylinder("CandleWax", m["cream_white"], 0.026, 0.04, (x, y, z + 0.005), segments=16)
    lathe("CandleGlass", m["glass"], [(0, 0), (0.03, 0), (0.035, 0.008), (0.037, 0.07)], location, segments=16)
    lathe("CandleFlame", m["flame"], [(0, 0), (0.006, 0.005), (0.0075, 0.012), (0.004, 0.024), (0, 0.032)], (x, y, z + 0.048), segments=8)


# 三种陶瓶的轮廓，(半径, 高度) 点列，高度按 1 归一化。
VASE_PROFILES = {
    "bottle": [(0, 0), (0.3, 0), (0.42, 0.12), (0.44, 0.38), (0.26, 0.62), (0.14, 0.78), (0.14, 0.94), (0.19, 1.0), (0.12, 1.0), (0.1, 0.8), (0, 0.78)],
    "round": [(0, 0), (0.28, 0), (0.46, 0.2), (0.5, 0.48), (0.38, 0.76), (0.24, 0.9), (0.28, 1.0), (0.2, 1.0), (0.18, 0.9), (0, 0.86)],
    "jug": [(0, 0), (0.3, 0), (0.36, 0.1), (0.4, 0.5), (0.34, 0.82), (0.3, 0.95), (0.33, 1.0), (0.26, 1.0), (0.26, 0.9), (0, 0.86)],
}


def vase(m, material, shape, location, height):
    """陶瓶。shape 是 VASE_PROFILES 里的轮廓名，location 是瓶底中心，height 是瓶高。"""
    lathe("Vase", m[material], [(radius * height, level * height) for radius, level in VASE_PROFILES[shape]], location, segments=24)


def flower_vase(m, location, flower, material="ceramic_cream", height=0.14):
    """插着一小束花的陶瓶。location 是瓶底中心，flower 是花头的材质名。"""
    x, y, z = location
    vase(m, material, "bottle", location, height)
    neck_z = z + height
    for index in range(7):
        # 每根花茎向不同方向倾斜一点，花头落在茎的顶端。
        tilt_x = math.radians(((index * 37) % 11 - 5) * 5)
        tilt_y = math.radians(((index * 53) % 11 - 5) * 5)
        stem_length = 0.12 + (index % 3) * 0.035
        # 茎从瓶口开始而不是从瓶子里面开始：埋在瓶子里的那一段照不到光，会把整根茎的顶点光照拖黑。
        base_z = neck_z - 0.006
        stem = cylinder("FlowerStem", m["stem"], 0.004, stem_length, (x, y, base_z), segments=6)
        stem.rotation_euler = (tilt_x, tilt_y, 0)
        direction = (math.cos(tilt_x) * math.sin(tilt_y), -math.sin(tilt_x), math.cos(tilt_x) * math.cos(tilt_y))
        # 花穗：沿茎的顶端排几粒由大到小的小花，像一枝薰衣草。
        for bead in range(4):
            along = stem_length - bead * 0.02
            sphere("FlowerHead", m[flower], 0.011 - bead * 0.0012, (x + direction[0] * along, y + direction[1] * along, base_z + direction[2] * along), segments=8)


def cake_stand(m, location, radius=0.15):
    """玻璃罩下的草莓蛋糕：高脚盘、两层蛋糕胚夹奶油、顶上一圈草莓和奶油花。location 是盘脚底部中心。"""
    x, y, z = location
    lathe("CakeStand", m["ceramic_cream"], [(0, 0), (0.07, 0), (0.07, 0.01), (0.026, 0.024), (0.022, 0.07), (radius + 0.012, 0.084), (radius + 0.014, 0.096), (0, 0.096)], location, segments=28)
    plate_z = z + 0.096
    cake_radius = radius * 0.72
    cylinder("CakeSponge", m["cake_sponge"], cake_radius, 0.04, (x, y, plate_z), segments=28)
    cylinder("CakeCream", m["cream_white"], cake_radius + 0.002, 0.012, (x, y, plate_z + 0.04), segments=28)
    cylinder("CakeSponge", m["cake_sponge"], cake_radius, 0.035, (x, y, plate_z + 0.052), segments=28)
    lathe("CakeTop", m["cream_white"], [(0, 0), (cake_radius + 0.003, 0), (cake_radius + 0.003, 0.01), (cake_radius - 0.01, 0.018), (0, 0.018)], (x, y, plate_z + 0.087), segments=28)
    for index in range(8):
        angle = 2 * math.pi * index / 8
        berry = (x + math.cos(angle) * cake_radius * 0.72, y + math.sin(angle) * cake_radius * 0.72, plate_z + 0.105)
        lathe("Strawberry", m["strawberry"], [(0, 0.03), (0.01, 0.024), (0.016, 0.01), (0.012, -0.002), (0, -0.004)], berry, segments=10)
    lathe("CakeSwirl", m["cream_white"], [(0, 0), (0.024, 0), (0.026, 0.008), (0.014, 0.022), (0.006, 0.03), (0, 0.034)], (x, y, plate_z + 0.105), segments=12)
    # 玻璃罩的轮廓是一个略扁的半球，从盘沿向上收到顶部的小握把。
    profile = [(radius * math.cos(math.radians(step * 15)), radius * 0.82 * math.sin(math.radians(step * 15))) for step in range(6)]
    lathe("CakeDome", m["glass"], [*profile, (0.014, radius * 0.82 + 0.004), (0.02, radius * 0.82 + 0.024), (0, radius * 0.82 + 0.032)], (x, y, plate_z), segments=28)


def bread_basket(m, location):
    """一篮面包：带编织纹的藤篮，铺一块布，里面是几只可颂和圆面包。location 是篮底中心。"""
    x, y, z = location
    lathe("Basket", m["wicker"], [(0, 0), (0.13, 0), (0.17, 0.09), (0.175, 0.095), (0.165, 0.095), (0.125, 0.012), (0, 0.012)], location, segments=28)
    for level in (0.025, 0.05, 0.075):
        torus("BasketBand", m["wicker_dark"], 0.133 + level * 0.44, 0.006, (x, y, z + level), segments=28)
    torus("BasketRim", m["wicker_dark"], 0.171, 0.009, (x, y, z + 0.094), segments=28)
    lathe("BasketCloth", m["linen"], [(0, 0.016), (0.12, 0.02), (0.16, 0.082), (0.184, 0.1), (0.192, 0.088)], location, segments=14)
    # 可颂：一根两头尖、中间粗的弯管。
    for center_x, center_y, turn, lift in [(-0.05, 0.03, 20, 0.085), (0.06, 0.04, 150, 0.09), (0.0, -0.06, 265, 0.085)]:
        points = [(x + center_x + 0.07 * math.cos(math.radians(a)), y + center_y + 0.045 * math.sin(math.radians(a)) - 0.03, z + lift) for a in range(20, 161, 20)]
        radii = [0.01, 0.022, 0.03, 0.034, 0.034, 0.03, 0.022, 0.01]
        spin(lambda points=points, radii=radii: tube("Croissant", m["bread"], points, radii, segments=10), (x + center_x, y + center_y), turn)
    lathe("Bun", m["bread_light"], [(0, 0), (0.035, 0), (0.048, 0.02), (0.04, 0.045), (0.02, 0.058), (0, 0.06)], (x + 0.07, y - 0.055, z + 0.06), segments=16)


def cash_register(m, location):
    """复古收银机，键盘一侧朝 -y，location 是底部中心。

    从下到上：带隔板的钱箱（拉出一半）、收腰的搪瓷机身、阶梯式排开的圆按键、
    顶上的金额窗和弹起的数字牌、一卷吐出一截的小票，侧面是摇柄。边角有黄铜包边。
    """
    x, y, z = location
    # 底座和四只脚。
    box("RegisterBase", m["enamel_sage"], (0.38, 0.38, 0.12), (x, y, z + 0.075), bevel=0.016)
    for foot_x in (-0.15, 0.15):
        for foot_y in (-0.15, 0.15):
            cylinder("RegisterFoot", m["black_metal"], 0.018, 0.016, (x + foot_x, y + foot_y, z), segments=10)
    # 钱箱：拉出一截，里面分成四格，露出几枚硬币。
    box("RegisterDrawer", m["enamel_cream"], (0.32, 0.2, 0.07), (x, y - 0.22, z + 0.07), bevel=0.008)
    box("RegisterDrawerWell", m["wood_dark"], (0.28, 0.13, 0.006), (x, y - 0.24, z + 0.106), bevel=0)
    for index in range(1, 4):
        box("RegisterDrawerDivider", m["enamel_cream"], (0.006, 0.13, 0.02), (x - 0.14 + index * 0.07, y - 0.24, z + 0.112), bevel=0)
    for coin_x, coin_y in [(-0.105, -0.25), (-0.035, -0.23), (0.04, -0.26), (0.105, -0.235)]:
        cylinder("RegisterCoin", m["brass"], 0.014, 0.006, (x + coin_x, y + coin_y, z + 0.109), segments=12)
    rotate(cylinder("RegisterPull", m["brass"], 0.007, 0.12, (x - 0.06, y - 0.325, z + 0.07), segments=10), y=90)
    box("RegisterTrim", m["brass"], (0.385, 0.385, 0.012), (x, y, z + 0.139), bevel=0.003)
    # 机身：后半部分高，前面是斜面键盘。
    box("RegisterBody", m["enamel_sage"], (0.34, 0.19, 0.2), (x, y + 0.08, z + 0.24), bevel=0.03)
    box("RegisterBodyBand", m["brass"], (0.345, 0.195, 0.01), (x, y + 0.08, z + 0.2), bevel=0.002)
    tilt = math.radians(32)
    deck_center = (x, y - 0.075, z + 0.19)
    rotate(box("RegisterDeck", m["black_metal"], (0.32, 0.21, 0.03), deck_center, bevel=0.008), x=32)
    # 按键：五行六列的圆键，每一列一个颜色区，最右一列是大一号的功能键。
    key_colors = ["enamel_cream", "enamel_cream", "enamel_cream", "ceramic_caramel", "ceramic_caramel", "flower_red"]
    for row in range(5):
        for column in range(6):
            along = -0.08 + row * 0.04
            radius = 0.016 if column == 5 else 0.013
            key_base = (
                deck_center[0] - 0.12 + column * 0.048,
                deck_center[1] + along * math.cos(tilt) - 0.014 * math.sin(tilt),
                deck_center[2] + along * math.sin(tilt) + 0.014 * math.cos(tilt),
            )
            key = lathe("RegisterKey", m[key_colors[column]], [(0, 0), (0.005, 0), (0.005, 0.012), (radius, 0.014), (radius, 0.02), (radius - 0.003, 0.023), (0, 0.023)], key_base, segments=12)
            rotate(key, x=32)
    # 金额窗：一个向后仰的小窗，上面弹起三张数字牌。
    box("RegisterDisplay", m["enamel_sage"], (0.26, 0.08, 0.1), (x, y + 0.1, z + 0.385), bevel=0.018)
    box("RegisterWindow", m["black_metal"], (0.2, 0.006, 0.055), (x, y + 0.058, z + 0.385), bevel=0.004)
    for index in range(3):
        box("RegisterFlag", m["enamel_cream"], (0.045, 0.004, 0.06), (x - 0.06 + index * 0.06, y + 0.1, z + 0.46), bevel=0.003)
        box("RegisterFlagMark", m["wood_dark"], (0.02, 0.002, 0.03), (x - 0.06 + index * 0.06, y + 0.097, z + 0.462), bevel=0)
    box("RegisterDisplayTrim", m["brass"], (0.265, 0.085, 0.008), (x, y + 0.1, z + 0.337), bevel=0.002)
    # 机身顶上的小票卷和吐出来的一截纸。
    rotate(cylinder("RegisterPaperRoll", m["cream_white"], 0.028, 0.08, (x - 0.16, y + 0.06, z + 0.35), segments=14), y=90)
    rotate(box("RegisterReceipt", m["cream_white"], (0.07, 0.002, 0.09), (x - 0.12, y + 0.025, z + 0.37), bevel=0), x=38)
    # 侧面的摇柄。
    rotate(lathe("RegisterCrankHub", m["brass"], [(0, 0), (0.024, 0), (0.024, 0.014), (0.012, 0.02), (0, 0.02)], (x + 0.17, y + 0.08, z + 0.24), segments=14), y=90)
    tube("RegisterCrank", m["brass"], [(x + 0.19, y + 0.08, z + 0.24), (x + 0.215, y + 0.08, z + 0.24), (x + 0.215, y + 0.02, z + 0.3), (x + 0.24, y + 0.02, z + 0.3)], 0.007, segments=8)
    rotate(lathe("RegisterCrankKnob", m["wood_dark"], [(0, 0), (0.014, 0.004), (0.018, 0.02), (0.012, 0.04), (0, 0.044)], (x + 0.238, y + 0.02, z + 0.3), segments=12), y=90)


def kettle(m, location):
    """手冲用的细嘴壶：搪瓷壶身、壶盖、S 形细壶嘴和黑色提手。location 是壶底中心，壶嘴朝 -x。"""
    x, y, z = location
    lathe("KettleBody", m["enamel_sage"], [(0, 0), (0.075, 0), (0.085, 0.012), (0.075, 0.1), (0.052, 0.15), (0.05, 0.158), (0, 0.158)], location, segments=24)
    lathe("KettleLid", m["enamel_sage"], [(0, 0), (0.05, 0), (0.046, 0.012), (0.012, 0.022), (0.012, 0.03), (0.018, 0.04), (0, 0.046)], (x, y, z + 0.158), segments=20)
    spout = [(x - 0.07, y, z + 0.035), (x - 0.12, y, z + 0.045), (x - 0.15, y, z + 0.09), (x - 0.155, y, z + 0.14), (x - 0.19, y, z + 0.17)]
    tube("KettleSpout", m["enamel_sage"], spout, [0.012, 0.01, 0.008, 0.007, 0.006], segments=8)
    tube("KettleHandle", m["black_metal"], [(x + 0.06, y, z + 0.14), (x + 0.11, y, z + 0.15), (x + 0.125, y, z + 0.1), (x + 0.11, y, z + 0.045), (x + 0.075, y, z + 0.035)], 0.008, segments=8)


def wall_clock(m, location):
    """挂钟：木圈、奶油色表盘、十二个刻度和两根指针。location 是钟背面的中心，钟面朝 -y。"""
    x, y, z = location

    def face_part(name, material, profile, depth):
        # 旋转体的轴默认竖直，转 90 度让它朝 -y。
        return rotate(lathe(name, m[material], profile, (x, y - depth, z), segments=32), x=90)

    face_part("ClockRim", "wood_dark", [(0, 0), (0.17, 0), (0.17, 0.03), (0.15, 0.04), (0.14, 0.03), (0, 0.03)], 0)
    face_part("ClockFace", "ceramic_cream", [(0, 0), (0.14, 0), (0.14, 0.004), (0, 0.004)], 0.028)
    for hour in range(12):
        angle = math.radians(hour * 30)
        tick = box("ClockTick", m["wood_dark"], (0.008, 0.004, 0.024 if hour % 3 == 0 else 0.014), (x + math.sin(angle) * 0.118, y - 0.034, z + math.cos(angle) * 0.118), bevel=0)
        rotate(tick, y=hour * 30)
    rotate(box("ClockHourHand", m["black_metal"], (0.01, 0.004, 0.075), (x + 0.022, y - 0.037, z + 0.022), bevel=0), y=45)
    rotate(box("ClockMinuteHand", m["black_metal"], (0.007, 0.004, 0.105), (x - 0.038, y - 0.039, z + 0.028), bevel=0), y=-54)
    face_part("ClockPin", "brass", [(0, 0), (0.01, 0), (0.008, 0.008), (0, 0.01)], 0.04)


def mantel_clock(m, location):
    """座钟：圆拱形的木壳加一个小表盘。location 是底部中心，钟面朝 -x。"""
    x, y, z = location
    box("MantelClockBase", m["wood_dark"], (0.07, 0.2, 0.025), (x, y, z + 0.0125), bevel=0.006)
    box("MantelClockBody", m["oak"], (0.06, 0.15, 0.13), (x, y, z + 0.09), bevel=0.028, grain_axis=1)
    rotate(lathe("MantelClockFace", m["ceramic_cream"], [(0, 0), (0.045, 0), (0.045, 0.006), (0, 0.006)], (x - 0.03, y, z + 0.095), segments=20), y=-90)
    rotate(box("MantelClockHand", m["black_metal"], (0.003, 0.005, 0.034), (x - 0.038, y + 0.008, z + 0.104), bevel=0), x=-35)


def framed_picture(m, name, material, width, height, center, facing):
    """画框加画芯。center 是画芯中心，facing 是画面朝向："-y"（挂在后墙）、"+y"（前墙）或 "+x"（左墙）。"""
    x, y, z = center
    frame = 0.035
    if facing == "+x":
        box(f"{name}Frame", m["wood_dark"], (0.024, width + frame * 2, height + frame * 2), (x + 0.012, y, z), bevel=0.006)
        corners = [(x + 0.026, y + width / 2, z - height / 2), (x + 0.026, y - width / 2, z - height / 2), (x + 0.026, y - width / 2, z + height / 2), (x + 0.026, y + width / 2, z + height / 2)]
    else:
        direction = -1 if facing == "-y" else 1
        box(f"{name}Frame", m["wood_dark"], (width + frame * 2, 0.024, height + frame * 2), (x, y + direction * 0.012, z), bevel=0.006)
        left, right = (x - width / 2, x + width / 2) if facing == "-y" else (x + width / 2, x - width / 2)
        face_y = y + direction * 0.026
        corners = [(left, face_y, z - height / 2), (right, face_y, z - height / 2), (right, face_y, z + height / 2), (left, face_y, z + height / 2)]
    picture_quad(name, m[material], corners)


def standing_frame(m, name, material, location, rotation_z=0.0):
    """立在台面上的小相框，向后微微仰着。location 是底边中心，画面默认朝 -y。"""
    x, y, z = location
    spin(lambda: framed_picture(m, name, material, 0.16, 0.16 * 768 / 1376, (x, y, z + 0.085), "-y"), (x, y), rotation_z)


def pour_over_stand(m, location):
    """手冲架：木架上两只陶瓷滤杯，下面各接一只玻璃分享壶。长轴沿 y，location 是底板中心。"""
    x, y, z = location
    box("PourOverBase", m["wood_dark"], (0.16, 0.38, 0.024), (x, y, z + 0.012), bevel=0.008)
    for side in (-1, 1):
        box("PourOverPost", m["wood_dark"], (0.026, 0.026, 0.21), (x, y + side * 0.172, z + 0.125), bevel=0.006)
    box("PourOverTop", m["wood_dark"], (0.13, 0.38, 0.02), (x, y, z + 0.238), bevel=0.008)
    for side in (-1, 1):
        lathe("PourOverDripper", m["ceramic_cream"], [(0.016, 0), (0.056, 0.068), (0.06, 0.072), (0.05, 0.072), (0.014, 0.008)], (x, y + side * 0.09, z + 0.248), segments=20)
        cylinder("PourOverCoffee", m["coffee"], 0.044, 0.045, (x, y + side * 0.09, z + 0.028), radius_top=0.037, segments=20)
        lathe("PourOverServer", m["glass"], [(0, 0), (0.048, 0), (0.05, 0.012), (0.033, 0.1), (0.038, 0.116)], (x, y + side * 0.09, z + 0.024), segments=20)


def siphon(m, location):
    """虹吸壶：木底座、黄铜立杆、酒精灯、下球和上壶。location 是底座中心。"""
    x, y, z = location
    lathe("SiphonBase", m["wood_dark"], [(0, 0), (0.07, 0), (0.07, 0.014), (0.06, 0.022), (0, 0.022)], location, segments=24)
    cylinder("SiphonRod", m["brass"], 0.006, 0.33, (x + 0.058, y, z + 0.02), segments=10)
    box("SiphonClamp", m["brass"], (0.064, 0.014, 0.01), (x + 0.029, y, z + 0.19), bevel=0.003)
    lathe("SiphonBurner", m["steel"], [(0, 0), (0.024, 0), (0.026, 0.022), (0.013, 0.033), (0, 0.033)], (x, y, z + 0.022), segments=16)
    sphere("SiphonCoffee", m["coffee"], 0.046, (x, y, z + 0.118))
    sphere("SiphonBulb", m["glass"], 0.056, (x, y, z + 0.12), segments=16)
    lathe("SiphonUpper", m["glass"], [(0.013, 0), (0.039, 0.022), (0.048, 0.12), (0.05, 0.126)], (x, y, z + 0.174), segments=20)
    cylinder("SiphonLid", m["wood_dark"], 0.05, 0.012, (x, y, z + 0.3), segments=20)


def espresso_machine(m, location):
    """拉杆式意式咖啡机，正面朝 -x（朝向吧台内的过道），location 是底部中心。

    奶油色搪瓷机身配钢制面板：两个带拉杆的冲煮头，各挂一只带木柄的手柄；
    中间是压力表和一排按钮，两侧是蒸汽棒；下面是带格栅的滴水盘，顶上是围着护栏的温杯架。
    """
    x, y, z = location
    width = 0.6
    # 四只脚和底座。
    for foot_x in (-0.16, 0.16):
        for foot_y in (-0.25, 0.25):
            cylinder("EspressoFoot", m["black_metal"], 0.022, 0.03, (x + foot_x, y + foot_y, z), segments=12)
    box("EspressoBase", m["black_metal"], (0.42, width, 0.04), (x, y, z + 0.05), bevel=0.012)
    # 机身：后部是装锅炉的箱体，上面伸出一块向前挑出的顶板。
    box("EspressoBody", m["enamel_cream"], (0.24, width, 0.34), (x + 0.09, y, z + 0.24), bevel=0.035)
    box("EspressoTop", m["enamel_cream"], (0.42, width, 0.075), (x, y, z + 0.445), bevel=0.03)
    box("EspressoBadge", m["brass"], (0.004, 0.16, 0.03), (x - 0.212, y, z + 0.445), bevel=0.002)
    # 钢制的正面板，上面是压力表、一排按钮和两个旋钮。
    box("EspressoPanel", m["steel"], (0.008, width - 0.08, 0.2), (x - 0.034, y, z + 0.29), bevel=0.003)
    for side in (-1, 1):
        dial = lathe("EspressoGauge", m["ceramic_cream"], [(0, 0), (0.034, 0), (0.034, 0.008), (0, 0.01)], (x - 0.04, y + side * 0.045, z + 0.35), segments=20)
        rotate(dial, y=-90)
        rotate(lathe("EspressoGaugeRim", m["brass"], [(0.034, 0), (0.04, 0), (0.04, 0.012), (0.034, 0.012)], (x - 0.04, y + side * 0.045, z + 0.35), segments=20), y=-90)
        rotate(box("EspressoGaugeNeedle", m["flower_red"], (0.003, 0.004, 0.026), (x - 0.052, y + side * 0.045 + 0.006, z + 0.358), bevel=0), x=-side * 35)
        rotate(lathe("EspressoKnob", m["wood_dark"], [(0, 0), (0.02, 0), (0.024, 0.016), (0.016, 0.03), (0, 0.032)], (x - 0.04, y + side * 0.235, z + 0.34), segments=12), y=-90)
    for index in range(4):
        rotate(cylinder("EspressoButton", m["enamel_cream" if index % 2 else "flower_red"], 0.009, 0.01, (x - 0.04, y - 0.045 + index * 0.03, z + 0.26), segments=10), y=-90)
    # 两个冲煮头：钢制的头、向上伸出的拉杆、挂在下面的手柄。
    for side in (-1, 1):
        group_y = y + side * 0.15
        box("EspressoGroupArm", m["steel"], (0.11, 0.07, 0.05), (x - 0.085, group_y, z + 0.37), bevel=0.012)
        cylinder("EspressoGroup", m["steel"], 0.042, 0.05, (x - 0.115, group_y, z + 0.315), segments=20)
        cylinder("EspressoGroupCollar", m["brass"], 0.046, 0.012, (x - 0.115, group_y, z + 0.303), segments=20)
        tube("EspressoLever", m["steel"], [(x - 0.115, group_y, z + 0.4), (x - 0.13, group_y, z + 0.5), (x - 0.19, group_y, z + 0.6)], 0.008, segments=8)
        rotate(lathe("EspressoLeverKnob", m["wood_dark"], [(0, -0.03), (0.016, -0.022), (0.02, 0), (0.014, 0.024), (0, 0.03)], (x - 0.2, group_y, z + 0.615), segments=12), y=-32)
        cylinder("EspressoBasket", m["steel"], 0.036, 0.03, (x - 0.115, group_y, z + 0.272), radius_top=0.04, segments=18)
        tube("EspressoHandle", m["wood_dark"], [(x - 0.15, group_y, z + 0.287), (x - 0.21, group_y, z + 0.28), (x - 0.27, group_y, z + 0.268)], [0.01, 0.013, 0.015], segments=8)
        box("EspressoSpout", m["steel"], (0.03, 0.04, 0.016), (x - 0.115, group_y, z + 0.262), bevel=0.004)
    # 两侧的蒸汽棒：从面板伸出，向下弯。
    for side in (-1, 1):
        wand_y = y + side * 0.285
        tube("EspressoWand", m["steel"], [(x - 0.035, wand_y, z + 0.33), (x - 0.1, wand_y, z + 0.33), (x - 0.13, wand_y, z + 0.28), (x - 0.14, wand_y, z + 0.14)], 0.006, segments=8)
        cylinder("EspressoWandTip", m["black_metal"], 0.008, 0.025, (x - 0.14, wand_y, z + 0.12), segments=8)
    # 滴水盘和上面的格栅。
    box("EspressoTray", m["steel"], (0.19, width - 0.06, 0.03), (x - 0.115, y, z + 0.085), bevel=0.006)
    for index in range(13):
        box("EspressoGrate", m["black_metal"], (0.17, 0.008, 0.006), (x - 0.115, y - 0.24 + index * 0.04, z + 0.102), bevel=0)
    # 温杯架：一圈黄铜护栏，里面倒扣着两排杯子。
    for rail_y in (-width / 2 + 0.02, width / 2 - 0.02):
        box("EspressoRail", m["brass"], (0.38, 0.008, 0.01), (x, y + rail_y, z + 0.525), bevel=0.003)
        for post_x in (-0.18, 0.0, 0.18):
            cylinder("EspressoRailPost", m["brass"], 0.004, 0.045, (x + post_x, y + rail_y, z + 0.482), segments=8)
    box("EspressoRail", m["brass"], (0.008, width - 0.04, 0.01), (x - 0.19, y, z + 0.525), bevel=0.003)
    for row in range(2):
        for column in range(5):
            lathe("EspressoCup", m[MUG_COLORS[(row + column) % 3]], [(0, 0), (0.03, 0), (0.036, 0.05), (0.036, 0.056), (0, 0.056)], (x - 0.08 + row * 0.15, y - 0.21 + column * 0.105, z + 0.483), segments=16)


def grinder(m, location):
    """磨豆机：机身、装着豆子的玻璃豆仓、出粉口。正面朝 -x。location 是底部中心。"""
    x, y, z = location
    box("GrinderBody", m["enamel_sage"], (0.2, 0.16, 0.26), (x, y, z + 0.13), bevel=0.024)
    lathe("GrinderBeans", m["coffee"], [(0, 0), (0.032, 0), (0.064, 0.075), (0, 0.075)], (x, y, z + 0.26), segments=20)
    lathe("GrinderHopper", m["glass"], [(0.036, 0), (0.08, 0.14), (0.083, 0.146)], (x, y, z + 0.26), segments=20)
    lathe("GrinderLid", m["black_metal"], [(0, 0), (0.085, 0), (0.085, 0.01), (0.03, 0.02), (0, 0.02)], (x, y, z + 0.404), segments=20)
    box("GrinderSpout", m["black_metal"], (0.075, 0.055, 0.035), (x - 0.125, y, z + 0.18), bevel=0.008)
    box("GrinderFork", m["steel"], (0.075, 0.095, 0.01), (x - 0.125, y, z + 0.095), bevel=0.003)


def table_lamp(m, location):
    """布罩台灯：黄铜灯座、灯杆和透光的灯罩。location 是灯座底部中心。灯光在 lighting 里加。"""
    x, y, z = location
    lathe("TableLampBase", m["brass"], [(0, 0), (0.06, 0), (0.055, 0.014), (0.014, 0.034), (0.009, 0.18), (0, 0.18)], location, segments=20)
    lathe("TableLampShade", m["lampshade"], [(0.1, 0), (0.055, 0.14), (0.05, 0.14), (0.095, 0)], (x, y, z + 0.16), segments=24)


def menu_stand(m, location):
    """台面上的小立牌：两块木板搭成人字形，正面是一块小黑板。location 是底边中心，正面朝 -y。"""
    x, y, z = location
    rotate(box("MenuStandBoard", m["oak"], (0.16, 0.012, 0.22), (x, y - 0.03, z + 0.105), bevel=0.004, grain_axis=2), x=-14)
    rotate(box("MenuStandBoard", m["oak"], (0.16, 0.012, 0.22), (x, y + 0.03, z + 0.105), bevel=0.004, grain_axis=2), x=14)
    rotate(box("MenuStandSlate", m["chalkboard"], (0.13, 0.004, 0.17), (x, y - 0.038, z + 0.105), bevel=0), x=-14)
    for line in range(4):
        rotate(box("MenuStandChalk", m["cream_white"], (0.085 - line * 0.012, 0.002, 0.007), (x, y - 0.046 + line * 0.0085, z + 0.15 - line * 0.034), bevel=0), x=-14)


def tetsubin(m, location):
    """铁壶：扁圆的壶身、带钮的壶盖、短壶嘴和一道拱起的提梁。location 是壶底中心，壶嘴朝 -x。"""
    x, y, z = location
    lathe("TetsubinBody", m["iron"], [(0, 0), (0.05, 0), (0.085, 0.03), (0.092, 0.06), (0.08, 0.095), (0.05, 0.108), (0, 0.108)], location, segments=24)
    lathe("TetsubinLid", m["iron"], [(0, 0), (0.048, 0), (0.046, 0.008), (0.012, 0.016), (0.014, 0.03), (0.008, 0.036), (0, 0.036)], (x, y, z + 0.108), segments=20)
    tube("TetsubinSpout", m["iron"], [(x - 0.075, y, z + 0.06), (x - 0.105, y, z + 0.075), (x - 0.12, y, z + 0.1)], [0.014, 0.011, 0.009], segments=8)
    tube("TetsubinHandle", m["iron"], _arc((x, y, z + 0.1), 0.085, 12, 168, steps=10), 0.006, segments=8)


def yunomi(m, material, location):
    """汤吞杯：没有把手的直身陶杯，带一圈矮足。location 是杯底中心。"""
    lathe("Yunomi", m[material], [(0, 0), (0.026, 0), (0.026, 0.006), (0.034, 0.012), (0.04, 0.08), (0.036, 0.08), (0.03, 0.016), (0, 0.014)], location, segments=20)


def tea_canister(m, material, location):
    """茶筒：直身圆筒，盖子和筒身之间有一道线，贴着一条奶油色的标签带。location 是筒底中心。"""
    x, y, z = location
    cylinder("TeaCanister", m[material], 0.042, 0.105, location, segments=20)
    cylinder("TeaCanisterLid", m[material], 0.044, 0.04, (x, y, z + 0.107), segments=20)
    cylinder("TeaCanisterLabel", m["ceramic_cream"], 0.0435, 0.045, (x, y, z + 0.03), segments=20)


def kokedama(m, location):
    """苔玉：一只小碟上放着一团青苔，苔球顶上长出几片叶子。location 是碟底中心。"""
    x, y, z = location
    lathe("KokedamaDish", m["ceramic_caramel"], [(0, 0), (0.05, 0), (0.075, 0.012), (0.075, 0.016), (0, 0.008)], location, segments=20)
    sphere("KokedamaMoss", m["moss"], 0.058, (x, y, z + 0.062), segments=14)
    for index in range(5):
        angle = math.radians(index * 72 + 15)
        base = (x + math.cos(angle) * 0.012, y + math.sin(angle) * 0.012, z + 0.11)
        tip = (x + math.cos(angle) * 0.07, y + math.sin(angle) * 0.07, z + 0.2 + (index % 2) * 0.03)
        middle = ((base[0] + tip[0]) / 2, (base[1] + tip[1]) / 2, tip[2] + 0.01)
        tube("KokedamaLeaf", m["leaf"], [base, middle, tip], [0.004, 0.01, 0.002], segments=6)


def single_flower_vase(m, location):
    """一轮插：细颈的小陶瓶里只插一枝花，一朵红花配两片叶子。location 是瓶底中心。"""
    x, y, z = location
    vase(m, "ceramic_caramel", "bottle", location, 0.12)
    tube("SingleFlowerStem", m["stem"], [(x, y, z + 0.115), (x + 0.01, y, z + 0.2), (x + 0.035, y + 0.01, z + 0.27)], 0.003, segments=6)
    for index in range(5):
        angle = math.radians(index * 72)
        sphere("SingleFlowerPetal", m["flower_red"], 0.014, (x + 0.035 + math.cos(angle) * 0.014, y + 0.01 + math.sin(angle) * 0.014, z + 0.275), segments=8)
    sphere("SingleFlowerCenter", m["flower_dried"], 0.009, (x + 0.035, y + 0.01, z + 0.283), segments=8)
    tube("SingleFlowerLeaf", m["leaf"], [(x + 0.012, y, z + 0.2), (x - 0.02, y - 0.01, z + 0.225), (x - 0.045, y - 0.015, z + 0.235)], [0.003, 0.011, 0.002], segments=6)


def zabuton(m, material, location, rotation_z=0.0):
    """座布团：四角饱满的方形坐垫，中心有一处缝线的凹点，四角各一撮线穗。location 是底面中心。"""
    x, y, z = location

    def build():
        box("Zabuton", m[material], (0.42, 0.42, 0.075), (x, y, z + 0.0375), bevel=0.035)
        sphere("ZabutonTuft", m["cream_white"], 0.012, (x, y, z + 0.073), segments=8)
        for corner_x in (-1, 1):
            for corner_y in (-1, 1):
                sphere("ZabutonTassel", m["cream_white"], 0.011, (x + corner_x * 0.19, y + corner_y * 0.19, z + 0.04), segments=8)

    spin(build, (x, y), rotation_z)


def dried_bunch(m, x, y, z, flower):
    """倒挂的干花束：一把向下散开的花茎，茎的末端是一小簇花头。(x, y, z) 是挂点。"""
    cylinder("DriedString", m["paper"], 0.003, 0.05, (x, y, z - 0.05), segments=6)
    torus("DriedTie", m["paper"], 0.024, 0.005, (x, y - 0.004, z - 0.075), segments=12)
    for index in range(11):
        tilt_x = math.radians(((index * 3) % 5 - 2) * 4)
        tilt_y = math.radians((index - 5) * 2.4)
        stem_length = 0.22 + (index % 3) * 0.03
        # 每根茎的根部错开一点：全部从同一点出发会互相埋住，照不到光的根部会把顶点光照拖黑。
        root = (x + (index - 5) * 0.004, y - (index % 3) * 0.005, z - 0.05)
        stem = cylinder("DriedStem", m["stem"], 0.004, stem_length, root, segments=6)
        # 茎从挂点向下伸：绕 x 轴转 180 度后再加上散开的倾角。
        stem.rotation_euler = (math.pi + tilt_x, tilt_y, 0)
        direction = (-math.cos(tilt_x) * math.sin(tilt_y), math.sin(tilt_x), -math.cos(tilt_x) * math.cos(tilt_y))
        head = (root[0] + direction[0] * stem_length, root[1] + direction[1] * stem_length, root[2] + direction[2] * stem_length)
        for cluster, radius in enumerate((0.017, 0.013, 0.013)):
            sphere("DriedHead", m[flower], radius, (head[0] + (cluster - 1) * 0.013, head[1] + (cluster % 2) * 0.01, head[2] + cluster * 0.019), segments=8)


def wicker_basket(m, location, radius=0.12, height=0.2):
    """藤编的圆筐，带几道深色的编织箍。location 是筐底中心。"""
    x, y, z = location
    lathe("WickerBasket", m["wicker"], [(0, 0), (radius, 0), (radius * 1.17, height), (radius * 1.2, height + 0.005), (radius * 1.12, height + 0.005), (radius * 0.96, 0.012), (0, 0.012)], location, segments=24)
    for index in range(1, 4):
        level = height * index / 4
        torus("WickerBasketBand", m["wicker_dark"], radius * (1 + 0.17 * index / 4) + 0.002, 0.006, (x, y, z + level), segments=24)


def build_bar_props(m):
    inner_x = COUNTER_BACK_X - 0.15

    # 吧台长边：从靠后墙一端到转角依次是手冲架、两只虹吸壶、一摞小碟、蛋糕罩。
    pour_over_stand(m, (inner_x, 0.86, COUNTER_TOP_Z))
    siphon(m, (inner_x, 0.5, COUNTER_TOP_Z))
    siphon(m, (inner_x, 0.3, COUNTER_TOP_Z))
    for index in range(5):
        lathe("Saucer", m["ceramic_cream"], SAUCER_PROFILE, (inner_x, 0.06, COUNTER_TOP_Z + index * 0.009), segments=24)
    cake_stand(m, (inner_x - 0.02, -0.32, COUNTER_TOP_Z))
    candle(m, (COUNTER_FRONT_X + 0.1, 0.62, COUNTER_TOP_Z))
    flower_vase(m, (COUNTER_FRONT_X + 0.12, -0.78, COUNTER_TOP_Z), "flower_purple")
    # 顾客一侧摆一杯刚做好的咖啡。
    cup_and_saucer(m, "ceramic_cream", (COUNTER_FRONT_X + 0.05, 0.1, COUNTER_TOP_Z), handle_angle=215)

    # 吧台短边（点单和收银）：小立牌、一篮面包、收银机、蜡烛和小台灯。
    short_y = COUNTER_START_Y + 0.22
    menu_stand(m, (0.72, short_y - 0.14, COUNTER_TOP_Z))
    bread_basket(m, (1.02, short_y + 0.02, COUNTER_TOP_Z))
    spin(lambda: cash_register(m, (1.56, short_y, COUNTER_TOP_Z)), (1.56, short_y), 180)
    candle(m, (1.27, short_y - 0.16, COUNTER_TOP_Z))
    table_lamp(m, (2.18, short_y, COUNTER_TOP_Z))

    # 操作台：咖啡机、磨豆机、细嘴壶、茶壶和几只杯子、奶缸、咖啡豆袋。
    work_x = WORKTOP_FRONT_X + 0.27
    espresso_machine(m, (work_x + 0.02, 0.62, WORKTOP_TOP_Z))
    grinder(m, (work_x + 0.03, 1.1, WORKTOP_TOP_Z))
    spin(lambda: kettle(m, (work_x - 0.02, 1.48, WORKTOP_TOP_Z)), (work_x - 0.02, 1.48), 35)
    # 操作台靠短边的一头：垫着木垫的铁壶和几只汤吞杯。
    cylinder("TetsubinTrivet", m["wood_dark"], 0.07, 0.014, (work_x - 0.02, -0.08, WORKTOP_TOP_Z), segments=20)
    spin(lambda: tetsubin(m, (work_x - 0.02, -0.08, WORKTOP_TOP_Z + 0.014)), (work_x - 0.02, -0.08), -30)
    for index in range(3):
        yunomi(m, MUG_COLORS[index], (work_x + 0.12, -0.3 + index * 0.11, WORKTOP_TOP_Z))
    lathe("MilkPitcher", m["steel"], [(0, 0), (0.044, 0), (0.05, 0.012), (0.04, 0.11), (0.044, 0.12), (0.037, 0.12), (0.035, 0.014), (0, 0.012)], (work_x - 0.12, 0.2, WORKTOP_TOP_Z), segments=20)
    coffee_bag(m, (work_x + 0.12, 1.76, WORKTOP_TOP_Z), rotation_z=15)
    coffee_bag(m, (work_x + 0.03, 1.66, WORKTOP_TOP_Z), rotation_z=-20)

    # 置物架。三个格子的 y 范围：-0.44 ~ 0.30、0.34 ~ 1.08、1.12 ~ 1.86。
    shelf_x = SHELF_FRONT_X + 0.13
    lower_z, middle_z, upper_z = SHELF_TOP_ZS
    # 下层：杯子、豆罐、杯子加一盆小绿植。
    for index in range(5):
        mug(m, MUG_COLORS[index % 3], (shelf_x, -0.36 + index * 0.135, lower_z), handle_angle=200 + (index % 3) * 25)
    for index in range(5):
        bean_jar(m, (shelf_x, 0.43 + index * 0.14, lower_z))
    for index in range(4):
        yunomi(m, MUG_COLORS[(index + 1) % 3], (shelf_x, 1.2 + index * 0.105, lower_z))
    small_plant(m, (shelf_x, 1.72, lower_z), "terracotta", scale=0.8)
    # 中层：书加座钟、杯子、咖啡豆袋加陶瓶。
    book_row(m, (shelf_x, -0.4, middle_z), 0.36, "-x", 0)
    mantel_clock(m, (shelf_x, 0.13, middle_z))
    for index, material in enumerate(["enamel_sage", "linen_azuki", "ceramic_caramel", "enamel_sage", "linen_azuki"]):
        tea_canister(m, material, (shelf_x, 0.44 + index * 0.135, middle_z))
    for index in range(3):
        coffee_bag(m, (shelf_x, 1.21 + index * 0.135, middle_z))
    vase(m, "ceramic_sage", "round", (shelf_x, 1.72, middle_z), 0.17)
    # 上层：豆罐、相框加书、叠起来的碗和一盆垂下藤蔓的绿植。
    for index in range(5):
        bean_jar(m, (shelf_x, -0.36 + index * 0.14, upper_z))
    standing_frame(m, "ShelfPicture", "picture_cup", (shelf_x + 0.03, 0.47, upper_z), rotation_z=-90)
    book_row(m, (shelf_x, 0.66, upper_z), 0.36, "-x", 3)
    for index in range(4):
        lathe("Bowl", m[MUG_COLORS[index % 2]], [(0, 0), (0.038, 0), (0.082, 0.044), (0.076, 0.044), (0.035, 0.009), (0, 0.007)], (shelf_x, 1.25, upper_z + index * 0.018), segments=20)
        lathe("Bowl", m[MUG_COLORS[(index + 1) % 3]], [(0, 0), (0.038, 0), (0.082, 0.044), (0.076, 0.044), (0.035, 0.009), (0, 0.007)], (shelf_x, 1.46, upper_z + index * 0.018), segments=20)
    trailing_plant(m, (shelf_x - 0.02, 1.74, upper_z), "ceramic_cream", [0.42, 0.26, 0.55], (-1, 0))

    # 吧台上方的悬挂搁板：上面摆豆罐、书、藤筐、咖啡豆袋和垂下藤蔓的绿植，靠后墙的一段下面挂着干花。
    canopy_x = (CANOPY_OUTER_X + CANOPY_INNER_X) / 2
    trailing_plant(m, (canopy_x - 0.08, -0.92, CANOPY_TOP_Z), "terracotta", [0.34, 0.2, 0.42], (-1, 0))
    for index in range(3):
        bean_jar(m, (canopy_x, -0.55 + index * 0.14, CANOPY_TOP_Z))
    book_row(m, (canopy_x, -0.06, CANOPY_TOP_Z), 0.34, "-x", 6)
    wicker_basket(m, (canopy_x, 0.55, CANOPY_TOP_Z), radius=0.11, height=0.16)
    for index in range(3):
        coffee_bag(m, (canopy_x, 0.86 + index * 0.13, CANOPY_TOP_Z))
    trailing_plant(m, (canopy_x - 0.08, 1.45, CANOPY_TOP_Z), "ceramic_cream", [0.3, 0.46, 0.24], (-1, 0))
    short_y = (COUNTER_START_Y - 0.12 + CANOPY_SHORT_INNER_Y) / 2
    vase(m, "ceramic_sage", "jug", (0.85, short_y, CANOPY_TOP_Z), 0.2)
    for index in range(2):
        tea_canister(m, ["linen_azuki", "enamel_sage"][index], (1.2 + index * 0.12, short_y, CANOPY_TOP_Z))
    small_plant(m, (1.7, short_y, CANOPY_TOP_Z), "terracotta", scale=0.8)
    wicker_basket(m, (2.1, short_y, CANOPY_TOP_Z), radius=0.11, height=0.16)
    for index, flower in enumerate(["flower_rose", "flower_dried"]):
        dried_bunch(m, CANOPY_OUTER_X - 0.03, 1.25 + index * 0.24, CANOPY_BOTTOM_Z - 0.01, flower)
