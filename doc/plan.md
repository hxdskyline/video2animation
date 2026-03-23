# 视频转 Animation 实现计划

## 一、项目概述

将用户放置在 `res/` 目录下的视频文件自动转换为：
1. PNG 序列帧（帧率可配置，默认 20fps）
2. Spine 序列帧动画（.png、.json、.atlas）

---

## 二、技术选型

| 功能 | 工具/库 | 说明 |
|------|---------|------|
| 视频转序列帧 | FFmpeg | 成熟稳定，命令行调用 |
| 序列帧打包 | Python + Pillow | 生成 Spine 所需的图集和配置文件 |
| 配置管理 | config.json | 存储帧率等可配置参数 |

---

## 三、目录结构设计

```
video2animation/
├── res/                    # 输入目录（用户放置视频）
│   └── demo/              # 示例目录（不可操作）
├── output/                 # 输出目录（自动生成）
│   └── demo/              # 示例目录（不可操作）
├── doc/                    # 文档目录
│   ├── requirements.md    # 需求文档
│   └── plan.md            # 本计划文档
├── src/                    # 源代码目录
│   ├── main.py            # 主入口
│   ├── video_to_frames.py # 视频转序列帧模块
│   ├── frames_to_spine.py # 序列帧转Spine模块
│   └── config.py          # 配置管理模块
├── config.json            # 配置文件
└── requirements.txt       # Python依赖
```

---

## 四、核心模块设计

### 4.1 配置模块 (config.py)

```json
{
  "fps": 20,
  "supported_formats": [".mp4", ".avi", ".mov", ".mkv"],
  "protected_paths": ["demo"]
}
```

### 4.2 视频转序列帧模块 (video_to_frames.py)

**输入**：`res/{folder}/{name}.mp4`
**输出**：`output/{folder}/{name}/png/frame_001.png` ~ `frame_xxx.png`

**实现步骤**：
1. 检查路径是否在保护列表中（跳过 demo）
2. 使用 FFmpeg 提取帧：`ffmpeg -i input.mp4 -vf fps=20 frame_%03d.png`
3. 确保输出目录存在

### 4.3 序列帧转 Spine 模块 (frames_to_spine.py)

**输入**：`output/{folder}/{name}/png/` 目录下的所有 PNG
**输出**：
- `output/{folder}/{name}/animation/{name}.png`  - 图集纹理
- `output/{folder}/{name}/animation/{name}.json` - Spine 动画数据
- `output/{folder}/{name}/animation/{name}.atlas` - 图集描述文件

**Spine JSON 结构**：
```json
{
  "skeleton": {
    "hash": "...",
    "spine": "3.8",
    "width": 1024,
    "height": 1024
  },
  "bones": [...],
  "slots": [...],
  "skins": {...},
  "animations": {
    "animation": {
      "slots": {...},
      "bones": {...}
    }
  }
}
```

**Spine Atlas 结构**：
```
{name}.png
size: 1024, 1024
format: RGBA8888
filter: Linear, Linear
repeat: none
frame_001
  rotate: false
  xy: 0, 0
  size: 256, 256
  orig: 256, 256
  offset: 0, 0
  index: -1
...
```

---

## 五、实现步骤

### 阶段一：基础框架搭建
- [ ] 创建项目目录结构
- [ ] 编写配置文件和配置模块
- [ ] 编写 requirements.txt

### 阶段二：视频转序列帧
- [ ] 实现 FFmpeg 调用逻辑
- [ ] 实现帧率配置支持
- [ ] 处理各种视频格式
- [ ] 添加路径保护检查

### 阶段三：序列帧转 Spine
- [ ] 实现图集打包算法（纹理合并）
- [ ] 生成 Spine JSON 文件
- [ ] 生成 Atlas 文件
- [ ] 确保兼容 Unity Spine Runtime

### 阶段四：主程序整合
- [ ] 实现批量处理逻辑
- [ ] 添加命令行参数支持
- [ ] 添加进度显示
- [ ] 错误处理和日志

### 阶段五：测试与优化
- [ ] 单元测试
- [ ] 实际视频测试
- [ ] Unity 中验证 Spine 动画
- [ ] 性能优化

---

## 六、依赖清单

```
Pillow>=10.0.0      # 图像处理
numpy>=1.24.0       # 数学计算（可选，用于纹理打包优化）
```

**外部依赖**：
- FFmpeg（需用户自行安装，或打包进工具）

---

## 七、注意事项

1. **保护路径**：任何操作必须跳过 `res/demo` 和 `output/demo`
2. **增量处理**：已处理的文件可选择跳过或覆盖
3. **错误恢复**：处理失败时保留中间结果，方便调试
4. **大文件处理**：长视频可能产生大量帧，需注意磁盘空间

---

## 八、后续扩展

- [ ] 支持 WebP/GIF 输出
- [ ] 支持批量并行处理
- [ ] 添加 GUI 界面
- [ ] 支持自定义图集尺寸
