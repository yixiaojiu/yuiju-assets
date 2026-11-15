"""场景材质：手绘质感贴图的木头、墙面、布料，以及纯色、发光、玻璃材质。

配色和画风规则见 coverage/咖啡馆交互/场景美术.md。
"""

from pathlib import Path

import bpy

import textures

OUTPUT_DIR = Path(__file__).parent / "output"
IMAGES_DIR = Path(__file__).parent / "images"


def srgb(hex_color):
    """把 0xRRGGBB 形式的 sRGB 颜色转成 Blender 节点使用的线性 RGBA。"""
    channels = [((hex_color >> shift) & 0xFF) / 255 for shift in (16, 8, 0)]
    linear = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return (*linear, 1.0)


def textured(name, image, tile):
    """只有一张颜色贴图的材质。tile 是一张贴图在现实中覆盖的边长（米），建模函数生成 UV 时使用。"""
    material = bpy.data.materials.new(name)
    material["tile"] = tile
    nodes = material.node_tree.nodes
    color = nodes.new("ShaderNodeTexImage")
    color.image = image
    material.node_tree.links.new(color.outputs["Color"], nodes["Principled BSDF"].inputs["Base Color"])
    nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.8
    return material


def plain(name, color, roughness=0.7, metallic=0.0):
    """纯色材质，color 是 0xRRGGBB。"""
    material = bpy.data.materials.new(name)
    shader = material.node_tree.nodes["Principled BSDF"]
    shader.inputs["Base Color"].default_value = srgb(color)
    shader.inputs["Roughness"].default_value = roughness
    shader.inputs["Metallic"].default_value = metallic
    return material


def emissive(name, color, strength):
    """自发光材质，用于灯泡、灯带、烛火、透光的灯罩。导出后在网页端不受光照贴图影响。

    这些物体不参与照明计算（见 bake.configure_ray_visibility），strength 只决定它们自己看起来有多亮。
    """
    material = bpy.data.materials.new(name)
    shader = material.node_tree.nodes["Principled BSDF"]
    shader.inputs["Base Color"].default_value = srgb(color)
    shader.inputs["Emission Color"].default_value = srgb(color)
    shader.inputs["Emission Strength"].default_value = strength
    return material


def glass(name):
    """透明玻璃。名字是 Glass 的材质在网页端会换成专门的透明材质。"""
    material = bpy.data.materials.new(name)
    shader = material.node_tree.nodes["Principled BSDF"]
    shader.inputs["Base Color"].default_value = (1, 1, 1, 1)
    shader.inputs["Roughness"].default_value = 0.02
    shader.inputs["Transmission Weight"].default_value = 1.0
    return material


