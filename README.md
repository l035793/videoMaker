# makeMoney - 短视频自动生成系统

自动生成短视频爆款故事，从文案到成品视频一键完成。

## 特性

- 🎯 **智能文案生成** - 支持预设模板、关键字自定义、大模型生成
- 🤖 **大模型集成** - 可选集成 OpenAI / 通义千问，生成更多样化故事
- 🎙️ **文字转语音** - Edge TTS 免费高质量语音
- 🎨 **多 API 图片生成** - Pollinations / Craiyon / Unsplash 自动降级
- 📝 **自动字幕** - 智能生成 SRT 字幕
- 🎬 **视频合成** - 图片轮播 + 音频 + 字幕
- 🚀 **性能优化** - 并行处理 + 智能缓存
- 📊 **进度显示** - 实时进度条
- 💾 **断点续传** - 中断后可继续
- ⚙️ **灵活配置** - YAML 配置文件

## 快速开始

### 安装

```bash
# 克隆项目
git clone https://github.com/Dupenn/makeMoney.git
cd makeMoney

# 安装依赖
pip install -r requirements.txt
```

### 基础使用

```bash
# 随机生成视频
python3 run.py

# 指定故事类型
python3 run.py 逆袭爽文

# 完整参数
python3 run.py 温情感人 女声-亲切 5
```

### 关键字生成

```bash
# 根据关键字生成自定义故事
python3 run.py 逆袭爽文 --keywords 婆婆,离婚,创业
python3 run.py 邻里纠纷 --keywords 楼上,跳绳,音响
```

## 使用指南

### 命令行参数

```bash
python3 run.py [故事类型] [语音类型] [图片数量] [选项]
```

**参数说明**:

| 参数 | 说明 | 可选值 |
|------|------|--------|
| 故事类型 | 故事风格 | 逆袭爽文、温情感人、悬疑反转、邻里纠纷、童话故事、少儿英语 |
| 语音类型 | TTS 语音 | 女声-温柔、女声-亲切、男声-沉稳、男声-温和 |
| 图片数量 | 配图数量 | 1-10，默认 3 |

**选项**:

| 选项 | 说明 |
|------|------|
| `--keywords <关键字>` | 根据关键字生成故事（逗号分隔） |
| `--resume <目录>` | 断点续传 |
| `--ffmpeg-subtitle` | 使用 ffmpeg 烧录字幕（实验性） |
| `--help` | 显示帮助信息 |

### 关键字生成说明

关键字格式：`关键字1,关键字2,关键字3`

- **关键字1**: 主要角色/事物（婆婆、楼上、女儿、小红帽）
- **关键字2**: 冲突点（离婚、跳绳、嫌弃、大灰狼）
- **关键字3**: 解决方式（创业、音响、回家、森林）

**智能识别**：系统会自动识别童话关键词（小红帽、大灰狼、小猪等），无需指定类型。

**示例**:

```bash
# 婆媳矛盾逆袭
python3 run.py 逆袭爽文 --keywords 婆婆,离婚,开饭馆

# 邻里噪音纠纷
python3 run.py 邻里纠纷 --keywords 楼上,跳绳,音响

# 亲情感人故事
python3 run.py 温情感人 --keywords 女儿,嫌弃,回家

# 童话故事（自动识别）
python3 run.py 童话故事 --keywords 小姑娘,外婆家,大灰狼
python3 run.py --keywords 小红帽,大灰狼,森林  # 智能识别，无需指定类型
```

### 断点续传

```bash
# 生成中断后继续
python3 run.py --resume output/20260121_123456_标题
```

### 自定义配置

```bash
# 复制配置示例
cp config.yaml.example config.yaml

# 编辑配置
vim config.yaml

# 使用配置运行
python3 run.py
```

## 配置说明

### config.yaml 示例

```yaml
# TTS 配置
tts:
  service: edge
  default_voice: 女声-温柔

# 图片生成配置
image:
  parallel_workers: 3  # 并发数
  cache_enabled: true  # 启用缓存

# 视频配置
video:
  preset: faster       # 编码速度
  threads: 4          # 线程数
```

## 性能对比

| 场景 | 优化前 | 优化后 | 提升 |
|------|--------|--------|------|
| 首次生成 | ~210s | ~105s | **2x** |
| 缓存生成 | ~210s | ~15s | **14x** |
| 图片生成 | ~90s | ~30s | **3x** |

## 输出结构

```
output/
└── 20260121_173221_标题/
    ├── story.json          # 故事文案
    ├── audio.mp3           # 语音文件
    ├── subtitles.srt       # 字幕文件
    ├── final_video.mp4     # 最终视频
    └── images/             # 图片目录
        ├── scene_1.jpg
        ├── scene_2.jpg
        └── scene_3.jpg
```

## 项目结构

