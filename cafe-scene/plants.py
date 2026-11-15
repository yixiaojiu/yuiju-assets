"""自制的绿植：小盆栽、落地大叶植物、垂吊的藤蔓。

叶片是带弧度的简化造型，颜色平涂，符合场景的手绘画风。一株植物的全部叶片合在一个网格里。
"""

import math

import bmesh
from mathutils import Matrix, Vector

from geometry import cylinder, finish, lathe, tube


def _add_leaf(bm, base, yaw, pitch, length, width, droop):
    """往 bm 里加一片叶子。

    叶子从 base 伸出：yaw 是水平朝向，pitch 是叶柄处上翘的角度（都是度），
    droop 是叶尖下垂的程度（0 为平直）。叶片两侧略微上翻，形成一道中脉。
    """
    matrix = Matrix.Translation(base) @ Matrix.Rotation(math.radians(yaw), 4, "Z") @ Matrix.Rotation(math.radians(pitch), 4, "X")
    rows = 7
    columns = 5
    grid = []
    for row in range(rows + 1):
        t = row / rows
        # 叶形：中段最宽，两头收窄；留一点最小宽度，避免出现面积为零的面。
        half_width = width / 2 * max(math.sin(math.pi * t) ** 0.75 * (1 - 0.2 * t), 0.08)
        line = []
        for column in range(columns):
            side = column / (columns - 1) * 2 - 1
            local = Vector((side * half_width, length * t, -droop * length * t * t + abs(side) * half_width * 0.4))
            line.append(bm.verts.new(matrix @ local))
        grid.append(line)
    for row in range(rows):
        for column in range(columns - 1):
            bm.faces.new([grid[row][column], grid[row][column + 1], grid[row + 1][column + 1], grid[row + 1][column]])


def _finish_leaves(name, bm, material):
    bm.loops.layers.uv.verify()
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return finish(name, bm, material, (0, 0, 0))


def _pot(name, material, soil, location, radius, height):
    """上大下小的花盆，带一圈盆沿，盆里是土。location 是盆底中心。"""
    x, y, z = location
    lathe(
        name,
        material,
        [(0, 0), (radius * 0.72, 0), (radius * 0.95, height * 0.86), (radius * 1.06, height * 0.88), (radius * 1.06, height), (radius * 0.9, height), (radius * 0.86, height * 0.9), (0, height * 0.9)],
        location,
        segments=24,
    )
    cylinder(f"{name}Soil", soil, radius * 0.88, 0.01, (x, y, z + height * 0.88), segments=24)


def small_plant(m, location, pot_material, leaf_material="leaf", scale=1.0):
    """小盆栽：一圈向外舒展的叶片。location 是盆底中心，整株高约 0.26 米乘 scale。"""
    x, y, z = location
    _pot("PlantPot", m[pot_material], m["soil"], location, 0.06 * scale, 0.085 * scale)
    bm = bmesh.new()
    base = Vector((x, y, z + 0.08 * scale))
    for index in range(13):
        ring = index % 3
        _add_leaf(bm, base, index * 137.5, 62 - ring * 22, (0.13 + ring * 0.03) * scale, 0.055 * scale, 0.25 + ring * 0.2)
    _finish_leaves("PlantLeaves", bm, m[leaf_material])


def floor_plant(m, location, height=1.25):
    """落地的大叶植物：陶盆里几根高低不同的茎，每根茎顶上一片大叶子。location 是盆底中心。"""
    x, y, z = location
    _pot("FloorPlantPot", m["terracotta"], m["soil"], location, 0.17, 0.3)
    leaves = bmesh.new()
    dark_leaves = bmesh.new()
    stems = [(20, 1.0, 0.16), (100, 0.82, 0.2), (170, 0.93, 0.13), (245, 0.72, 0.22), (310, 0.86, 0.18), (60, 0.6, 0.24), (210, 0.55, 0.26)]
    for index, (yaw, reach, lean) in enumerate(stems):
        direction = Vector((math.sin(math.radians(yaw)), math.cos(math.radians(yaw)), 0))
        top_z = z + 0.28 + (height - 0.28) * reach
        root = Vector((x, y, z + 0.27)) + direction * 0.03
        tip = Vector((x, y, top_z)) + direction * lean * (height - 0.28)
        middle = (root + tip) / 2 - direction * 0.04
        tube("FloorPlantStem", m["stem"], [root, middle, tip], [0.008, 0.007, 0.005], segments=6)
        # 叶子从茎顶向外伸出并下垂；yaw 是绕 z 轴从 +y 转向 -x 的角度，所以取负。
        _add_leaf(dark_leaves if index % 3 == 0 else leaves, tip, -yaw, 18 - index * 3, 0.3 - index * 0.012, 0.2 - index * 0.008, 0.55)
    _finish_leaves("FloorPlantLeaves", leaves, m["leaf"])
    _finish_leaves("FloorPlantLeavesDark", dark_leaves, m["leaf_dark"])


def trailing_plant(m, location, pot_material, lengths, toward):
    """垂吊的藤蔓：小花盆里垂下几条藤，每条藤上交错长着小叶子。

    location 是盆底中心，lengths 是每条藤垂下的长度，toward 是藤垂出盆沿的水平方向 (dx, dy)。
    """
    x, y, z = location
    _pot("TrailingPot", m[pot_material], m["soil"], location, 0.055, 0.075)
    leaves = bmesh.new()
    out = Vector((toward[0], toward[1], 0)).normalized()
    side = Vector((-out.y, out.x, 0))
    for index, length in enumerate(lengths):
        offset = side * ((index - (len(lengths) - 1) / 2) * 0.035)
        start = Vector((x, y, z + 0.07)) + offset
        rim = start + out * 0.065 + Vector((0, 0, 0.012))
        path = [start, rim]
        steps = max(int(length / 0.05), 2)
        for step in range(1, steps + 1):
            sway = math.sin(step * 1.3 + index * 2.1) * 0.012
            path.append(rim + out * 0.012 + side * sway + Vector((0, 0, -length * step / steps)))
        tube("TrailingVine", m["stem"], path, 0.003, segments=5)
        for step in range(1, steps + 1):
            point = path[step + 1]
            _add_leaf(leaves, point, step * 97 + index * 40, -25 - (step % 3) * 12, 0.045, 0.034, 0.3)
    # 盆口也长着几片叶子，把花盆和藤连起来。
    for index in range(7):
        _add_leaf(leaves, Vector((x, y, z + 0.07)), index * 51, 40, 0.06, 0.04, 0.4)
    _finish_leaves("TrailingLeaves", leaves, m["leaf"])
