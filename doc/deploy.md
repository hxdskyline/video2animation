# 视频转 Animation 工具 - 部署文档

## 一、环境要求

| 软件 | 版本要求 | 用途 |
|------|----------|------|
| Python | 3.10+ | 运行主程序 |
| FFmpeg | 任意版本 | 视频处理 |
| Pillow | 10.0+ | 图像处理 (Python库) |

---

## 二、安装 Python

### 步骤 1：下载 Python

1. 打开浏览器，访问 https://www.python.org/downloads/
2. 点击 **Download Python 3.x.x** 按钮（下载最新版本）
3. 等待下载完成

### 步骤 2：安装 Python

1. 双击下载的安装包 `python-3.x.x-amd64.exe`
2. **重要！** 勾选底部 **"Add Python to PATH"** 选项
3. 点击 **Install Now**
4. 等待安装完成，点击 **Close**

### 步骤 3：验证安装

1. 按 `Win + R` 打开运行窗口
2. 输入 `cmd` 并回车
3. 在命令行中输入：
   ```
   python --version
   ```
4. 如果显示 `Python 3.x.x`，说明安装成功

---

## 三、安装 FFmpeg

### 方法一：使用 winget（推荐，Windows 10/11 自带）

1. 按 `Win + R` 打开运行窗口
2. 输入 `cmd` 并回车
3. 在命令行中输入：
   ```
   winget install Gyan.FFmpeg
   ```
4. 等待安装完成
5. **关闭并重新打开命令行窗口**
6. 输入 `ffmpeg -version` 验证安装

### 方法二：手动安装

1. 访问 https://www.gyan.dev/ffmpeg/builds/
2. 下载 **ffmpeg-release-essentials.zip**
3. 解压到 `C:\ffmpeg`
4. 添加环境变量：
   - 右键"此电脑" → "属性" → "高级系统设置"
   - 点击"环境变量"
   - 在"系统变量"中找到 `Path`，点击"编辑"
   - 点击"新建"，添加 `C:\ffmpeg\bin`
   - 点击"确定"保存
5. **重新打开命令行窗口**
6. 输入 `ffmpeg -version` 验证安装

---

## 四、安装 Pillow（Python 图像库）

1. 打开命令行（Win + R，输入 `cmd`）
2. 输入以下命令：
   ```
   pip install Pillow
   ```
3. 等待安装完成
4. 验证安装：
   ```
   python -c "from PIL import Image; print('Pillow 安装成功')"
   ```

---

## 五、使用方法

### 5.1 准备视频文件

1. 将视频文件放入 `res/` 文件夹
2. 可以创建子文件夹分类，例如 `res/20260323/跑步.mp4`

### 5.2 配置 CSV 文件

1. 打开 `res/video_config.csv` 文件（用 Excel 或记事本）
2. 为每个视频添加一行配置：

| 字段 | 说明 | 示例 |
|------|------|------|
| id | 序号 | 1 |
| 注释 | 备注说明 | 跑步动画 |
| 视频fullpath | 视频路径 | res/20260323/跑步.mp4 |
| 起始时间 | 开始秒数 | 0 |
| 结束时间 | 结束秒数（0表示到结尾） | 5 |
| 自动成环 | 预留字段 | FALSE |
| 是否loop | 预留字段 | TRUE |

示例 CSV 内容：
```csv
id,注释,视频fullpath,起始时间,结束时间,自动成环,是否loop
1,跑步动画,res/20260323/跑步.mp4,0,5,FALSE,TRUE
2,爆炸效果,res/20260323/爆炸.mp4,0,0,FALSE,TRUE
```

### 5.3 运行工具

1. 打开命令行
2. 进入工具目录：
   ```
   cd E:\war\video2animation
   ```
3. 运行转换：
   ```
   python -m src.main
   ```

### 5.4 常用命令

```bash
# 正常处理
python -m src.main

# 强制重新处理（覆盖已有输出）
python -m src.main --force

# 指定帧率（默认20fps）
python -m src.main --fps 30

# 跳过 CSV 配置检查
python -m src.main --no-csv

# 预览模式（不实际执行）
python -m src.main --dry-run
```

### 5.5 输出结构

```
output/
└── 20260323/
    └── 跑步/
        ├── png/
        │   ├── frame_001.png
        │   ├── frame_002.png
        │   └── ...
        └── animation/
            ├── 跑步.png    # Spine 图集
            ├── 跑步.json   # Spine 动画数据
            └── 跑步.atlas  # Spine 图集描述
```

---

## 六、配置参数

编辑 `config.json` 文件可修改以下参数：

```json
{
    "fps": 20,                    // 输出帧率
    "atlas": {
        "max_size": 2048,         // 图集最大尺寸
        "padding": 2              // 帧间距
    }
}
```

---

## 七、常见问题

### Q: 提示 "FFmpeg 未找到"
**A:** 确保 FFmpeg 已安装并添加到 PATH，然后**重新打开命令行窗口**

### Q: 提示 "Python 不是内部或外部命令"
**A:** 安装 Python 时没有勾选 "Add Python to PATH"，需要重新安装或手动添加环境变量

### Q: CSV 编码错误
**A:** CSV 文件支持 UTF-8 和 GBK 编码，使用 Excel 保存时选择 "CSV UTF-8" 格式

### Q: 视频没有配置报错
**A:** 在 `res/video_config.csv` 中为每个视频添加配置行，或使用 `--no-csv` 参数跳过检查

---

## 八、目录结构

```
video2animation/
├── config.json          # 配置文件
├── res/                 # 输入目录
│   ├── video_config.csv # 视频配置表
│   └── demo/            # 示例（勿动）
├── output/              # 输出目录
│   └── demo/            # 示例（勿动）
├── doc/                 # 文档目录
│   ├── requirements.md  # 需求文档
│   ├── plan.md          # 实现计划
│   └── deploy.md        # 本文档
└── src/                 # 源代码
    ├── main.py          # 主程序
    ├── config.py        # 配置模块
    ├── video_to_frames.py
    ├── frames_to_spine.py
    └── csv_config.py
```
