#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
视频转 Animation 主程序

使用方法:
    python -m src.main [options]

功能:
    1. 扫描 res/ 目录下的视频文件
    2. 将视频转换为序列帧 (PNG)
    3. 将序列帧打包为 Spine 动画 (.png, .json, .atlas)
"""
import argparse
import sys
import io
from pathlib import Path
from typing import List, Tuple, Optional

# 设置标准输出编码为 UTF-8
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

# 添加项目根目录到路径
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.config import config
from src.video_to_frames import extract_frames, get_video_info, FFMPEG_PATH
from src.frames_to_spine import convert_frames_to_spine
from src.csv_config import csv_manager, VideoConfig


def find_video_files() -> List[Tuple[Path, Path, str]]:
    """
    查找 res/ 目录下的所有视频文件

    Returns:
        [(视频路径, 相对路径, 文件名不含后缀), ...]
    """
    videos = []
    res_dir = config.res_dir

    if not res_dir.exists():
        print(f"[!] res 目录不存在: {res_dir}")
        return videos

    for video_file in res_dir.rglob("*"):
        if video_file.is_file() and config.is_supported_video(video_file):
            # 检查是否在保护路径中
            if config.is_protected(video_file):
                continue

            # 计算相对路径
            relative = video_file.relative_to(res_dir)
            name_without_ext = video_file.stem

            videos.append((video_file, relative, name_without_ext))

    return videos


def process_video(video_path: Path, relative_dir: Path, name: str,
                  force: bool = False, video_config: Optional[VideoConfig] = None) -> bool:
    """
    处理单个视频文件

    Args:
        video_path: 视频文件路径
        relative_dir: 相对于 res/ 的目录
        name: 文件名 (不含后缀)
        force: 是否强制重新处理
        video_config: CSV 配置 (可选)

    Returns:
        是否成功
    """
    # 构建输出路径
    output_base = config.output_dir / relative_dir.parent / name
    png_dir = output_base / "png"
    animation_dir = output_base / "animation"

    # 检查是否已处理
    if not force and animation_dir.exists():
        existing_json = animation_dir / f"{name}.json"
        if existing_json.exists():
            print(f"[skip] 已存在: {name}")
            return True

    print(f"\n[video] 处理: {video_path}")

    try:
        # 获取视频信息
        info = get_video_info(video_path)
        print(f"       分辨率: {info['width']}x{info['height']}")
        print(f"       时长: {info['duration']:.2f}秒")
        print(f"       原始帧率: {info['fps']:.2f}")

        # 获取时间参数
        start_time = 0
        end_time = 0
        if video_config:
            start_time = video_config.start_time
            end_time = video_config.end_time
            if start_time > 0 or end_time > 0:
                print(f"       截取时间: {start_time}s - {end_time}s")

        # 步骤1: 提取序列帧
        print(f"       [1/2] 提取序列帧 ({config.fps} fps)...")
        frame_count = extract_frames(video_path, png_dir, config.fps, start_time, end_time)
        print(f"       [ok] 提取了 {frame_count} 帧")

        # 步骤2: 转换为 Spine 动画
        print(f"       [2/2] 生成 Spine 动画...")
        result = convert_frames_to_spine(png_dir, animation_dir, name)
        scale_pct = result['scale'] * 100
        if result['scale'] < 1.0:
            print(f"       [ok] 自动缩放: {scale_pct:.0f}%")
        print(f"       [ok] 图集尺寸: {result['atlas_size'][0]}x{result['atlas_size'][1]}")

        print(f"       [done] 输出: {output_base}")
        return True

    except Exception as e:
        print(f"       [error] {e}")
        return False


def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description="视频转 Spine Animation 工具",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
    python -m src.main              # 处理所有视频
    python -m src.main --force      # 强制重新处理
    python -m src.main --fps 30     # 使用30帧每秒
    python -m src.main --no-csv     # 跳过 CSV 配置检查
        """
    )
    parser.add_argument(
        "--force", "-f",
        action="store_true",
        help="强制重新处理已存在的文件"
    )
    parser.add_argument(
        "--fps",
        type=int,
        default=None,
        help=f"指定帧率 (默认: {config.fps})"
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="仅显示要处理的文件，不实际执行"
    )
    parser.add_argument(
        "--no-csv",
        action="store_true",
        help="跳过 CSV 配置检查"
    )

    args = parser.parse_args()

    # 打印环境信息
    print("=" * 50)
    print("视频转 Animation 工具")
    print("=" * 50)
    print(f"[res]     {config.res_dir}")
    print(f"[output]  {config.output_dir}")
    print(f"[ffmpeg]  {'ok' if FFMPEG_PATH else 'not found'}")
    print(f"[fps]     {args.fps or config.fps}")
    print(f"[csv]     {'ok' if csv_manager.has_csv() else 'not found'}")
    print("=" * 50)

    if not FFMPEG_PATH:
        print("[error] FFmpeg 未安装或不在 PATH 中")
        print("        请安装 FFmpeg: winget install Gyan.FFmpeg")
        sys.exit(1)

    # 查找视频文件
    videos = find_video_files()
    video_relative_paths = [relative for _, relative, _ in videos]

    # CSV 配置校验
    if not args.no_csv:
        missing_configs, missing_videos = csv_manager.validate(video_relative_paths)

        # 视频存在但没有配置 -> 自动补全
        if missing_configs:
            count = csv_manager.auto_fill_configs(missing_configs)
            print(f"\n[auto] 自动补全 {count} 个视频配置")
            for path in missing_configs:
                print(f"       + {path}")

        if not missing_configs:
            print("\n[ok] CSV 配置校验通过")

    if not videos:
        print("\n[info] 没有找到待处理的视频文件")
        print(f"       请将视频文件放入 {config.res_dir} 目录")
        return

    print(f"\n[list] 找到 {len(videos)} 个视频文件")

    if args.dry_run:
        for video_path, relative_dir, name in videos:
            cfg = csv_manager.get_config(relative_dir)
            time_info = ""
            if cfg and (cfg.start_time > 0 or cfg.end_time > 0):
                time_info = f" ({cfg.start_time}s-{cfg.end_time}s)"
            print(f"       - {video_path}{time_info}")
        return

    # 处理每个视频
    success_count = 0
    for video_path, relative_dir, name in videos:
        # 临时修改帧率
        original_fps = config._config["fps"]
        if args.fps:
            config._config["fps"] = args.fps

        try:
            # 获取 CSV 配置
            video_config = csv_manager.get_config(relative_dir) if csv_manager.has_csv() else None

            if process_video(video_path, relative_dir, name, args.force, video_config):
                success_count += 1
        finally:
            config._config["fps"] = original_fps

    # 总结
    print("\n" + "=" * 50)
    print(f"[done] 处理完成: {success_count}/{len(videos)} 成功")
    print("=" * 50)


if __name__ == "__main__":
    main()
