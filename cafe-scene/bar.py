"""吧台区的结构：L 形吧台、腰门、圆凳、吧台内靠右墙的操作台和顶天置物架、吧台上方的悬挂搁板。"""

from geometry import box, cylinder, extrude_polygon, lathe, rotate, torus
from room import HALF_DEPTH, HALF_WIDTH, ROOM_HEIGHT

# 吧台台面的上表面高度。角色身高约 1.4 米，台面再高会把她挡住太多。
COUNTER_TOP_Z = 0.95
# 吧台柜体靠顾客一侧的 x 和靠吧台内一侧的 x。
COUNTER_FRONT_X = 0.05
COUNTER_BACK_X = 0.55
# 吧台长边的起止 y：靠店门的一端和靠后墙的一端。
COUNTER_START_Y = -1.0
COUNTER_END_Y = 1.15
# 短边柜体靠吧台内一侧的 y。
COUNTER_SHORT_BACK_Y = -0.5

WORKTOP_TOP_Z = 0.86
WORKTOP_FRONT_X = 1.86
WORKTOP_START_Y = COUNTER_SHORT_BACK_Y + 0.02
SHELF_FRONT_X = 2.12
# 置物架三层层板的上表面高度。
SHELF_TOP_ZS = [1.42, 1.75, 2.08]
# 吧台上方悬挂搁板的下表面和上表面高度，以及它靠顾客一侧和靠吧台内一侧的 x。
CANOPY_BOTTOM_Z = 2.0
CANOPY_TOP_Z = 2.04
CANOPY_OUTER_X = -0.04
CANOPY_INNER_X = 0.46
# 搁板短边靠吧台内一侧的 y。
CANOPY_SHORT_INNER_Y = -0.6


def _stool(m, x, y):
    """圆凳：木凳面、亚麻坐垫、四条外撇的腿和一圈脚踏。"""
    lathe("StoolSeat", m["oak"], [(0, 0.585), (0.15, 0.585), (0.17, 0.595), (0.17, 0.615), (0.155, 0.625), (0, 0.625)], (x, y, 0))
    lathe("StoolCushion", m["linen"], [(0, 0.625), (0.15, 0.625), (0.165, 0.64), (0.16, 0.665), (0.12, 0.678), (0, 0.68)], (x, y, 0))
    for side_x in (-1, 1):
        for side_y in (-1, 1):
            leg = cylinder("StoolLeg", m["oak"], 0.021, 0.6, (x + side_x * 0.15, y + side_y * 0.15, 0), radius_top=0.017, segments=12)
            rotate(leg, x=side_y * 6, y=-side_x * 6)
    torus("StoolFootRing", m["brass"], 0.165, 0.009, (x, y, 0.22))


