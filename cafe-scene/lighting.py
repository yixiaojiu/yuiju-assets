"""灯具和光源。灯具本体是场景里的物体；光源只在 Blender 里参与烘焙，不导出到网页端。

灯光设计见 coverage/咖啡馆交互/场景美术.md：环境光压低，角落和天花板是暗的；
靠很多小的暖光源点亮，吊灯在下方打出清楚的光圈，最亮的区域是吧台；窗口透出一点冷色的暮光。
"""

import math

import bpy

from bar import (
    CANOPY_BOTTOM_Z,
    CANOPY_INNER_X,
    CANOPY_OUTER_X,
    CANOPY_SHORT_INNER_Y,
    COUNTER_FRONT_X,
    COUNTER_START_Y,
    COUNTER_TOP_Z,
    SHELF_FRONT_X,
)
from geometry import cylinder, lathe, sphere
from room import HALF_DEPTH, HALF_WIDTH, KITCHEN_DOOR_X, ROOM_HEIGHT
from seating import (
    BOOKSHELF_START_X,
    BOOKSHELF_TOP_Z,
    CHALKBOARD_X,
    SCONCE_Z,
    STRING_LIGHT_END_X,
    STRING_LIGHT_START_X,
    STRING_LIGHT_Z,
    TABLE_TOP_Z,
    TABLE_X,
    TABLE_YS,
)

# 店内暖光源统一的颜色。
WARM = (1.0, 0.78, 0.54)


def point_light(name, location, power, radius=0.03, color=WARM):
    """点光源，power 是 Blender 的辐射功率（瓦）。radius 越大阴影越柔和。"""
    data = bpy.data.lights.new(name, "POINT")
    data.energy = power
    data.color = color
    data.shadow_soft_size = radius
    light = bpy.data.objects.new(name, data)
    light.location = location
    bpy.context.scene.collection.objects.link(light)
    return light


def spot_light(name, location, power, cone_degrees, radius=0.04, color=WARM):
    """竖直向下的聚光灯。cone_degrees 是光锥的全角，边缘做了柔化。"""
    data = bpy.data.lights.new(name, "SPOT")
    data.energy = power
    data.color = color
    data.spot_size = math.radians(cone_degrees)
    data.spot_blend = 0.55
    data.shadow_soft_size = radius
    light = bpy.data.objects.new(name, data)
    light.location = location
    bpy.context.scene.collection.objects.link(light)
    return light


def anchor(name, location):
    """一个空物体，把位置带到导出的场景文件里，网页端按名字读取。"""
    empty = bpy.data.objects.new(name, None)
    empty.location = location
    bpy.context.scene.collection.objects.link(empty)
    return empty


def pendant(m, index, x, y, bulb_z, hang_z, power, size=1.0):
    """吊灯：电线、黄铜灯头和一只小号的乳白玻璃灯罩，昭和喫茶店里常见的那种。

    hang_z 是电线上端的高度（天花板或吧台上方的搁板底面）。
    光由两盏灯组成：一盏向下的聚光灯在台面上打出光圈，一盏很弱的点光源表现灯罩向四周透出的光。
    同时在灯罩口留一个锚点，网页端在这里画体积光锥。size 是灯罩的缩放。
    """
    top = bulb_z + 0.05 * size
    cylinder("PendantCord", m["black_metal"], 0.003, hang_z - top - 0.035, (x, y, top + 0.035), segments=8)
    lathe("PendantCap", m["brass"], [(0, 0), (0.024 * size, 0), (0.026 * size, 0.022), (0.012, 0.04), (0, 0.04)], (x, y, top - 0.004), segments=16)
    # 灯罩是一只开口朝下的钟形玻璃罩，罩口略微外翻。
    shade = [(0.074, -0.085), (0.068, -0.075), (0.066, -0.04), (0.056, -0.005), (0.04, 0.025), (0.02, 0.045), (0, 0.05)]
    lathe("PendantShade", m["opal_glass"], [(radius * size, height * size) for radius, height in shade], (x, y, bulb_z), segments=28)
    sphere("PendantBulb", m["bulb"], 0.02 * size, (x, y, bulb_z - 0.04 * size), segments=10)
    spot_light("PendantSpot", (x, y, bulb_z - 0.07 * size), power, 104)
    point_light("PendantGlow", (x, y, bulb_z - 0.02 * size), power * 0.07, radius=0.05 * size)
    anchor(f"Anchor_cone_{index}", (x, y, bulb_z - 0.085 * size))


