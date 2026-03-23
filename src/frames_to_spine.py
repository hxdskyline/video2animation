"""
序列帧转 Spine 动画模块

生成符合 Unity Spine Runtime 规范的文件：
- {name}.png  - 图集纹理
- {name}.json - Spine 动画数据
- {name}.atlas - 图集描述文件
"""
import json
import hashlib
import math
from pathlib import Path
from typing import List, Tuple

from PIL import Image

from .config import config


class TexturePacker:
    """纹理打包器 - 自动缩放并打包帧到单个图集"""

    def __init__(self, max_size: int = 2048, padding: int = 2):
        self.max_size = max_size
        self.padding = padding

    def _calculate_scale(self, images: List[Tuple[str, Image.Image]]) -> float:
        """
        计算需要的缩放比例以适应图集

        考虑因素：
        1. 所有帧的总面积
        2. 使用接近正方形的布局效率最高
        """
        if not images:
            return 1.0

        # 获取最大帧尺寸
        max_width = max(img.width for _, img in images)
        max_height = max(img.height for _, img in images)
        frame_count = len(images)

        # 计算理想布局 (尽量接近正方形)
        cols = math.ceil(math.sqrt(frame_count))
        rows = math.ceil(frame_count / cols)

        # 不缩放时需要的尺寸
        needed_width = cols * (max_width + self.padding) + self.padding
        needed_height = rows * (max_height + self.padding) + self.padding

        # 计算缩放比例 (留一点余量)
        scale_x = (self.max_size - self.padding * 2) / needed_width if needed_width > 0 else 1.0
        scale_y = (self.max_size - self.padding * 2) / needed_height if needed_height > 0 else 1.0
        scale = min(scale_x, scale_y, 1.0)  # 不放大，只缩小

        return scale

    def _next_power_of_two(self, n: int) -> int:
        """返回大于等于n的最小2的幂"""
        if n <= 0:
            return 1
        power = 1
        while power < n:
            power *= 2
        return min(power, self.max_size)

    def pack(self, images: List[Tuple[str, Image.Image]]) -> Tuple[Image.Image, List[dict], float]:
        """
        将多个图片打包到一个大图中，自动缩放以适应

        Args:
            images: [(frame_name, PIL.Image), ...]

        Returns:
            (大图, [帧信息列表], 使用的缩放比例)
        """
        if not images:
            raise ValueError("没有图片可打包")

        # 计算缩放比例
        scale = self._calculate_scale(images)

        # 缩放所有帧
        scaled_images = []
        max_width = max_height = 0

        for name, img in images:
            if scale < 1.0:
                new_width = int(img.width * scale)
                new_height = int(img.height * scale)
                scaled_img = img.resize((new_width, new_height), Image.LANCZOS)
            else:
                scaled_img = img
            scaled_images.append((name, scaled_img))
            max_width = max(max_width, scaled_img.width)
            max_height = max(max_height, scaled_img.height)

        # 计算网格布局
        frame_count = len(scaled_images)
        cols = math.ceil(math.sqrt(frame_count))
        rows = math.ceil(frame_count / cols)

        # 计算图集尺寸 (2的幂次方)
        atlas_width = self._next_power_of_two(cols * (max_width + self.padding) + self.padding)
        atlas_height = self._next_power_of_two(rows * (max_height + self.padding) + self.padding)

        # 创建空白图集
        atlas = Image.new('RGBA', (atlas_width, atlas_height), (0, 0, 0, 0))

        # 放置每个帧
        frame_infos = []
        for idx, (name, img) in enumerate(scaled_images):
            col = idx % cols
            row = idx // cols

            # 计算位置 (从左上角开始)
            x = col * (max_width + self.padding) + self.padding
            y = row * (max_height + self.padding) + self.padding

            # 居中放置
            x += (max_width - img.width) // 2
            y += (max_height - img.height) // 2

            atlas.paste(img, (x, y))

            frame_infos.append({
                "name": name,
                "x": x,
                "y": y,
                "width": img.width,
                "height": img.height,
                "orig_width": img.width,
                "orig_height": img.height
            })

        return atlas, frame_infos, scale


