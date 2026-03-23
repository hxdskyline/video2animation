"""
CSV 配置管理模块

管理视频配置文件 (res/video_config.csv)
"""
import csv
from pathlib import Path
from typing import List, Dict, Optional
from dataclasses import dataclass

from .config import config


@dataclass
class VideoConfig:
    """单个视频的配置"""
    id: int
    comment: str  # 注释
    video_path: str  # 视频相对路径 (如 res/20260323/跑步.mp4)
    start_time: float  # 起始时间 (秒)
    end_time: float  # 结束时间 (秒)
    auto_loop: bool  # 自动成环 (暂无逻辑)
    is_loop: bool  # 是否是循环动画 (暂无逻辑)
    flip_horizontal: bool  # 左右翻转 (暂无逻辑)

    @property
    def relative_path(self) -> Path:
        """返回相对于项目根目录的路径"""
        # 去掉 res/ 前缀，返回相对路径
        path = self.video_path
        if path.startswith("res/"):
            path = path[4:]
        return Path(path)


class CSVConfigManager:
    """CSV 配置管理器"""

    CSV_FILENAME = "video_config.csv"

    def __init__(self):
        self.csv_path = config.res_dir / self.CSV_FILENAME
        self._configs: Dict[str, VideoConfig] = {}  # key: 相对路径字符串
        self._load()

    def _load(self):
        """加载 CSV 配置"""
        if not self.csv_path.exists():
            return

        # 尝试多种编码
        encodings = ['utf-8', 'gbk', 'gb2312', 'utf-8-sig']
        f = None

        for encoding in encodings:
            try:
                f = open(self.csv_path, 'r', encoding=encoding)
                # 测试读取第一行
                f.readline()
                f.seek(0)
                break
            except UnicodeDecodeError:
                if f:
                    f.close()
                f = None
                continue

        if f is None:
            print(f"[warn] 无法识别 CSV 编码: {self.csv_path}")
            return

        try:
            reader = csv.DictReader(f)
            for row in reader:
                try:
                    cfg = VideoConfig(
                        id=int(row.get('id', 0)),
                        comment=row.get('注释', ''),
                        video_path=row.get('视频fullpath', ''),
                        start_time=self._parse_time(row.get('起始时间', '0')),
                        end_time=self._parse_time(row.get('结束时间', '0')),
                        auto_loop=self._parse_bool(row.get('自动成环', 'false')),
                        is_loop=self._parse_bool(row.get('是否loop', 'false')),
                        flip_horizontal=self._parse_bool(row.get('左右翻转', 'false'))
                    )
                    # 使用相对路径作为 key
                    key = str(cfg.relative_path).replace('\\', '/').lower()
                    self._configs[key] = cfg
                except (ValueError, KeyError) as e:
                    print(f"[warn] CSV 配置解析错误: {row} - {e}")
        finally:
            f.close()

    def _parse_time(self, value: str) -> float:
        """解析时间值，支持 '3' 或 '0:03' 或 '1:30' 格式"""
        value = str(value).strip()
        if not value:
            return 0.0

        # 支持冒号格式 (1:30 = 90秒)
        if ':' in value:
            parts = value.split(':')
            if len(parts) == 2:
                return float(parts[0]) * 60 + float(parts[1])
            elif len(parts) == 3:
                return float(parts[0]) * 3600 + float(parts[1]) * 60 + float(parts[2])

        return float(value)

    def _parse_bool(self, value: str) -> bool:
        """解析布尔值"""
        return str(value).strip().lower() in ('true', '1', 'yes', '是')

    def get_config(self, video_relative_path: Path) -> Optional[VideoConfig]:
        """获取视频对应的配置"""
        key = str(video_relative_path).replace('\\', '/').lower()
        return self._configs.get(key)

    def get_all_config_paths(self) -> List[str]:
        """获取所有配置中的视频路径"""
        return [cfg.video_path for cfg in self._configs.values()]

    def has_csv(self) -> bool:
        """检查 CSV 文件是否存在"""
        return self.csv_path.exists()

    def validate(self, video_files: List[Path]) -> tuple:
        """
        校验视频文件与配置的匹配

        Args:
            video_files: 扫描到的视频文件列表 (相对路径)

        Returns:
            (missing_configs, missing_videos)
            - missing_configs: 没有配置的视频
            - missing_videos: 配置了但不存在的视频
        """
        video_set = set(str(v).replace('\\', '/').lower() for v in video_files)
        config_set = set(self._configs.keys())

        missing_configs = []  # 视频存在但没配置
        for video_path in video_files:
            key = str(video_path).replace('\\', '/').lower()
            if key not in config_set:
                missing_configs.append(video_path)

        missing_videos = []  # 配置存在但视频不存在
        for key in config_set:
            if key not in video_set:
                cfg = self._configs[key]
                missing_videos.append(cfg.video_path)

        return missing_configs, missing_videos

    def auto_fill_configs(self, video_files: List[Path]) -> int:
        """
        为缺失配置的视频自动补全配置

        Args:
            video_files: 需要补全配置的视频相对路径列表

        Returns:
            补全的配置数量
        """
        if not video_files:
            return 0

        # 读取现有配置获取最大 id
        max_id = max((cfg.id for cfg in self._configs.values()), default=0)

        # 新配置列表
        new_configs = []

        for video_path in video_files:
            max_id += 1
            video_path_str = str(video_path).replace('\\', '/')
            video_name = Path(video_path).stem

            cfg = VideoConfig(
                id=max_id,
                comment=video_name,
                video_path=f"res/{video_path_str}",
                start_time=0,
                end_time=5,
                auto_loop=False,
                is_loop=True,
                flip_horizontal=False
            )
            new_configs.append(cfg)

            # 添加到内存配置
            key = str(video_path).replace('\\', '/').lower()
            self._configs[key] = cfg

        # 追加写入 CSV 文件
        self._append_to_csv(new_configs)

        return len(new_configs)

    def _append_to_csv(self, configs: List[VideoConfig]):
        """追加配置到 CSV 文件"""
        # 确保目录存在
        self.csv_path.parent.mkdir(parents=True, exist_ok=True)

        # 检查文件是否存在，决定是否写入表头
        file_exists = self.csv_path.exists()

        # 使用 gbk 编码以便 Excel 兼容
        with open(self.csv_path, 'a', encoding='gbk', newline='') as f:
            writer = csv.writer(f)

            if not file_exists:
                # 写入表头
                writer.writerow(['id', '注释', '视频fullpath', '起始时间', '结束时间', '自动成环', '是否loop', '左右翻转'])

            for cfg in configs:
                writer.writerow([
                    cfg.id,
                    cfg.comment,
                    cfg.video_path,
                    cfg.start_time,
                    cfg.end_time,
                    'TRUE' if cfg.auto_loop else 'FALSE',
                    'TRUE' if cfg.is_loop else 'FALSE',
                    'TRUE' if cfg.flip_horizontal else 'FALSE'
                ])


# 全局实例
csv_manager = CSVConfigManager()
