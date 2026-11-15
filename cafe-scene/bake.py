"""光照烘焙和导出。

场景里的物体按材质分成五组，各自合并成一个物体后导出：
- Room：大件的结构和家具，光照烘焙成一张光照贴图（第二套 UV）。
- Props：小件道具和高面数的 CC0 模型，光照烘焙到顶点色。
- Emissive：灯泡、灯带、烛火、灯罩，网页端按自发光显示。
- Reflective：钢和黄铜，网页端用房间全景图做反射。
- Glass：玻璃，网页端换成透明材质。

烘焙结果是线性的光照强度，可能大于 1。存成 8 位贴图和顶点色之前统一除以 LIGHT_SCALE，
这个系数写在 Room 和 Props 的自定义属性里，网页端读出来再乘回去。
"""

import math
from pathlib import Path

import bpy
import numpy

# 网页端加载的最终产物放在 dashboard 的静态资源目录下（不进 git）。
EXPORT_DIR = Path(__file__).parents[3] / "apps" / "dashboard" / "public" / "large"
LIGHT_SCALE = 4.0
# 烘焙出的原始光照贴图（线性浮点），降噪前的中间产物。
RAW_LIGHTMAP_PATH = Path(__file__).parent / "output" / "lightmap-raw.exr"
DENOISED_LIGHTMAP_PATH = Path(__file__).parent / "output" / "lightmap-denoised.exr"
LIGHTMAP_SIZE = 4096
# 最长边超过这个尺寸、面数又不多的物体用光照贴图；其余用顶点色。
LIGHTMAP_MIN_DIMENSION = 0.45
LIGHTMAP_MAX_POLYGONS = 6000


def _select_only(objects):
    """把选中集合设为 objects，第一个为活动物体。无界面模式下编辑模式和烘焙依赖真实的选中状态。"""
    for obj in bpy.context.view_layer.objects:
        obj.select_set(False)
    for obj in objects:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]


def _group_of(obj):
    material = obj.material_slots[0].material
    shader = material.node_tree.nodes["Principled BSDF"]
    if shader.inputs["Emission Strength"].default_value > 0:
        return "Emissive"
    if material.name == "Glass":
        return "Glass"
    if shader.inputs["Metallic"].default_value > 0.5:
        return "Reflective"
    if max(obj.dimensions) > LIGHTMAP_MIN_DIMENSION and len(obj.data.polygons) < LIGHTMAP_MAX_POLYGONS:
        return "Room"
    return "Props"


def configure_ray_visibility(scene):
    """设置发光体和玻璃在光线追踪里的可见性，预览渲染和烘焙都要先调用。

    - 灯泡、灯带、烛火、灯罩：很小的发光体直接参与照明会产生大量噪点，它们的照明由 lighting 里
      对应位置的光源负责，发光体本身只负责被看见；同时不投影，否则会挡住放在自己内部的光源。
    - 玻璃罩和玻璃罐：不挡光，里面的东西才不会被烘焙成黑的。
    """
    for obj in scene.objects:
        if obj.type != "MESH":
            continue
        group = _group_of(obj)
        if group == "Emissive":
            obj.visible_diffuse = False
            obj.visible_glossy = False
            obj.visible_shadow = False
        if group == "Glass":
            obj.visible_diffuse = False
            obj.visible_shadow = False


def _join_groups(scene):
    """把网格物体按组合并，返回 {组名: 合并后的物体}。"""
    members = {}
    for obj in [obj for obj in scene.objects if obj.type == "MESH"]:
        # 合并时 UV 按名字对齐。CC0 模型的 UV 名字各不相同，有的还带多余的第二套 UV，
        # 这里统一成只有一套名为 UVMap 的 UV，否则合并后会多出全是 0 的 UV 层。
        uv_layers = obj.data.uv_layers
        while len(uv_layers) > 1:
            uv_layers.remove(uv_layers[-1])
        uv_layers[0].name = "UVMap"
        members.setdefault(_group_of(obj), []).append(obj)
    groups = {}
    for name, objects in members.items():
        _select_only(objects)
        bpy.ops.object.join()
        objects[0].name = name
        objects[0].data.name = name
        objects[0]["bake"] = {"Room": "lightmap", "Props": "vertex"}.get(name, "none")
        objects[0]["lightScale"] = LIGHT_SCALE
        groups[name] = objects[0]
    return groups


