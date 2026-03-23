"""
视频转 Animation 工具包
"""
from .config import config
from .video_to_frames import extract_frames, get_video_info
from .frames_to_spine import convert_frames_to_spine
from .csv_config import csv_manager, VideoConfig

__version__ = "1.1.0"
__all__ = [
    "config",
    "extract_frames",
    "get_video_info",
    "convert_frames_to_spine",
    "csv_manager",
    "VideoConfig"
]
