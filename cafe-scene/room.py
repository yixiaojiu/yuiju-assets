"""房间外壳：地板、墙、天花板、护墙板、障子纸窗、店门和推拉式的后厨门。"""

from geometry import box, cylinder, quad, tube

ROOM_WIDTH = 4.8
ROOM_DEPTH = 3.8
ROOM_HEIGHT = 2.4
HALF_WIDTH = ROOM_WIDTH / 2
HALF_DEPTH = ROOM_DEPTH / 2

WAINSCOT_HEIGHT = 0.95
# 店门在前墙上的中心 x 和后厨门在后墙上的中心 x。
ENTRANCE_X = -0.92
KITCHEN_DOOR_X = 1.25
DOOR_WIDTH = 0.84
DOOR_HEIGHT = 2.02


def _wainscot(m, start, end, fixed, axis):
    """沿一面墙铺竖向的护墙板。axis 是墙延伸的轴（0 为 x，1 为 y），fixed 是板面中心在另一根轴上的位置。"""
    plank_width = 0.14
    count = round((end - start) / plank_width)
    width = (end - start) / count
    for index in range(count):
        along = start + (index + 0.5) * width
        size = (width - 0.004, 0.018, WAINSCOT_HEIGHT) if axis == 0 else (0.018, width - 0.004, WAINSCOT_HEIGHT)
        center = (along, fixed, WAINSCOT_HEIGHT / 2) if axis == 0 else (fixed, along, WAINSCOT_HEIGHT / 2)
        box("Wainscot", m["oak"], size, center, bevel=0.003, grain_axis=2)
    rail_size = (end - start, 0.035, 0.04) if axis == 0 else (0.035, end - start, 0.04)
    rail_center = ((start + end) / 2, fixed, WAINSCOT_HEIGHT + 0.02) if axis == 0 else (fixed, (start + end) / 2, WAINSCOT_HEIGHT + 0.02)
    box("WainscotRail", m["oak"], rail_size, rail_center, bevel=0.005)


def _door(m, x, wall_y, facing):
    """一扇关着的门：门框和门扇。facing 为 1 表示门在后墙（朝 -y 看到门），为 -1 表示在前墙。门后不建模。"""
    front = wall_y - facing * 0.03
    for side in (-1, 1):
        box("DoorFrame", m["oak"], (0.08, 0.1, DOOR_HEIGHT + 0.08), (x + side * (DOOR_WIDTH / 2 + 0.04), wall_y - facing * 0.05, (DOOR_HEIGHT + 0.08) / 2), bevel=0.006, grain_axis=2)
    box("DoorFrame", m["oak"], (DOOR_WIDTH + 0.16, 0.1, 0.08), (x, wall_y - facing * 0.05, DOOR_HEIGHT + 0.04), bevel=0.006, grain_axis=0)
    box("DoorSlab", m["oak"], (DOOR_WIDTH, 0.045, DOOR_HEIGHT), (x, front, DOOR_HEIGHT / 2), bevel=0.004, grain_axis=2)
    return front - facing * 0.0225