def _bake(scene, obj, target, samples):
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    # 限制单条间接光路径的亮度上限，去掉零星的异常亮点。
    scene.cycles.sample_clamp_indirect = 3
    _select_only([obj])
    bpy.ops.object.bake(type="DIFFUSE", pass_filter={"DIRECT", "INDIRECT"}, target=target, uv_layer="Lightmap" if target == "IMAGE_TEXTURES" else "", margin=8, use_clear=True)


def _denoise_lightmap():
    """用合成器的降噪节点处理原始光照贴图，返回降噪后的图像。

    Cycles 烘焙不支持降噪，而灯罩内壁这类又小又亮的反光面会在光照贴图上留下大量噪点。
    降噪放在一个独立的空场景里做，这样渲染合成结果时不会把整个咖啡店再渲染一遍。
    """
    scene = bpy.data.scenes.new("LightmapDenoise")
    tree = bpy.data.node_groups.new("LightmapDenoise", "CompositorNodeTree")
    scene.compositing_node_group = tree
    source = tree.nodes.new("CompositorNodeImage")
    source.image = bpy.data.images.load(str(RAW_LIGHTMAP_PATH))
    denoise = tree.nodes.new("CompositorNodeDenoise")
    tree.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    output = tree.nodes.new("NodeGroupOutput")
    tree.links.new(source.outputs["Image"], denoise.inputs["Image"])
    tree.links.new(denoise.outputs["Image"], output.inputs["Image"])

    camera = bpy.data.objects.new("LightmapDenoiseCamera", bpy.data.cameras.new("LightmapDenoiseCamera"))
    scene.collection.objects.link(camera)
    scene.camera = camera
    scene.render.resolution_x = LIGHTMAP_SIZE
    scene.render.resolution_y = LIGHTMAP_SIZE
    scene.render.image_settings.file_format = "OPEN_EXR"
    scene.render.image_settings.color_depth = "32"
    scene.render.filepath = str(DENOISED_LIGHTMAP_PATH)
    bpy.ops.render.render(write_still=True, scene=scene.name)
    return bpy.data.images.load(str(DENOISED_LIGHTMAP_PATH))


def _bake_lightmap(scene, room, samples):
    """给 Room 展开第二套 UV，烘焙光照贴图，降噪后存成 sRGB 编码的 JPEG。"""
    mesh = room.data
    mesh.uv_layers.new(name="Lightmap")
    mesh.uv_layers["Lightmap"].active = True
    # 材质采样颜色贴图时继续使用第一套 UV。
    mesh.uv_layers[0].active_render = True
    _select_only([room])
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.002, area_weight=0.0, correct_aspect=True, scale_to_bounds=False)
    bpy.ops.object.mode_set(mode="OBJECT")

    image = bpy.data.images.new("Lightmap", LIGHTMAP_SIZE, LIGHTMAP_SIZE, float_buffer=True, is_data=True)
    for slot in room.material_slots:
        nodes = slot.material.node_tree.nodes
        target = nodes.new("ShaderNodeTexImage")
        target.name = "LightmapTarget"
        target.image = image
        nodes.active = target
    _bake(scene, room, "IMAGE_TEXTURES", samples)
    for slot in room.material_slots:
        nodes = slot.material.node_tree.nodes
        nodes.remove(nodes["LightmapTarget"])

    image.filepath_raw = str(RAW_LIGHTMAP_PATH)
    image.file_format = "OPEN_EXR"
    image.save()

    denoised = _denoise_lightmap()
    pixels = numpy.empty(LIGHTMAP_SIZE * LIGHTMAP_SIZE * 4, dtype=numpy.float32)
    denoised.pixels.foreach_get(pixels)
    pixels = pixels.reshape(-1, 4)
    scaled = numpy.clip(pixels[:, :3] / LIGHT_SCALE, 0, 1)
    encoded = numpy.where(scaled <= 0.0031308, scaled * 12.92, 1.055 * numpy.power(scaled, 1 / 2.4) - 0.055)
    output = bpy.data.images.new("LightmapOutput", LIGHTMAP_SIZE, LIGHTMAP_SIZE, alpha=False)
    output_pixels = numpy.ones((LIGHTMAP_SIZE * LIGHTMAP_SIZE, 4), dtype=numpy.float32)
    output_pixels[:, :3] = encoded
    output.pixels.foreach_set(output_pixels.ravel())
    output.filepath_raw = str(EXPORT_DIR / "cafe-lightmap.jpg")
    output.file_format = "JPEG"
    output.save(quality=92)