def create_materials():
    """创建场景用到的全部共用材质，返回按名字索引的字典。"""
    return {
        # 木头：结构和家具用偏深的暖棕色，台面是亮一档的蜂蜜色，两者拉开深浅；
        # 最深的木色只用在压条、画框、门窗格子这些细部。
        "oak": textured("Oak", textures.wood("wood_structure", 0xBF8B50, 0x9C6B3A, 1), tile=1.0),
        "teak": textured("Teak", textures.wood("wood_top", 0xE9BE80, 0xCD9858, 11), tile=1.2),
        "wood_dark": textured("WoodDark", textures.wood("wood_dark", 0x8E5E38, 0x70472A, 21), tile=1.0),
        # 一张地板贴图是 8 列 14 厘米宽的木板。
        "floor": textured("Floor", textures.plank_floor("floor", 0xA8743F, 0x8C5C33, 0x553520, 31), tile=1.12),
        "wall": textured("Wall", textures.plaster("wall", 0xF3E3C5, 41), tile=2.0),
        "ceiling": textured("Ceiling", textures.plaster("ceiling", 0xCDB58E, 43), tile=2.0),
        "linen": textured("Linen", textures.linen("linen_cream", 0xEEE3CE, 51), tile=0.5),
        "linen_sage": textured("LinenSage", textures.linen("linen_sage", 0x9FB38C, 53), tile=0.5),
        "linen_terracotta": textured("LinenTerracotta", textures.linen("linen_terracotta", 0xCB8463, 55), tile=0.5),
        # 座布团的颜色：抹茶绿和小豆红。
        "linen_matcha": textured("LinenMatcha", textures.linen("linen_matcha", 0x8FA36B, 57), tile=0.5),
        "linen_azuki": textured("LinenAzuki", textures.linen("linen_azuki", 0xA85A50, 59), tile=0.5),
        # 平面图片。
        "chalkboard_menu": textured("ChalkboardMenu", bpy.data.images.load(str(IMAGES_DIR / "chalkboard-jp.jpg")), tile=1.0),
        "sign_open": textured("SignOpen", bpy.data.images.load(str(IMAGES_DIR / "sign-open.jpg")), tile=1.0),
        "label_coffee": textured("LabelCoffee", bpy.data.images.load(str(IMAGES_DIR / "label-coffee.jpg")), tile=1.0),
        "picture_cup": textured("PictureCup", bpy.data.images.load(str(IMAGES_DIR / "picture-1.jpg")), tile=1.0),
        "picture_leaves": textured("PictureLeaves", bpy.data.images.load(str(IMAGES_DIR / "picture-2.jpg")), tile=1.0),
        "picture_town": textured("PictureTown", bpy.data.images.load(str(IMAGES_DIR / "picture-3.jpg")), tile=1.0),
        # 陶瓷和搪瓷。
        "ceramic_cream": plain("CeramicCream", 0xF4EAD8, roughness=0.4),
        "ceramic_caramel": plain("CeramicCaramel", 0xB9804F, roughness=0.4),
        "ceramic_sage": plain("CeramicSage", 0x9DB58E, roughness=0.4),
        "enamel_cream": plain("EnamelCream", 0xF1E6CF, roughness=0.3),
        "enamel_sage": plain("EnamelSage", 0x8FAE8B, roughness=0.3),
        "terracotta": plain("Terracotta", 0xC47B58, roughness=0.9),
        # 纸、软木、藤编、黑板。
        "paper": plain("Paper", 0xD2B383, roughness=0.9),
        "cork": plain("Cork", 0xC29A66, roughness=1.0),
        "wicker": plain("Wicker", 0xC9995A, roughness=0.9),
        "wicker_dark": plain("WickerDark", 0xA6773F, roughness=0.9),
        "chalkboard": plain("Chalkboard", 0x35423A, roughness=0.9),
        # 书的封面和书页。
        "book_green": plain("BookGreen", 0x7C9670, roughness=0.8),
        "book_brown": plain("BookBrown", 0xA06B48, roughness=0.8),
        "book_cream": plain("BookCream", 0xE8D8B6, roughness=0.8),
        "book_red": plain("BookRed", 0xB5564A, roughness=0.8),
        "book_slate": plain("BookSlate", 0x6A7F86, roughness=0.8),
        "book_pages": plain("BookPages", 0xF3EAD6, roughness=0.9),
        # 食物。
        "coffee": plain("Coffee", 0x3A2216, roughness=0.5),
        "bread": plain("Bread", 0xD4904A, roughness=0.8),
        "bread_light": plain("BreadLight", 0xEBC27E, roughness=0.8),
        "cake_sponge": plain("CakeSponge", 0xE4B46C, roughness=0.9),
        "cream_white": plain("CreamWhite", 0xFBF3E4, roughness=0.6),
        "strawberry": plain("Strawberry", 0xD8473F, roughness=0.5),
        # 植物。紫色全场只用在花上，呼应角色的眼睛。
        "leaf": plain("Leaf", 0x82A66B, roughness=0.8),
        "leaf_dark": plain("LeafDark", 0x5F8855, roughness=0.8),
        "stem": plain("Stem", 0x93A862, roughness=0.9),
        "soil": plain("Soil", 0x4E3828, roughness=1.0),
        "moss": plain("Moss", 0x6F9150, roughness=1.0),
        "flower_red": plain("FlowerRed", 0xCB4A42, roughness=0.8),
        "flower_purple": plain("FlowerPurple", 0xA583E0, roughness=0.9),
        "flower_dried": plain("FlowerDried", 0xE0B87E, roughness=0.9),
        "flower_rose": plain("FlowerRose", 0xDB9A8E, roughness=0.9),
        # 金属。黑色金属按哑光漆面处理；钢和黄铜在网页端用房间全景图做反射。
        "black_metal": plain("BlackMetal", 0x3A3330, roughness=0.6),
        "iron": plain("Iron", 0x2F2B2A, roughness=0.9),
        "steel": plain("Steel", 0xD0CBC0, roughness=0.35, metallic=0.9),
        "brass": plain("Brass", 0xC79A4E, roughness=0.35, metallic=0.9),
        "glass": glass("Glass"),
        # 发光体。
        "bulb": emissive("Bulb", 0xFFDDAE, 3),
        "opal_glass": emissive("OpalGlass", 0xFFE6C2, 1.15),
        "led_strip": emissive("LedStrip", 0xFFCE96, 1.6),
        "lampshade": emissive("Lampshade", 0xF6DFB4, 1.05),
        "flame": emissive("Flame", 0xFFB45A, 4),
        "string_bulb": emissive("StringBulb", 0xFFD08A, 2.6),
        "frosted_dusk": emissive("FrostedDusk", 0x5C6890, 0.3),
        # 障子纸：窗外是暮色，纸面透出偏冷的微光。后厨门的纸格透出的是厨房里的暖光。
        "washi_dusk": emissive("WashiDusk", 0xC9D4EE, 0.5),
        "washi_warm": emissive("WashiWarm", 0xFFDDAA, 0.55),
    }