def generate_atlas_file(frame_infos: List[dict], atlas_name: str, atlas_width: int, atlas_height: int) -> str:
    """生成 Spine Atlas 文件内容"""
    lines = [
        f"{atlas_name}.png",
        f"size: {atlas_width}, {atlas_height}",
        "format: RGBA8888",
        "filter: Linear, Linear",
        "repeat: none"
    ]

    for info in frame_infos:
        lines.append(info["name"])
        lines.append("  rotate: false")
        lines.append(f"  xy: {info['x']}, {info['y']}")
        lines.append(f"  size: {info['width']}, {info['height']}")
        lines.append(f"  orig: {info['orig_width']}, {info['orig_height']}")
        lines.append("  offset: 0, 0")
        lines.append("  index: -1")

    return "\n".join(lines)


def generate_spine_json(frame_infos: List[dict], animation_name: str, fps: int) -> dict:
    """生成 Spine JSON 文件"""
    frame_duration = 1.0 / fps

    hash_input = animation_name + str(len(frame_infos))
    skeleton_hash = hashlib.md5(hash_input.encode()).hexdigest()[:8]

    # 构建 attachments
    attachments = {}
    for idx, info in enumerate(frame_infos):
        attachments[info["name"]] = {
            "name": info["name"],
            "x": info["width"] // 2,
            "y": info["height"] // 2,
            "scaleX": 1,
            "scaleY": 1,
            "rotation": 0,
            "width": info["width"],
            "height": info["height"]
        }

    # 构建动画 attachment timeline
    total_duration = len(frame_infos) * frame_duration
    attachment_timeline = [
        {"time": i * frame_duration, "name": info["name"]}
        for i, info in enumerate(frame_infos)
    ]
    # 循环回到第一帧
    attachment_timeline.append({"time": total_duration, "name": frame_infos[0]["name"]})

    spine_data = {
        "skeleton": {
            "hash": skeleton_hash,
            "spine": config.spine_version,
            "x": -frame_infos[0]["width"] // 2 if frame_infos else 0,
            "y": -frame_infos[0]["height"] // 2 if frame_infos else 0,
            "width": frame_infos[0]["width"] if frame_infos else 0,
            "height": frame_infos[0]["height"] if frame_infos else 0,
            "images": "./images/",
            "audio": "./audio/"
        },
        "bones": [
            {"name": "root"}
        ],
        "slots": [
            {"name": "main", "bone": "root", "attachment": frame_infos[0]["name"] if frame_infos else ""}
        ],
        "skins": {
            "default": {
                "attachments": {
                    "main": attachments
                }
            }
        },
        "animations": {
            "animation": {
                "slots": {
                    "main": {
                        "attachment": attachment_timeline
                    }
                }
            }
        }
    }

    return spine_data


def convert_frames_to_spine(frames_dir: Path, output_dir: Path, animation_name: str) -> dict:
    """
    将序列帧目录转换为 Spine 动画

    Args:
        frames_dir: 序列帧目录 (包含 frame_001.png, frame_002.png, ...)
        output_dir: 输出目录
        animation_name: 动画名称

    Returns:
        生成的文件信息
    """
    # 读取所有帧
    frame_files = sorted(frames_dir.glob("frame_*.png"))
    if not frame_files:
        raise ValueError(f"未找到序列帧文件: {frames_dir}")

    # 加载图片
    images = []
    for frame_file in frame_files:
        img = Image.open(frame_file).convert('RGBA')
        images.append((frame_file.stem, img))

    # 打包纹理 (自动缩放)
    packer = TexturePacker(
        max_size=config.atlas_max_size,
        padding=config.atlas_padding
    )
    atlas_img, frame_infos, scale = packer.pack(images)

    # 确保输出目录存在
    output_dir.mkdir(parents=True, exist_ok=True)

    # 保存图集纹理
    atlas_path = output_dir / f"{animation_name}.png"
    atlas_img.save(atlas_path, "PNG")

    # 生成并保存 Atlas 文件
    atlas_content = generate_atlas_file(
        frame_infos,
        animation_name,
        atlas_img.width,
        atlas_img.height
    )
    atlas_file_path = output_dir / f"{animation_name}.atlas"
    with open(atlas_file_path, 'w', encoding='utf-8') as f:
        f.write(atlas_content)

    # 生成并保存 JSON 文件
    spine_json = generate_spine_json(frame_infos, animation_name, config.fps)
    json_path = output_dir / f"{animation_name}.json"
    with open(json_path, 'w', encoding='utf-8') as f:
        json.dump(spine_json, f, indent=2)

    return {
        "atlas_png": str(atlas_path),
        "atlas_file": str(atlas_file_path),
        "json": str(json_path),
        "frame_count": len(frame_infos),
        "atlas_size": (atlas_img.width, atlas_img.height),
        "scale": scale
    }