def _bake_vertex_colors(scene, props, samples):
    """把 Props 的光照烘焙到顶点色，并缩放到 0 ~ 1。"""
    mesh = props.data
    for attribute in list(mesh.color_attributes):
        mesh.color_attributes.remove(attribute)
    light = mesh.color_attributes.new("Light", "FLOAT_COLOR", "POINT")
    mesh.color_attributes.active_color = light
    mesh.color_attributes.render_color_index = 0
    _bake(scene, props, "VERTEX_COLORS", samples)
    colors = numpy.empty(len(light.data) * 4, dtype=numpy.float32)
    light.data.foreach_get("color", colors)
    colors = colors.reshape(-1, 4)
    # 顶点色没法像光照贴图那样用降噪器处理：把每个顶点和相邻顶点做两轮平均，抹掉采样噪点。
    edges = numpy.empty(len(mesh.edges) * 2, dtype=numpy.int32)
    mesh.edges.foreach_get("vertices", edges)
    edges = edges.reshape(-1, 2)
    for _ in range(2):
        total = colors.copy()
        count = numpy.ones(len(colors), dtype=numpy.float32)
        numpy.add.at(total, edges[:, 0], colors[edges[:, 1]])
        numpy.add.at(total, edges[:, 1], colors[edges[:, 0]])
        numpy.add.at(count, edges[:, 0], 1)
        numpy.add.at(count, edges[:, 1], 1)
        colors = total / count[:, None]
    colors[:, :3] = numpy.clip(colors[:, :3] / LIGHT_SCALE, 0, 1)
    colors[:, 3] = 1
    light.data.foreach_set("color", colors.ravel())


def _render_environment(scene):
    """从房间中央渲染一张全景图，网页端用它给金属和玻璃做反射。"""
    camera_data = bpy.data.cameras.new("EnvironmentCamera")
    camera_data.type = "PANO"
    camera_data.panorama_type = "EQUIRECTANGULAR"
    camera = bpy.data.objects.new("EnvironmentCamera", camera_data)
    camera.location = (-0.7, -0.1, 1.35)
    camera.rotation_euler = (math.radians(90), 0, 0)
    scene.collection.objects.link(camera)
    scene.camera = camera
    scene.cycles.samples = 96
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 1024
    scene.render.resolution_y = 512
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 90
    scene.render.filepath = str(EXPORT_DIR / "cafe-environment.jpg")
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(camera)


def _strip_for_export(scene):
    """导出前精简材质：网页端只用颜色贴图，去掉粗糙度和法线贴图，减小场景文件。"""
    for material in bpy.data.materials:
        if not material.node_tree:
            continue
        nodes = material.node_tree.nodes
        shader = nodes.get("Principled BSDF")
        if not shader:
            continue
        for input_name in ("Roughness", "Normal", "Metallic", "Specular IOR Level", "Alpha"):
            socket = shader.inputs.get(input_name)
            if socket:
                for link in list(socket.links):
                    material.node_tree.links.remove(link)
        if not material.name == "Glass":
            shader.inputs["Transmission Weight"].default_value = 0


def bake_and_export(scene, samples):
    """烘焙光照并导出网页端加载的三个文件：cafe-scene.glb、cafe-lightmap.jpg、cafe-environment.jpg。"""
    _render_environment(scene)
    groups = _join_groups(scene)
    _bake_lightmap(scene, groups["Room"], samples)
    _bake_vertex_colors(scene, groups["Props"], samples)
    _strip_for_export(scene)
    bpy.ops.export_scene.gltf(
        filepath=str(EXPORT_DIR / "cafe-scene.glb"),
        export_format="GLB",
        export_texcoords=True,
        export_extras=True,
        export_lights=False,
        export_yup=True,
        export_apply=False,
        export_vertex_color="ACTIVE",
        export_active_vertex_color_when_no_material=True,
        export_image_format="AUTO",
    )
    for name, obj in groups.items():
        print(f"GROUP {name}: {len(obj.data.polygons)} faces, {len(obj.material_slots)} materials")