def build_bar(m):
    body_height = COUNTER_TOP_Z - 0.05
    long_length = COUNTER_END_Y - COUNTER_START_Y
    long_center_y = (COUNTER_START_Y + COUNTER_END_Y) / 2
    depth = COUNTER_BACK_X - COUNTER_FRONT_X

    # 吧台柜体：长边沿 y 方向，短边沿 x 方向接到右墙。柜体本身用深木色，
    # 只在木条之间的缝隙里露出来，读起来是木条后面的阴影。
    box("CounterBody", m["wood_dark"], (depth, long_length, body_height), ((COUNTER_FRONT_X + COUNTER_BACK_X) / 2, long_center_y, body_height / 2), bevel=0.004, grain_axis=2)
    short_length = HALF_WIDTH - COUNTER_BACK_X
    box("CounterBody", m["wood_dark"], (short_length, depth, body_height), (COUNTER_BACK_X + short_length / 2, COUNTER_START_Y + depth / 2, body_height / 2), bevel=0.004, grain_axis=2)
    # 台面：一整块 L 形的板，向顾客一侧挑出 12 厘米。
    overhang = 0.12
    extrude_polygon(
        "CounterTop",
        m["teak"],
        [
            (COUNTER_FRONT_X - overhang, COUNTER_START_Y - overhang),
            (HALF_WIDTH, COUNTER_START_Y - overhang),
            (HALF_WIDTH, COUNTER_SHORT_BACK_Y + 0.02),
            (COUNTER_BACK_X + 0.02, COUNTER_SHORT_BACK_Y + 0.02),
            (COUNTER_BACK_X + 0.02, COUNTER_END_Y + 0.02),
            (COUNTER_FRONT_X - overhang, COUNTER_END_Y + 0.02),
        ],
        body_height,
        COUNTER_TOP_Z,
        bevel=0.008,
        grain_axis=1,
    )

    # 顾客一侧的立面，日式喫茶店常见的做法：从下到上是缩进去的深色踢脚、密排的竖向细木条、
    # 台面下一道横向的收边木条。转角立一根方柱把两条边收住。
    kick_height = 0.1
    rail_height = 0.06
    slat_bottom = kick_height
    slat_top = body_height - rail_height
    slat_height = slat_top - slat_bottom
    slat_pitch = 0.042
    long_slats = round(long_length / slat_pitch)
    for index in range(long_slats):
        y = COUNTER_START_Y + (index + 0.5) * long_length / long_slats
        box("CounterSlat", m["oak"], (0.024, 0.032, slat_height), (COUNTER_FRONT_X - 0.012, y, slat_bottom + slat_height / 2), bevel=0.01, grain_axis=2)
    short_start_x = COUNTER_FRONT_X + 0.03
    short_slats = round((HALF_WIDTH - short_start_x) / slat_pitch)
    for index in range(short_slats):
        x = short_start_x + (index + 0.5) * (HALF_WIDTH - short_start_x) / short_slats
        box("CounterSlat", m["oak"], (0.032, 0.024, slat_height), (x, COUNTER_START_Y - 0.012, slat_bottom + slat_height / 2), bevel=0.01, grain_axis=2)
    box("CounterRail", m["oak"], (0.036, long_length, rail_height), (COUNTER_FRONT_X - 0.018, long_center_y, slat_top + rail_height / 2), bevel=0.008, grain_axis=1)
    box("CounterRail", m["oak"], (HALF_WIDTH - COUNTER_FRONT_X, 0.036, rail_height), ((HALF_WIDTH + COUNTER_FRONT_X) / 2, COUNTER_START_Y - 0.018, slat_top + rail_height / 2), bevel=0.008, grain_axis=0)
    box("CounterKick", m["wood_dark"], (0.02, long_length, kick_height), (COUNTER_FRONT_X + 0.01, long_center_y, kick_height / 2), bevel=0.003)
    box("CounterKick", m["wood_dark"], (HALF_WIDTH - COUNTER_FRONT_X, 0.02, kick_height), ((HALF_WIDTH + COUNTER_FRONT_X) / 2, COUNTER_START_Y + 0.01, kick_height / 2), bevel=0.003)
    box("CounterCornerPost", m["oak"], (0.06, 0.06, body_height), (COUNTER_FRONT_X - 0.012, COUNTER_START_Y - 0.012, body_height / 2), bevel=0.012, grain_axis=2)
    rotate(cylinder("FootRail", m["brass"], 0.014, long_length - 0.2, (COUNTER_FRONT_X - 0.1, COUNTER_START_Y + 0.1, 0.2), segments=16), x=-90)
    for y in (COUNTER_START_Y + 0.2, long_center_y, COUNTER_END_Y - 0.2):
        rotate(cylinder("FootRailBracket", m["brass"], 0.008, 0.1, (COUNTER_FRONT_X - 0.005, y, 0.2), segments=12), y=-90)

    # 腰门：连接吧台长边末端和后墙，和吧台等高，是顾客区进入吧台内的唯一通道。
    # 和吧台立面用同一种语言：下半截是密排的木条，上半截是疏朗的木栅，顶上一条台面同色的压顶。
    gate_x = (COUNTER_FRONT_X + COUNTER_BACK_X) / 2
    gate_length = HALF_DEPTH - COUNTER_END_Y - 0.1
    gate_start_y = COUNTER_END_Y + 0.03
    gate_center_y = gate_start_y + gate_length / 2
    gate_bottom = 0.06
    gate_middle = 0.5
    gate_top = COUNTER_TOP_Z - 0.03
    box("GatePost", m["oak"], (0.07, 0.07, COUNTER_TOP_Z), (gate_x, HALF_DEPTH - 0.035, COUNTER_TOP_Z / 2), bevel=0.008, grain_axis=2)
    for y in (gate_start_y + 0.022, gate_start_y + gate_length - 0.022):
        box("GateStile", m["oak"], (0.045, 0.044, gate_top - gate_bottom), (gate_x, y, (gate_top + gate_bottom) / 2), bevel=0.008, grain_axis=2)
    for z in (gate_bottom + 0.03, gate_middle):
        box("GateRail", m["oak"], (0.045, gate_length, 0.05), (gate_x, gate_center_y, z), bevel=0.008, grain_axis=1)
    inner_length = gate_length - 0.088
    lower_bottom = gate_bottom + 0.055
    lower_top = gate_middle - 0.025
    lower_slats = round(inner_length / 0.036)
    for index in range(lower_slats):
        y = gate_start_y + 0.044 + (index + 0.5) * inner_length / lower_slats
        box("GateSlat", m["oak"], (0.03, 0.03, lower_top - lower_bottom), (gate_x, y, (lower_top + lower_bottom) / 2), bevel=0.009, grain_axis=2)
    box("GateBoard", m["wood_dark"], (0.012, inner_length, lower_top - lower_bottom), (gate_x, gate_center_y, (lower_top + lower_bottom) / 2), bevel=0)
    upper_bottom = gate_middle + 0.025
    upper_bars = 6
    for index in range(upper_bars):
        y = gate_start_y + 0.044 + (index + 0.5) * inner_length / upper_bars
        box("GateBar", m["oak"], (0.022, 0.022, gate_top - upper_bottom), (gate_x, y, (gate_top + upper_bottom) / 2), bevel=0.006, grain_axis=2)
    box("GateCap", m["teak"], (0.075, gate_length + 0.02, 0.03), (gate_x, gate_center_y, COUNTER_TOP_Z - 0.015), bevel=0.008, grain_axis=1)
    for z in (0.3, 0.78):
        cylinder("GateHinge", m["brass"], 0.012, 0.07, (gate_x, HALF_DEPTH - 0.075, z), segments=12)

    # 圆凳：长边外侧四张。短边是点单和收银的位置，不放凳子。
    for y in (-0.72, -0.18, 0.36, 0.9):
        _stool(m, COUNTER_FRONT_X - 0.36, y)

    # 右墙操作台：柜体、台面、柜门和把手。
    worktop_length = HALF_DEPTH - WORKTOP_START_Y
    worktop_center_y = (HALF_DEPTH + WORKTOP_START_Y) / 2
    worktop_depth = HALF_WIDTH - WORKTOP_FRONT_X
    box("WorktopBody", m["oak"], (worktop_depth, worktop_length, WORKTOP_TOP_Z - 0.04), (WORKTOP_FRONT_X + worktop_depth / 2, worktop_center_y, (WORKTOP_TOP_Z - 0.04) / 2), bevel=0.004, grain_axis=2)
    box("WorktopTop", m["teak"], (worktop_depth + 0.03, worktop_length, 0.04), (WORKTOP_FRONT_X + worktop_depth / 2 - 0.015, worktop_center_y, WORKTOP_TOP_Z - 0.02), bevel=0.008, grain_axis=1)
    door_count = 5
    door_width = worktop_length / door_count
    for index in range(door_count):
        y = WORKTOP_START_Y + (index + 0.5) * door_width
        box("WorktopDoor", m["teak"], (0.014, door_width - 0.05, 0.62), (WORKTOP_FRONT_X - 0.007, y, 0.44), bevel=0.004, grain_axis=2)
        rotate(cylinder("WorktopHandle", m["brass"], 0.006, 0.1, (WORKTOP_FRONT_X - 0.03, y + door_width / 2 - 0.08, 0.6), segments=10))

    # 右墙顶天置物架：背板、立柱、三层层板加顶板，每层层板下面贴一条灯带。
    shelf_depth = HALF_WIDTH - SHELF_FRONT_X
    shelf_center_x = SHELF_FRONT_X + shelf_depth / 2
    shelf_bottom = WORKTOP_TOP_Z
    shelf_top = 2.36
    box("ShelfBack", m["oak"], (0.015, worktop_length, shelf_top - shelf_bottom), (HALF_WIDTH - 0.0075, worktop_center_y, (shelf_top + shelf_bottom) / 2), bevel=0, grain_axis=2)
    for index in range(4):
        y = WORKTOP_START_Y + 0.02 + index * (worktop_length - 0.04) / 3
        box("ShelfUpright", m["oak"], (shelf_depth, 0.035, shelf_top - shelf_bottom), (shelf_center_x, y, (shelf_top + shelf_bottom) / 2), bevel=0.004, grain_axis=2)
    for top_z in [*SHELF_TOP_ZS, shelf_top]:
        box("ShelfBoard", m["oak"], (shelf_depth + 0.01, worktop_length, 0.03), (shelf_center_x - 0.005, worktop_center_y, top_z - 0.015), bevel=0.004, grain_axis=1)
        box("ShelfLedStrip", m["led_strip"], (0.012, worktop_length - 0.12, 0.006), (SHELF_FRONT_X + 0.03, worktop_center_y, top_z - 0.034), bevel=0)

    # 吧台上方的悬挂搁板：沿着吧台的 L 形走一圈，用木吊杆挂在天花板下。
    # 搁板上面摆东西，下面挂吊灯，把吧台围成一个更低、更亲密的空间。
    canopy_start_y = COUNTER_START_Y - 0.12
    extrude_polygon(
        "Canopy",
        m["oak"],
        [
            (CANOPY_OUTER_X, canopy_start_y),
            (HALF_WIDTH, canopy_start_y),
            (HALF_WIDTH, CANOPY_SHORT_INNER_Y),
            (CANOPY_INNER_X, CANOPY_SHORT_INNER_Y),
            (CANOPY_INNER_X, HALF_DEPTH),
            (CANOPY_OUTER_X, HALF_DEPTH),
        ],
        CANOPY_BOTTOM_Z,
        CANOPY_TOP_Z,
        bevel=0.006,
        grain_axis=1,
    )
    # 朝顾客一侧的挡板，比搁板略高略低，挡住搁板的侧边和上面物品的底部。
    fascia_z = (CANOPY_BOTTOM_Z + CANOPY_TOP_Z) / 2 + 0.01
    long_length = HALF_DEPTH - canopy_start_y
    box("CanopyFascia", m["oak"], (0.03, long_length, 0.13), (CANOPY_OUTER_X - 0.005, canopy_start_y + long_length / 2, fascia_z), bevel=0.006, grain_axis=1)
    box("CanopyFascia", m["oak"], (HALF_WIDTH - CANOPY_OUTER_X, 0.03, 0.13), ((HALF_WIDTH + CANOPY_OUTER_X) / 2, canopy_start_y - 0.005, fascia_z), bevel=0.006, grain_axis=0)
    for x, y in [(CANOPY_OUTER_X + 0.03, canopy_start_y + 0.03), (CANOPY_OUTER_X + 0.03, 0.4), (CANOPY_OUTER_X + 0.03, HALF_DEPTH - 0.4), (1.25, canopy_start_y + 0.03), (CANOPY_INNER_X - 0.03, CANOPY_SHORT_INNER_Y - 0.03)]:
        box("CanopyHanger", m["wood_dark"], (0.04, 0.04, ROOM_HEIGHT - CANOPY_TOP_Z), (x, y, (ROOM_HEIGHT + CANOPY_TOP_Z) / 2), bevel=0.004, grain_axis=2)
