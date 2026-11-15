"""咖啡店场景的构建入口，由 Blender 以无界面方式运行。

用法：
    /Applications/Blender.app/Contents/MacOS/Blender -b -P packages/yuiju-assets/cafe-scene/build.py -- preview
    /Applications/Blender.app/Contents/MacOS/Blender -b -P packages/yuiju-assets/cafe-scene/build.py -- bake

preview 只渲染几张预览图到 output/preview/，用来检查美术效果；
bake 额外烘焙光照并导出网页端加载的场景文件。
"""

import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).parent))

from bake import bake_and_export, configure_ray_visibility  # noqa: E402
from bar import build_bar  # noqa: E402
from lighting import anchor, build_lighting  # noqa: E402
from materials import OUTPUT_DIR, create_materials  # noqa: E402
from props import build_bar_props  # noqa: E402
from room import build_room  # noqa: E402
from seating import build_seating  # noqa: E402

# 预览机位：名字、相机位置、看向的点。第一个机位同时是网页端的默认机位。
PREVIEW_VIEWS = [
    ("door", (-1.2, -1.62, 1.5), (0.6, 0.3, 1.08)),
    ("bar", (-0.75, -0.55, 1.35), (1.2, 0.3, 1.15)),
    ("seating", (0.0, 1.6, 1.55), (-1.9, -0.6, 0.9)),
    ("entrance", (-0.6, 1.5, 1.55), (0.6, -1.9, 1.1)),
    ("display", (1.1, -0.9, 1.3), (1.9, -1.9, 0.95)),
]

# 角色在吧台内的站位（脚底）。
CHARACTER_POSITION = (1.12, 0.12, 0)


def setup_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    preferences = bpy.context.preferences.addons["cycles"].preferences
    preferences.compute_device_type = "METAL"
    preferences.get_devices()
    for device in preferences.devices:
        device.use = device.type == "METAL"
    scene.cycles.device = "GPU"
    scene.cycles.max_bounces = 6
    scene.cycles.caustics_reflective = False
    scene.cycles.caustics_refractive = False
    # 房间是封闭的，世界环境光照不进来，设成纯黑。
    scene.world = bpy.data.worlds.new("World")
    scene.world.color = (0, 0, 0)
    # 预览渲染和网页端使用同一种保留颜色的色调映射，预览里看到的就是网页里的观感。
    scene.view_settings.view_transform = "Khronos PBR Neutral"
    return scene


def render_previews(scene):
    scene.cycles.samples = 160
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.image_settings.file_format = "PNG"
    camera_data = bpy.data.cameras.new("PreviewCamera")
    camera_data.angle = math.radians(80)
    camera_data.clip_start = 0.05
    camera = bpy.data.objects.new("PreviewCamera", camera_data)
    scene.collection.objects.link(camera)
    scene.camera = camera
    for name, position, target in PREVIEW_VIEWS:
        camera.location = position
        camera.rotation_euler = (Vector(target) - Vector(position)).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = str(OUTPUT_DIR / "preview" / f"{name}.png")
        bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(camera)


def main():
    mode = sys.argv[sys.argv.index("--") + 1]
    scene = setup_scene()
    materials = create_materials()
    build_room(materials)
    build_bar(materials)
    build_bar_props(materials)
    build_seating(materials)
    build_lighting(materials)
    # 机位和角色站位以锚点的形式带进导出文件，网页端按名字读取。
    anchor("Anchor_camera", PREVIEW_VIEWS[0][1])
    anchor("Anchor_camera_target", PREVIEW_VIEWS[0][2])
    anchor("Anchor_character", CHARACTER_POSITION)
    configure_ray_visibility(scene)
    if mode == "preview":
        render_previews(scene)
    else:
        # 参数形如 bake 或 bake:256，冒号后面是烘焙采样数。
        samples = int(mode.split(":")[1]) if ":" in mode else 1024
        bake_and_export(scene, samples)


main()
