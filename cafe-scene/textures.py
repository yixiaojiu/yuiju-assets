"""用代码生成手绘质感的贴图：木纹、木地板、墙面、亚麻布。

画风规则见 coverage/咖啡馆交互/场景美术.md 的"渲染风格"：干净的底色加几道画出来的纹路，
不用照片扫描的材质。所有贴图都由周期函数构成，上下左右可以无缝平铺。
"""

from pathlib import Path

import bpy
import numpy

TEXTURES_DIR = Path(__file__).parent / "output" / "textures"
SIZE = 1024


def _grid():
    """返回贴图上每个像素的 (u, v) 坐标，范围 0 ~ 1。"""
    axis = (numpy.arange(SIZE, dtype=numpy.float32) + 0.5) / SIZE
    return numpy.meshgrid(axis, axis)


def _periodic_noise(seed, frequency_u, frequency_v, terms=10):
    """可无缝平铺的平滑噪声，取值大致在 -1 ~ 1。

    由若干个整数频率的正弦波叠加而成；frequency_u / frequency_v 是两个方向上的最高频率，
    两者差别越大，噪声在一个方向上拉得越长。
    """
    random = numpy.random.default_rng(seed)
    u, v = _grid()
    total = numpy.zeros((SIZE, SIZE), dtype=numpy.float32)
    for _ in range(terms):
        wave_u = random.integers(-frequency_u, frequency_u + 1)
        wave_v = random.integers(-frequency_v, frequency_v + 1)
        total += numpy.sin(2 * numpy.pi * (wave_u * u + wave_v * v) + random.uniform(0, 2 * numpy.pi))
    return total / numpy.abs(total).max()


def _smoothstep(low, high, value):
    t = numpy.clip((value - low) / (high - low), 0, 1)
    return t * t * (3 - 2 * t)


def _rgb(color):
    """0xRRGGBB 转成 0 ~ 1 的 sRGB 三元组。"""
    return numpy.array([((color >> shift) & 0xFF) / 255 for shift in (16, 8, 0)], dtype=numpy.float32)


def _mix(color_a, color_b, factor):
    """按 factor（二维数组，0 取 color_a，1 取 color_b）在两个颜色之间插值，得到 (SIZE, SIZE, 3)。"""
    return _rgb(color_a) + (_rgb(color_b) - _rgb(color_a)) * factor[..., None]


def _grain(seed, rings, u_offset=0.0):
    """手绘木纹的明暗图案，木纹沿 v 方向延伸，取值 0 ~ 1。

    rings 是一张贴图宽度内的纹路条数。纹路被低频噪声轻微扭曲，边缘用平滑阶跃收成柔和的色带，
    读起来像画上去的几道木纹，而不是照片里细碎的纤维。
    """
    u, _ = _grid()
    warp = _periodic_noise(seed, 2, 1)
    bands = numpy.sin(2 * numpy.pi * (rings * (u + u_offset) + warp * 0.3))
    broad = _smoothstep(-0.25, 0.55, bands)
    # 色带里再叠一层更细的线，增加一点笔触感。
    fine = numpy.sin(2 * numpy.pi * (rings * 4 * (u + u_offset) + warp * 1.6 + _periodic_noise(seed + 1, 3, 1) * 0.4))
    return numpy.clip(broad * 0.82 + _smoothstep(0.2, 0.95, fine) * 0.18, 0, 1)


def _save(name, pixels):
    """把 (SIZE, SIZE, 3) 的 sRGB 像素存成 JPEG，返回 Blender 图像。"""
    image = bpy.data.images.new(name, SIZE, SIZE, alpha=False)
    rgba = numpy.ones((SIZE, SIZE, 4), dtype=numpy.float32)
    rgba[..., :3] = numpy.clip(pixels, 0, 1)
    image.pixels.foreach_set(rgba.ravel())
    TEXTURES_DIR.mkdir(parents=True, exist_ok=True)
    image.filepath_raw = str(TEXTURES_DIR / f"{name}.jpg")
    image.file_format = "JPEG"
    image.save(quality=92)
    return image


def wood(name, light, dark, seed):
    """一整块木板的贴图：light 是底色，dark 是纹路的颜色，木纹沿贴图纵向。"""
    pixels = _mix(light, dark, _grain(seed, 7) * 0.6)
    # 大面积的明暗起伏，避免整块板一个亮度。
    pixels *= 1 + _periodic_noise(seed + 2, 1, 1, terms=4)[..., None] * 0.035
    return _save(name, pixels)


def plank_floor(name, light, dark, seam, seed):
    """木地板：8 列木板，木纹沿贴图纵向；每块板的色调略有不同，端头接缝逐列错开。"""
    random = numpy.random.default_rng(seed)
    u, v = _grid()
    columns = 8
    column = numpy.floor(u * columns).astype(numpy.int32)
    # 每列在纵向上被接缝分成两块板，接缝位置逐列错开。
    joint = random.uniform(0, 1, columns)[column]
    piece = column * 2 + (v > joint)
    tone = random.uniform(-0.07, 0.07, columns * 2)[piece]
    grain = numpy.zeros((SIZE, SIZE), dtype=numpy.float32)
    for index in range(columns):
        inside = column == index
        grain[inside] = _grain(seed + index, 5, u_offset=random.uniform(0, 1))[inside]
    pixels = _mix(light, dark, grain * 0.65) * (1 + tone[..., None])
    # 板与板之间的缝：纵向的缝和端头的缝。
    across = numpy.abs(u * columns - numpy.round(u * columns)) / columns
    along = numpy.minimum(numpy.abs(v - joint), 1 - numpy.abs(v - joint))
    gap = numpy.maximum(1 - _smoothstep(0.0008, 0.0035, across), 1 - _smoothstep(0.0008, 0.003, along))
    pixels = pixels * (1 - gap[..., None]) + _rgb(seam) * gap[..., None]
    return _save(name, pixels)


def plaster(name, color, seed):
    """墙面：接近平涂，只有很淡的大块明暗起伏和一点竖向的刷痕。"""
    mottling = _periodic_noise(seed, 2, 2, terms=8) * 0.025
    strokes = _periodic_noise(seed + 1, 28, 1, terms=14) * 0.012
    pixels = _rgb(color) * (1 + mottling + strokes)[..., None]
    return _save(name, pixels)


def linen(name, color, seed):
    """亚麻布：平涂的底色加一层很淡的经纬纹理。"""
    u, v = _grid()
    weave = numpy.sin(2 * numpy.pi * 96 * u) * numpy.sin(2 * numpy.pi * 96 * v) * 0.03
    slub = _periodic_noise(seed, 3, 40, terms=12) * 0.015
    pixels = _rgb(color) * (1 + weave + slub + _periodic_noise(seed + 1, 2, 2, terms=4) * 0.02)[..., None]
    return _save(name, pixels)