def build_lighting(m):
    canopy_x = (CANOPY_OUTER_X + CANOPY_INNER_X) / 2
    # 吧台长边上方四盏、短边上方两盏，都挂在悬挂搁板下面，挂得低而密。
    for index, y in enumerate((-0.72, -0.24, 0.24, 0.72)):
        pendant(m, index, canopy_x, y, 1.6, CANOPY_BOTTOM_Z, 5)
    for index, x in enumerate((1.05, 1.75)):
        pendant(m, 4 + index, x, (COUNTER_START_Y - 0.12 + CANOPY_SHORT_INNER_Y) / 2, 1.6, CANOPY_BOTTOM_Z, 5)
    # 长椅两张小桌上方各一盏，从天花板垂下来，灯罩大一号。
    pendant(m, 6, TABLE_X, TABLE_YS[0], 1.5, ROOM_HEIGHT, 4.5, size=1.25)
    pendant(m, 7, TABLE_X, TABLE_YS[1], 1.5, ROOM_HEIGHT, 4.5, size=1.25)

    # 置物架灯带：灯带本体只有几毫米宽，实际照亮架子的是每个格子里的这几盏小灯。
    for z in (1.34, 1.67, 2.0):
        for y in (-0.07, 0.71, 1.49):
            point_light("ShelfLight", (SHELF_FRONT_X + 0.05, y, z), 0.42, radius=0.1)

    # 台灯：收银机旁一盏，矮书架上一盏。
    point_light("TableLampLight", (2.18, COUNTER_START_Y + 0.22, COUNTER_TOP_Z + 0.23), 1.5, radius=0.05)
    point_light("TableLampLight", (BOOKSHELF_START_X + 0.16, HALF_DEPTH - 0.17, BOOKSHELF_TOP_Z + 0.23), 1.5, radius=0.05)
    # 黑板上方的壁灯，照亮黑板和旁边的墙面。
    point_light("SconceLight", (CHALKBOARD_X, HALF_DEPTH - 0.19, SCONCE_Z - 0.13), 2.2, radius=0.03)
    # 后墙的串灯：沿线几盏很弱的光，在墙上留下一排暖色的光晕。
    for index in range(4):
        x = STRING_LIGHT_START_X + (index + 0.5) * (STRING_LIGHT_END_X - STRING_LIGHT_START_X) / 4
        point_light("StringLight", (x, HALF_DEPTH - 0.06, STRING_LIGHT_Z - 0.08), 0.28, radius=0.06)
    # 蜡烛：吧台两支、小桌各一支、书架一支。
    candles = [
        (COUNTER_FRONT_X + 0.1, 0.62, COUNTER_TOP_Z),
        (1.27, COUNTER_START_Y + 0.06, COUNTER_TOP_Z),
        (TABLE_X - 0.14, TABLE_YS[0] + 0.12, TABLE_TOP_Z),
        (TABLE_X - 0.14, TABLE_YS[1] + 0.12, TABLE_TOP_Z),
        (BOOKSHELF_START_X + 0.66, HALF_DEPTH - 0.23, BOOKSHELF_TOP_Z),
    ]
    for x, y, z in candles:
        point_light("CandleLight", (x, y, z + 0.075), 0.22, radius=0.012, color=(1.0, 0.58, 0.28))

    # 障子纸窗的透光：窗外是暮色，和纸透出偏冷的微光。纸面本身不参与照明计算，
    # 所以用一盏不可见的面光源从窗的位置向屋里照，在长椅和小桌上留下一点冷色，和暖灯形成对比。
    dusk = bpy.data.lights.new("ShojiGlow", "AREA")
    dusk.energy = 5
    dusk.color = (0.52, 0.62, 1.0)
    dusk.shape = "RECTANGLE"
    dusk.size = 0.9
    dusk.size_y = 1.15
    glow = bpy.data.objects.new("ShojiGlow", dusk)
    glow.location = (-HALF_WIDTH + 0.07, -0.15, 1.525)
    # 面光源默认朝 -z 照，绕 y 轴转 -90 度后朝 +x（屋内）。
    glow.rotation_euler = (0, math.radians(-90), 0)
    glow.visible_camera = False
    bpy.context.scene.collection.objects.link(glow)

    # 后厨门的纸格透出厨房里的暖光。
    point_light("KitchenDoorGlow", (KITCHEN_DOOR_X, HALF_DEPTH - 0.14, 1.5), 0.9, radius=0.25)
    # 吧台内靠操作台一侧的一点补光，避免操作台完全陷在暗处。
    point_light("BarFill", (1.5, 0.6, 2.2), 1.0, radius=0.2)
