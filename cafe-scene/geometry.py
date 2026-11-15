"""建模基础函数：带倒角的方块、旋转体、管子、多边形拉伸、布帘。

坐标约定（Blender）：站在店门向内看，+x 向右，+y 指向后墙，+z 向上，原点在地板中心，单位米。
画风规则见 coverage/咖啡馆交互/场景美术.md：造型简化、边角圆润，所以倒角默认比真实家具大。
"""

import math

import bmesh
import bpy
from mathutils import Matrix, Vector


def finish(name, bm, material, location, sharp_angle=35):
    """把 bmesh 落成场景里的物体：平滑着色，夹角超过 sharp_angle 度的边保持硬边。"""
    for face in bm.faces:
        face.smooth = True
    for edge in bm.edges:
        if len(edge.link_faces) == 2 and edge.calc_face_angle() > math.radians(sharp_angle):
            edge.smooth = False
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(material)
    obj = bpy.data.objects.new(name, mesh)
    obj.location = location
    bpy.context.scene.collection.objects.link(obj)
    return obj


def _project_uv(bm, material, location, grain_axis):
    """按面法线做方盒投影，UV 以米为单位再除以材质的平铺尺寸，保证不同物体上的纹理大小一致。

    木纹贴图的纹路沿贴图纵向。grain_axis 指定木纹沿物体的哪根轴（0 / 1 / 2），
    面内不含这根轴时取面内较长的那根。
    """
    tile = material.get("tile", 1.0)
    uv_layer = bm.loops.layers.uv.verify()
    lows = [min(v.co[axis] for v in bm.verts) for axis in range(3)]
    highs = [max(v.co[axis] for v in bm.verts) for axis in range(3)]
    extents = [highs[axis] - lows[axis] for axis in range(3)]
    for face in bm.faces:
        normal = face.normal
        dominant = max(range(3), key=lambda axis: abs(normal[axis]))
        first, second = [axis for axis in range(3) if axis != dominant]
        if grain_axis in (first, second):
            along = grain_axis
        else:
            along = first if extents[first] >= extents[second] else second
        across = second if along == first else first
        for loop in face.loops:
            position = loop.vert.co + Vector(location)
            loop[uv_layer].uv = (position[across] / tile, position[along] / tile)


def box(name, material, size, center, bevel=0.006, grain_axis=None):
    """带圆角的长方体。size 是 (x, y, z) 三个方向的尺寸，center 是中心点。"""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    for vert in bm.verts:
        vert.co = Vector((vert.co.x * size[0], vert.co.y * size[1], vert.co.z * size[2]))
    if bevel > 0:
        # 倒角不能超过最短边的一半，否则几何体会自相交。
        offset = min(bevel, min(size) * 0.45)
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=offset, segments=3, profile=0.5, affect="EDGES")
    bm.normal_update()
    _project_uv(bm, material, center, grain_axis)
    return finish(name, bm, material, center)


def extrude_polygon(name, material, points, z_bottom, z_top, bevel=0.006, grain_axis=None):
    """把 xy 平面上的多边形（逆时针的点列）从 z_bottom 拉伸到 z_top，用于 L 形台面这类非矩形的板。"""
    bm = bmesh.new()
    face = bm.faces.new([bm.verts.new((x, y, z_bottom)) for x, y in points])
    extruded = bmesh.ops.extrude_face_region(bm, geom=[face])
    top_verts = [element for element in extruded["geom"] if isinstance(element, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, verts=top_verts, vec=(0, 0, z_top - z_bottom))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    if bevel > 0:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=3, profile=0.5, affect="EDGES")
    bm.normal_update()
    _project_uv(bm, material, (0, 0, 0), grain_axis)
    return finish(name, bm, material, (0, 0, 0))


def quad(name, material, corners, grain_axis=None):
    """单面的四边形，用于墙、地板、天花板这类只从房间内看的大面。corners 是逆时针的四个角点。"""
    bm = bmesh.new()
    bm.faces.new([bm.verts.new(corner) for corner in corners])
    bm.normal_update()
    _project_uv(bm, material, (0, 0, 0), grain_axis)
    return finish(name, bm, material, (0, 0, 0))


def curtain(name, material, span, height, location, folds=9, amplitude=0.035):
    """一片垂挂的布帘：沿 y 方向展开 span 米，褶皱朝 x 方向起伏，正面朝 +x，location 是帘子上沿的中点。"""
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.verify()
    tile = material.get("tile", 1.0)
    columns = folds * 12
    rows = 6
    grid = []
    for row in range(rows + 1):
        drop = height * row / rows
        line = []
        for column in range(columns + 1):
            along = span * (column / columns - 0.5)
            # 褶皱越往下越舒展，上沿被挂环收紧。
            wave = math.sin(column / columns * folds * 2 * math.pi) * amplitude * (0.6 + 0.4 * row / rows)
            line.append((bm.verts.new((wave, along, -drop)), column / columns * span * 1.5 / tile, drop / tile))
        grid.append(line)
    for row in range(rows):
        for column in range(columns):
            corners = [grid[row][column], grid[row + 1][column], grid[row + 1][column + 1], grid[row][column + 1]]
            face = bm.faces.new([corner[0] for corner in corners])
            for loop, (_, u, v) in zip(face.loops, corners):
                loop[uv_layer].uv = (u, v)
    # 布帘是单面的，光照只烘焙在正面。让正面统一朝 +x（朝向房间），否则会把背光的那一面烘焙出来。
    bm.normal_update()
    if sum(face.normal.x for face in bm.faces) < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    return finish(name, bm, material, location)