```
makeMoney/
├── src/                    # 源代码
│   ├── auto_generate.py   # 主程序
│   ├── story_generator.py # 文案生成
│   ├── config.py          # 配置管理
│   ├── logger.py          # 日志系统
│   ├── utils.py           # 工具函数
│   └── services/          # 服务模块
│       ├── tts.py         # 语音生成
│       ├── image.py       # 图片生成
│       ├── video.py       # 视频合成
│       └── subtitle.py    # 字幕生成
├── docs/                   # 文档
│   ├── CODE_COMMENTS.md
│   └── SUBTITLE_GUIDE.md
├── config/                 # 配置文件
│   └── config.yaml.example
├── logs/                   # 日志目录
├── output/                 # 输出目录
├── run.py                  # 启动脚本
├── requirements.txt        # 依赖包
└── README.md              # 项目文档
```

## 高级功能

### 批量生成

```bash
# 循环生成多个视频
for type in 逆袭爽文 温情感人 悬疑反转 邻里纠纷; do
    python3 run.py "$type"
done
```

### 查看日志

```bash
# 实时查看
tail -f logs/20260121.log

# 查看所有日志
ls logs/
```

### 清理缓存

```bash
# 清理图片缓存
rm -rf output/.cache/images/*
```

## 常见问题

### Q: 图片生成失败怎么办？

A: 系统会自动使用备用文字封面，不影响视频生成。

### Q: 如何提升视频质量？

A: 修改 `config.yaml` 中的 `video.preset` 为 `medium` 或 `slow`。

### Q: 生成中断了怎么办？

A: 使用 `--resume` 参数继续：
```bash
python3 run.py --resume output/项目目录
```

### Q: 如何加快生成速度？

A: 增加 `config.yaml` 中的 `image.parallel_workers` 和 `video.threads` 参数。

### Q: 关键字生成的故事质量如何？

A: 关键字生成使用模板填充，适合快速生成。如需更高质量，建议使用预设模板或手动编辑。

## 技术栈

- **Edge TTS** - 免费文字转语音
- **Pollinations AI / Craiyon / Unsplash** - 多 API 图片生成，自动降级
- **MoviePy** - 视频处理
- **Pillow** - 图片处理
- **tqdm** - 进度条显示
- **PyYAML** - 配置文件解析

## 扩展性

### 替换 TTS 服务

1. 编辑 `config.yaml`，修改 `tts.service`
2. 在 `services/tts.py` 中添加新的实现类

### 替换图片生成服务

支持多种图片 API：

```yaml
# config.yaml
image:
  service: multi  # 可选: pollinations, craiyon, unsplash, multi
```

- **multi**: 自动降级（Unsplash → Craiyon → Pollinations → 文字封面）
- **unsplash**: Unsplash（真实照片，推荐）
- **craiyon**: DALL-E Mini（AI 生成，较慢但稳定）
- **pollinations**: Pollinations AI（AI 生成，可能有限制）

**推荐配置**：使用 `multi` 模式，系统会自动选择可用的 API。

### 调整性能参数

```yaml
# config.yaml
image:
  parallel_workers: 5  # 增加并发数

video:
  preset: medium       # 提升质量
  threads: 8          # 增加线程数
```

## 文档

- [代码注释说明](docs/CODE_COMMENTS.md) - 详细的代码逻辑说明
- [字幕烧录指南](docs/SUBTITLE_GUIDE.md) - 字幕方案说明
- [大模型集成指南](docs/LLM_GUIDE.md) - LLM 故事生成说明
- [Phase 1 架构优化](docs/PHASE1_ARCHITECTURE.md) - 架构优化报告

## 许可证

MIT License

## 更新日志

### 2026-01-21

#### Phase 1 架构优化
- 🏗️ 创建统一异常体系（9个自定义异常类）
- 🏗️ 创建常量管理模块（集中管理所有配置常量）
- 🏗️ 创建数据模型（Story, Scene, 配置模型）
- 🏗️ 重构所有服务模块使用新架构
- ✅ 架构测试全部通过

#### 新增功能
- ✨ 新增"童话故事"类型（小红帽、三只小猪）
- ✨ 新增"少儿英语"类型（双语内容）
- ✨ 新增关键字生成故事功能
- ✨ 智能关键字识别（自动判断故事类型）
- ✨ 新增进度条显示
- ✨ 新增断点续传功能
- ✨ 新增 YAML 配置支持

#### 图片生成优化
- 🎨 集成多个免费图片 API（Pollinations / Craiyon / Unsplash）
- 🔄 自动降级机制（API 失败自动切换）
- 🛡️ Pollinations 超限检测（智能识别超限图片）
- 💾 优化缓存策略（基于故事标题+关键词）
- ⏱️ 添加请求间隔（1.5秒，避免限制）
- 📊 增强日志记录（详细记录每个 API 状态）

#### 性能优化
- 🚀 首次生成提升 2x（并行+缓存）
- 🚀 缓存生成提升 14x
- 🚀 图片生成提升 3x（并行处理）

#### 代码质量
- 🛡️ 全面异常处理和日志
- 📝 添加类型注解和文档
- 📋 添加项目开发规则（CONTRIBUTING.md）

### 2026-01-20

- 🎉 初始版本发布
- ✅ 基础视频生成功能

## 贡献

欢迎提交 Issue 和 Pull Request！

请参阅 [开发规则](CONTRIBUTING.md) 了解代码规范和提交要求。

## 联系方式

- GitHub: https://github.com/Dupenn/makeMoney
- Issues: https://github.com/Dupenn/makeMoney/issues