def build_room(m):
    # 地板、天花板和四面墙都是只从屋内看的单面。
    quad("Floor", m["floor"], [(-HALF_WIDTH, -HALF_DEPTH, 0), (HALF_WIDTH, -HALF_DEPTH, 0), (HALF_WIDTH, HALF_DEPTH, 0), (-HALF_WIDTH, HALF_DEPTH, 0)], grain_axis=1)
    quad("Ceiling", m["ceiling"], [(-HALF_WIDTH, HALF_DEPTH, ROOM_HEIGHT), (HALF_WIDTH, HALF_DEPTH, ROOM_HEIGHT), (HALF_WIDTH, -HALF_DEPTH, ROOM_HEIGHT), (-HALF_WIDTH, -HALF_DEPTH, ROOM_HEIGHT)])
    quad("WallBack", m["wall"], [(-HALF_WIDTH, HALF_DEPTH, 0), (HALF_WIDTH, HALF_DEPTH, 0), (HALF_WIDTH, HALF_DEPTH, ROOM_HEIGHT), (-HALF_WIDTH, HALF_DEPTH, ROOM_HEIGHT)])
    quad("WallFront", m["wall"], [(HALF_WIDTH, -HALF_DEPTH, 0), (-HALF_WIDTH, -HALF_DEPTH, 0), (-HALF_WIDTH, -HALF_DEPTH, ROOM_HEIGHT), (HALF_WIDTH, -HALF_DEPTH, ROOM_HEIGHT)])
    quad("WallLeft", m["wall"], [(-HALF_WIDTH, -HALF_DEPTH, 0), (-HALF_WIDTH, HALF_DEPTH, 0), (-HALF_WIDTH, HALF_DEPTH, ROOM_HEIGHT), (-HALF_WIDTH, -HALF_DEPTH, ROOM_HEIGHT)])
    quad("WallRight", m["wall"], [(HALF_WIDTH, HALF_DEPTH, 0), (HALF_WIDTH, -HALF_DEPTH, 0), (HALF_WIDTH, -HALF_DEPTH, ROOM_HEIGHT), (HALF_WIDTH, HALF_DEPTH, ROOM_HEIGHT)])

    # 护墙板：后墙和前墙在门的两侧断开；右墙被操作台和陈列架挡住，不铺。
    door_half = DOOR_WIDTH / 2 + 0.08
    _wainscot(m, -HALF_WIDTH, KITCHEN_DOOR_X - door_half, HALF_DEPTH - 0.009, 0)
    _wainscot(m, KITCHEN_DOOR_X + door_half, HALF_WIDTH, HALF_DEPTH - 0.009, 0)
    _wainscot(m, -HALF_WIDTH, ENTRANCE_X - door_half, -HALF_DEPTH + 0.009, 0)
    _wainscot(m, ENTRANCE_X + door_half, HALF_WIDTH, -HALF_DEPTH + 0.009, 0)
    _wainscot(m, -HALF_DEPTH, HALF_DEPTH, -HALF_WIDTH + 0.009, 1)
    # 墙和天花板交界处的木顶线。
    box("Crown", m["oak"], (ROOM_WIDTH, 0.03, 0.06), (0, HALF_DEPTH - 0.015, ROOM_HEIGHT - 0.03), bevel=0.006)
    box("Crown", m["oak"], (ROOM_WIDTH, 0.03, 0.06), (0, -HALF_DEPTH + 0.015, ROOM_HEIGHT - 0.03), bevel=0.006)
    box("Crown", m["oak"], (0.03, ROOM_DEPTH, 0.06), (-HALF_WIDTH + 0.015, 0, ROOM_HEIGHT - 0.03), bevel=0.006)
    box("Crown", m["oak"], (0.03, ROOM_DEPTH, 0.06), (HALF_WIDTH - 0.015, 0, ROOM_HEIGHT - 0.03), bevel=0.006)

    # 左墙的窗。障子纸不透明，看不到窗外。
    window_y = -0.15
    window_width = 1.2
    window_bottom = 1.05
    window_top = 2.0
    wall_x = -HALF_WIDTH
    # 障子纸窗：外框、窗台，两扇并排的障子，每扇是细木格子压着一张透光的和纸。
    box("WindowFrame", m["wood_dark"], (0.07, window_width + 0.16, 0.07), (wall_x + 0.035, window_y, window_top + 0.035), bevel=0.006, grain_axis=1)
    box("WindowSill", m["wood_dark"], (0.14, window_width + 0.22, 0.04), (wall_x + 0.07, window_y, window_bottom - 0.02), bevel=0.006, grain_axis=1)
    for side in (-1, 1):
        box("WindowFrame", m["wood_dark"], (0.07, 0.07, window_top - window_bottom), (wall_x + 0.035, window_y + side * (window_width / 2 + 0.035), (window_top + window_bottom) / 2), bevel=0.006, grain_axis=2)
    panel_width = window_width / 2
    panel_height = window_top - window_bottom
    panel_center_z = (window_top + window_bottom) / 2
    for side in (-1, 1):
        panel_y = window_y + side * panel_width / 2
        # 两扇障子一前一后错开，像真的推拉窗。
        panel_x = wall_x + 0.03 + (0.012 if side == 1 else 0)
        box("ShojiPaper", m["washi_dusk"], (0.004, panel_width - 0.02, panel_height - 0.02), (panel_x, panel_y, panel_center_z), bevel=0)
        for edge in (-1, 1):
            box("ShojiStile", m["wood_dark"], (0.022, 0.03, panel_height), (panel_x + 0.008, panel_y + edge * (panel_width / 2 - 0.015), panel_center_z), bevel=0.003, grain_axis=2)
            box("ShojiRail", m["wood_dark"], (0.022, panel_width, 0.03), (panel_x + 0.008, panel_y, panel_center_z + edge * (panel_height / 2 - 0.015)), bevel=0.003, grain_axis=1)
        for index in range(1, 3):
            box("ShojiBar", m["wood_dark"], (0.012, 0.012, panel_height - 0.06), (panel_x + 0.006, panel_y - panel_width / 2 + index * panel_width / 3, panel_center_z), bevel=0.002, grain_axis=2)
        for index in range(1, 5):
            box("ShojiBar", m["wood_dark"], (0.012, panel_width - 0.06, 0.012), (panel_x + 0.006, panel_y, window_bottom + index * panel_height / 5), bevel=0.002, grain_axis=1)

    # 店门：实木门扇，上方一小块磨砂玻璃透出暮色，下方两块凹板。
    entrance_face = _door(m, ENTRANCE_X, -HALF_DEPTH, -1)
    box("EntrancePane", m["frosted_dusk"], (0.44, 0.012, 0.5), (ENTRANCE_X, entrance_face, 1.6), bevel=0)
    box("EntrancePaneBar", m["oak"], (0.03, 0.02, 0.5), (ENTRANCE_X, entrance_face + 0.006, 1.6), bevel=0.003, grain_axis=2)
    box("EntrancePaneBar", m["oak"], (0.44, 0.02, 0.03), (ENTRANCE_X, entrance_face + 0.006, 1.6), bevel=0.003, grain_axis=0)
    box("EntrancePanel", m["teak"], (0.6, 0.012, 0.8), (ENTRANCE_X, entrance_face, 0.62), bevel=0.004, grain_axis=2)
    cylinder("EntranceHandle", m["brass"], 0.011, 0.24, (ENTRANCE_X + 0.33, entrance_face + 0.04, 0.95), segments=12)

    # 店门内侧挂一块"营业中"的小木牌。
    sign_face = entrance_face + 0.03
    box("EntranceSign", m["teak"], (0.3, 0.012, 0.2), (ENTRANCE_X, sign_face - 0.008, 1.2), bevel=0.004, grain_axis=0)
    sign = quad("EntranceSignFace", m["sign_open"], [(ENTRANCE_X + 0.14, sign_face, 1.11), (ENTRANCE_X - 0.14, sign_face, 1.11), (ENTRANCE_X - 0.14, sign_face, 1.29), (ENTRANCE_X + 0.14, sign_face, 1.29)])
    # 贴图是 16:9 的，文字在中间，只取中间一块。
    for loop_index, uv in enumerate([(0.2, 0.12), (0.8, 0.12), (0.8, 0.92), (0.2, 0.92)]):
        sign.data.uv_layers.active.data[loop_index].uv = uv
    for side in (-1, 1):
        tube("EntranceSignString", m["paper"], [(ENTRANCE_X + side * 0.12, sign_face - 0.008, 1.3), (ENTRANCE_X, sign_face - 0.004, 1.37)], 0.002, segments=5)

    # 后厨门：和店门不同，是一扇日式推拉门。下半截是竖格子压着的实木板，上半截是木格子压着的纸，
    # 透出厨房里的暖光；门上方是滑轨，门边是一个嵌入式的拉手。门后不建模。
    door_face = HALF_DEPTH - 0.05
    door_left = KITCHEN_DOOR_X - DOOR_WIDTH / 2
    for side in (-1, 1):
        box("KitchenDoorPost", m["wood_dark"], (0.07, 0.08, DOOR_HEIGHT + 0.06), (KITCHEN_DOOR_X + side * (DOOR_WIDTH / 2 + 0.035), HALF_DEPTH - 0.04, (DOOR_HEIGHT + 0.06) / 2), bevel=0.006, grain_axis=2)
    box("KitchenDoorTrack", m["wood_dark"], (DOOR_WIDTH + 0.5, 0.09, 0.07), (KITCHEN_DOOR_X + 0.18, HALF_DEPTH - 0.045, DOOR_HEIGHT + 0.065), bevel=0.006, grain_axis=0)
    box("KitchenDoorSlab", m["oak"], (DOOR_WIDTH, 0.03, 0.86), (KITCHEN_DOOR_X, door_face, 0.45), bevel=0.004, grain_axis=2)
    for index in range(7):
        box("KitchenDoorSlat", m["wood_dark"], (0.022, 0.014, 0.8), (door_left + 0.07 + index * (DOOR_WIDTH - 0.14) / 6, door_face - 0.02, 0.45), bevel=0.003, grain_axis=2)
    paper_bottom = 0.9
    paper_height = DOOR_HEIGHT - paper_bottom - 0.02
    box("KitchenDoorPaper", m["washi_warm"], (DOOR_WIDTH - 0.04, 0.004, paper_height), (KITCHEN_DOOR_X, door_face, paper_bottom + paper_height / 2), bevel=0)
    for side in (-1, 1):
        box("KitchenDoorStile", m["wood_dark"], (0.04, 0.03, DOOR_HEIGHT - 0.02), (KITCHEN_DOOR_X + side * (DOOR_WIDTH / 2 - 0.02), door_face - 0.004, (DOOR_HEIGHT - 0.02) / 2 + 0.01), bevel=0.004, grain_axis=2)
    for z in (paper_bottom, DOOR_HEIGHT - 0.02):
        box("KitchenDoorRail", m["wood_dark"], (DOOR_WIDTH, 0.03, 0.04), (KITCHEN_DOOR_X, door_face - 0.004, z), bevel=0.004, grain_axis=0)
    for index in range(1, 4):
        box("KitchenDoorBar", m["wood_dark"], (0.014, 0.014, paper_height), (door_left + index * DOOR_WIDTH / 4, door_face - 0.008, paper_bottom + paper_height / 2), bevel=0.002, grain_axis=2)
    for index in range(1, 5):
        box("KitchenDoorBar", m["wood_dark"], (DOOR_WIDTH - 0.06, 0.014, 0.014), (KITCHEN_DOOR_X, door_face - 0.008, paper_bottom + index * paper_height / 5), bevel=0.002, grain_axis=0)
    box("KitchenDoorPull", m["black_metal"], (0.03, 0.01, 0.1), (door_left + 0.075, door_face - 0.022, 1.0), bevel=0.004)
