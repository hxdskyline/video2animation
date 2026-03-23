"""
配置管理模块
"""
import json
import sys
from pathlib import Path
from typing import List


def get_project_root() -> Path:
    """获取项目根目录（兼容 PyInstaller 打包）"""
    if getattr(sys, 'frozen', False):
        # PyInstaller 打包后，使用 exe 所在目录
        return Path(sys.executable).parent
    else:
        # 开发环境，使用源码目录
        return Path(__file__).parent.parent


PROJECT_ROOT = get_project_root()

# 默认配置
DEFAULT_CONFIG = {
    "fps": 20,
    "supported_formats": [".mp4", ".avi", ".mov", ".mkv", ".webm"],
    "protected_paths": ["demo"],
    "atlas": {
        "max_size": 2048,
        "padding": 2
    },
    "spine_version": "3.8"
}


class Config:
    """配置类"""

    def __init__(self, config_path: Path = None):
        self.config_path = config_path or PROJECT_ROOT / "config.json"
        self._config = self._load_config()

    def _load_config(self) -> dict:
        """加载配置文件"""
        if self.config_path.exists():
            with open(self.config_path, 'r', encoding='utf-8') as f:
                loaded = json.load(f)
                # 深度合并配置
                result = DEFAULT_CONFIG.copy()
                for key, value in loaded.items():
                    if key == "atlas" and isinstance(value, dict):
                        result["atlas"] = {**DEFAULT_CONFIG["atlas"], **value}
                    else:
                        result[key] = value
                return result
        return DEFAULT_CONFIG.copy()

    @property
    def fps(self) -> int:
        return self._config["fps"]

    @property
    def supported_formats(self) -> List[str]:
        return self._config["supported_formats"]

    @property
    def protected_paths(self) -> List[str]:
        return self._config["protected_paths"]

    @property
    def atlas_max_size(self) -> int:
        return self._config["atlas"]["max_size"]

    @property
    def atlas_padding(self) -> int:
        return self._config["atlas"]["padding"]

    @property
    def spine_version(self) -> str:
        return self._config["spine_version"]

    @property
    def res_dir(self) -> Path:
        return PROJECT_ROOT / "res"

    @property
    def output_dir(self) -> Path:
        return PROJECT_ROOT / "output"

    def is_protected(self, path: Path) -> bool:
        """检查路径是否在保护列表中"""
        path_str = str(path).replace("\\", "/").lower()
        for protected in self.protected_paths:
            if f"/{protected.lower()}/" in path_str or path_str.endswith(f"/{protected.lower()}"):
                return True
        return False

    def is_supported_video(self, file_path: Path) -> bool:
        """检查文件是否为支持的视频格式"""
        return file_path.suffix.lower() in self.supported_formats


# 全局配置实例
config = Config()
