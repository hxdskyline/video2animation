"""
视频转序列帧模块
"""
import subprocess
import shutil
import json
import sys
from pathlib import Path
from typing import Optional

from .config import config


def find_ffmpeg() -> Optional[str]:
    """查找FFmpeg可执行文件路径"""
    # 获取程序目录（兼容 PyInstaller）
    if getattr(sys, 'frozen', False):
        app_dir = Path(sys.executable).parent
    else:
        app_dir = Path(__file__).parent.parent

    possible_paths = [
        # 程序目录下的 ffmpeg 文件夹
        app_dir / "ffmpeg" / "bin" / "ffmpeg.exe",
        app_dir / "ffmpeg.exe",
        # WinGet 安装路径
        Path.home() / "AppData/Local/Microsoft/WinGet/Packages/Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe/ffmpeg-8.1-full_build/bin/ffmpeg.exe",
        # 系统 PATH
        shutil.which("ffmpeg"),
    ]

    # 尝试查找其他 WinGet 路径
    winget_base = Path.home() / "AppData/Local/Microsoft/WinGet/Packages"
    if winget_base.exists():
        for p in winget_base.glob("Gyan.FFmpeg*/ffmpeg-*/bin/ffmpeg.exe"):
            possible_paths.insert(3, p)

    for path in possible_paths:
        if path and Path(path).exists():
            return str(Path(path).resolve())

    return None


FFMPEG_PATH = find_ffmpeg()


def extract_frames(video_path: Path, output_dir: Path, fps: int = None, start_time: float = 0, end_time: float = 0) -> int:
    """
    从视频中提取序列帧

    Args:
        video_path: 视频文件路径
        output_dir: 输出目录
        fps: 帧率
        start_time: 起始时间 (秒), 0表示从头开始
        end_time: 结束时间 (秒), 0表示到结尾

    Returns:
        提取的帧数
    """
    if fps is None:
        fps = config.fps

    if not FFMPEG_PATH:
        raise RuntimeError("FFmpeg 未找到")

    output_dir.mkdir(parents=True, exist_ok=True)
    output_pattern = str(output_dir / "frame_%03d.png")

    cmd = [
        FFMPEG_PATH,
        "-i", str(video_path),
    ]

    # 添加时间截取参数
    if start_time > 0:
        cmd.extend(["-ss", str(start_time)])
    if end_time > 0:
        cmd.extend(["-to", str(end_time)])

    cmd.extend([
        "-vf", f"fps={fps}",
        "-vsync", "0",
        "-qscale:v", "2",
        "-y",
        output_pattern
    ])

    result = subprocess.run(
        cmd,
        capture_output=True,
        creationflags=subprocess.CREATE_NO_WINDOW if hasattr(subprocess, 'CREATE_NO_WINDOW') else 0
    )

    if result.returncode != 0:
        try:
            stderr = result.stderr.decode('utf-8', errors='replace')
        except:
            stderr = result.stderr.decode('gbk', errors='replace')
        raise RuntimeError(f"FFmpeg error: {stderr[:500]}")

    frames = list(output_dir.glob("frame_*.png"))
    return len(frames)


def get_video_info(video_path: Path) -> dict:
    """获取视频信息"""
    if not FFMPEG_PATH:
        raise RuntimeError("FFmpeg 未找到")

    ffprobe_path = FFMPEG_PATH.replace("ffmpeg.exe", "ffprobe.exe")

    cmd = [
        ffprobe_path,
        "-v", "quiet",
        "-print_format", "json",
        "-show_format",
        "-show_streams",
        str(video_path)
    ]

    result = subprocess.run(
        cmd,
        capture_output=True,
        creationflags=subprocess.CREATE_NO_WINDOW if hasattr(subprocess, 'CREATE_NO_WINDOW') else 0
    )

    if result.returncode != 0:
        try:
            stderr = result.stderr.decode('utf-8', errors='replace')
        except:
            stderr = result.stderr.decode('gbk', errors='replace')
        raise RuntimeError(f"ffprobe error: {stderr[:500]}")

    try:
        stdout = result.stdout.decode('utf-8')
    except:
        stdout = result.stdout.decode('gbk', errors='replace')

    if not stdout.strip():
        raise RuntimeError("ffprobe returned empty result")

    info = json.loads(stdout)

    video_stream = None
    for stream in info.get("streams", []):
        if stream.get("codec_type") == "video":
            video_stream = stream
            break

    if not video_stream:
        raise RuntimeError("No video stream found")

    fps_str = video_stream.get("r_frame_rate", "0/1")
    try:
        if '/' in str(fps_str):
            num, den = str(fps_str).split('/')
            fps_val = float(num) / float(den) if float(den) != 0 else 0
        else:
            fps_val = float(fps_str)
    except:
        fps_val = 0

    return {
        "width": video_stream.get("width"),
        "height": video_stream.get("height"),
        "duration": float(info.get("format", {}).get("duration", 0)),
        "fps": fps_val,
        "frames": int(video_stream.get("nb_frames", 0))
    }