def lathe(name, material, profile, location, segments=32):
    """旋转体。profile 是从下到上的 (半径, 高度) 点列，绕 z 轴旋转一圈；半径为 0 的点收成一个顶点。"""
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.verify()
    rings = []
    for radius, height in profile:
        if radius == 0:
            rings.append([bm.verts.new((0, 0, height))])
        else:
            ring = []
            for step in range(segments):
                angle = 2 * math.pi * step / segments
                ring.append(bm.verts.new((radius * math.cos(angle), radius * math.sin(angle), height)))
            rings.append(ring)
    lengths = [0.0]
    for (radius_a, height_a), (radius_b, height_b) in zip(profile, profile[1:]):
        lengths.append(lengths[-1] + math.hypot(radius_b - radius_a, height_b - height_a))
    for index in range(len(rings) - 1):
        lower, upper = rings[index], rings[index + 1]
        for step in range(segments):
            following = (step + 1) % segments
            if len(lower) == 1 and len(upper) == 1:
                continue
            if len(lower) == 1:
                corners = [(lower[0], step + 0.5, index), (upper[following], step + 1, index + 1), (upper[step], step, index + 1)]
            elif len(upper) == 1:
                corners = [(lower[step], step, index), (lower[following], step + 1, index), (upper[0], step + 0.5, index + 1)]
            else:
                corners = [
                    (lower[step], step, index),
                    (lower[following], step + 1, index),
                    (upper[following], step + 1, index + 1),
                    (upper[step], step, index + 1),
                ]
            face = bm.faces.new([corner[0] for corner in corners])
            for loop, (_, u_step, ring_index) in zip(face.loops, corners):
                loop[uv_layer].uv = (u_step / segments, lengths[ring_index] * 4)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    # 旋转体的轮廓点不多，硬边阈值放宽一些，瓶子和灯罩的曲面才是圆润的而不是一圈圈棱。
    return finish(name, bm, material, location, sharp_angle=62)


def cylinder(name, material, radius, height, location, radius_top=None, segments=32):
    """实心圆柱或圆台，location 是底面圆心。"""
    top = radius if radius_top is None else radius_top
    return lathe(name, material, [(0, 0), (radius, 0), (top, height), (0, height)], location, segments)


def sphere(name, material, radius, location, segments=12):
    """球体，location 是球心。"""
    profile = [(radius * math.sin(math.pi * step / 8), -radius * math.cos(math.pi * step / 8)) for step in range(1, 8)]
    return lathe(name, material, [(0, -radius), *profile, (0, radius)], location, segments)


def torus(name, material, radius, tube_radius, location, segments=32):
    """水平放置的圆环，location 是环心。"""
    profile = []
    for step in range(13):
        angle = 2 * math.pi * step / 12
        profile.append((radius + tube_radius * math.cos(angle), tube_radius * math.sin(angle)))
    return lathe(name, material, profile, location, segments)


def tube(name, material, points, radius, segments=10):
    """沿一串点弯曲的圆管，两端封口，用于壶嘴、把手、灯臂、藤蔓。

    points 是世界坐标下的路径点。radius 是一个数，或者和 points 等长的列表（管子粗细沿路径变化）。
    """
    path = [Vector(point) for point in points]
    radii = radius if isinstance(radius, (list, tuple)) else [radius] * len(path)
    bm = bmesh.new()
    bm.loops.layers.uv.verify()
    rings = []
    normal = (path[1] - path[0]).normalized().orthogonal().normalized()
    for index, point in enumerate(path):
        if index == 0:
            tangent = (path[1] - path[0]).normalized()
        elif index == len(path) - 1:
            tangent = (path[index] - path[index - 1]).normalized()
        else:
            tangent = ((path[index + 1] - path[index]).normalized() + (path[index] - path[index - 1]).normalized()).normalized()
        # 把上一圈的朝向投影到当前切线的垂直平面上，沿路径传递，管子才不会扭。
        normal = (normal - tangent * normal.dot(tangent)).normalized()
        binormal = tangent.cross(normal)
        ring = []
        for step in range(segments):
            angle = 2 * math.pi * step / segments
            ring.append(bm.verts.new(point + (normal * math.cos(angle) + binormal * math.sin(angle)) * radii[index]))
        rings.append(ring)
    for lower, upper in zip(rings, rings[1:]):
        for step in range(segments):
            following = (step + 1) % segments
            bm.faces.new([lower[step], lower[following], upper[following], upper[step]])
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return finish(name, bm, material, (0, 0, 0))


def rotate(obj, x=0.0, y=0.0, z=0.0):
    """设置物体的欧拉旋转，单位度，返回物体本身方便链式书写。"""
    obj.rotation_euler = (math.radians(x), math.radians(y), math.radians(z))
    return obj


def spin(build, pivot, degrees):
    """执行 build() 创建一组物体，再把它们整体绕 pivot 所在的竖直轴旋转 degrees 度。

    道具的建模函数都按固定朝向写；需要换朝向时用它包一层，例如把正面朝 -y 的收银机转去朝 +y。
    """
    before = set(bpy.data.objects)
    build()
    turn = Matrix.Translation((pivot[0], pivot[1], 0)) @ Matrix.Rotation(math.radians(degrees), 4, "Z") @ Matrix.Translation((-pivot[0], -pivot[1], 0))
    for obj in set(bpy.data.objects) - before:
        obj.matrix_basis = turn @ obj.matrix_basis
