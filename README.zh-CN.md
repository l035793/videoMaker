[English](README.md) | 简体中文

# videoMaker - 短视频自动生成系统

自动生成短视频爆款故事，从文案到成品视频一键完成。

## 特性

- 🎯 **智能文案生成** - 支持预设模板、关键字自定义、大模型生成
- 🤖 **阿里云百炼集成** - 支持 DeepSeek、通义千问、Kimi、GLM 等多种模型（有免费额度）
- 🎙️ **文字转语音** - Edge TTS 免费高质量语音，支持 WordBoundary 精确字幕时间戳
- 🎨 **通义万相图片** - AI 生成高质量图片（首选，有免费额度）
- 🔄 **多 API 降级** - 通义万相 / Unsplash / Craiyon / Pollinations 自动切换
- 📝 **自动字幕** - 智能生成 SRT 字幕；Edge TTS 模式下按真实语音时间戳对齐
- 🎬 **视频合成** - 图片轮播 + 音频 + 字幕
- 🚀 **性能优化** - 批量提交 + 并行处理 + 智能缓存
- 📊 **进度显示** - 实时进度条
- 💾 **断点续传** - 中断后可继续
- ⚙️ **灵活配置** - YAML 配置文件

## 快速开始

### 安装

```bash
# 克隆项目
git clone https://github.com/Dupenn/videoMaker.git
cd videoMaker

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
cp config/config.yaml.example config/config.yaml

# 编辑配置（可选：配置阿里云百炼 API Key 和模型）
vim config/config.yaml

# 配置 LLM 模型（可选）
# 在 config/config.yaml 中设置:
# story:
#   llm_model: deepseek-v3.2  # 推荐模型
#   # 可选: deepseek-v3.2, deepseek-r1, qwen-plus, qwen-max, kimi-k2-thinking, glm-4.7

# 使用配置运行
python3 run.py
```

### 配置阿里云百炼（可选）

如需使用 AI 生成更多样化的故事和图片：

1. 访问 https://dashscope.aliyun.com/
2. 注册并开通 DashScope 服务（有免费额度）
3. 获取 API Key
4. 编辑 `config/config.yaml`：

```yaml
story:
  use_llm: true  # 启用 LLM
  llm_service: qwen  # 使用阿里云百炼
  llm_model: deepseek-v3.2  # 推荐模型
  qwen_api_key: sk-你的密钥  # 填入 API Key
```

**优势**：
- ✅ 同一个 API Key 支持故事生成（DeepSeek、通义千问、Kimi、GLM）和图片生成（通义万相）
- ✅ 支持多种模型：DeepSeek、通义千问、Kimi、GLM 等
- ✅ 新用户有免费额度（100万Token）
- ✅ 价格比 OpenAI 便宜
- ✅ 国内访问稳定

## 配置说明

### config.yaml 完整示例

```yaml
# 故事生成配置
story:
  use_llm: false  # 是否使用大模型（需要 API Key）
  llm_service: qwen  # 推荐阿里云百炼（有免费额度）
  llm_model: deepseek-v3.2  # 推荐模型
  qwen_api_key: sk-xxxxx  # 阿里云百炼 API Key

# TTS 配置
tts:
  service: edge
  default_voice: 女声-温柔

# 图片生成配置
image:
  service: multi  # 自动降级：通义万相 → Unsplash → Craiyon → Pollinations
  parallel_workers: 3  # 并发数
  cache_enabled: true  # 启用缓存
  request_interval: 0  # Pollinations 请求前等待秒数（默认 0 不等待；被限制时可设为 1.5）

# 视频配置
video:
  preset: faster  # 编码速度
  threads: 4  # 线程数
  use_ffmpeg_subtitle: false  # 是否用 ffmpeg 烧录字幕（需安装 ffmpeg）
  subtitle_font: ""  # 字幕字体文件路径，留空自动探测系统中文字体（推荐）
  subtitle_font_size: 48  # 字幕字号
  image_fit_mode: cover  # cover=等比缩放后居中裁剪（避免变形，默认）；stretch=拉伸填满
```

### 图片与字幕质量说明

- **图片不变形**：`image_fit_mode: cover` 会将图片等比缩放后居中裁剪到目标尺寸，避免拉伸变形；如需填满画面可选择 `stretch`。
- **中文字幕字体**：默认自动探测系统中文字体（macOS PingFang、Windows 微软雅黑、Linux Noto/文泉驿），无需手动配置；如需指定，把 `subtitle_font` 设为字体文件绝对路径。若系统无中文字体，可改用 `use_ffmpeg_subtitle: true` 走 ffmpeg 烧录。
- **缓存隔离**：各图片 API 使用独立缓存键，且缓存图片会先校验有效性，损坏或错误的缓存会被自动清除。
- **字幕时长**：按句子字数比例分配时长，长句显示更久；若使用 Edge TTS 的精确时间戳，则按真实语音停顿对齐。
- **请求间隔**：Pollinations 默认不再固定等待 1.5 秒；如需限流，配置 `image.request_interval`。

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
videoMaker/
├── videoMaker/                    # 源代码
│   ├── auto_generate.py   # 主程序
│   ├── story_generator.py # 文案生成
│   ├── config.py          # 配置管理
│   ├── logger.py          # 日志系统
│   ├── utils.py           # 工具函数
│   └── services/          # 服务模块
│       ├── llm.py         # LLM 故事生成
│       ├── tts.py         # 语音生成
│       ├── image.py       # 图片生成
│       ├── video.py       # 视频合成
│       └── subtitle.py    # 字幕生成
├── docs/                   # 文档
│   ├── CODE_COMMENTS.md
│   ├── SUBTITLE_GUIDE.md
│   └── LLM_GUIDE.md       # LLM 集成指南
├── tests/                  # 测试脚本
│   ├── test_architecture.py
│   ├── test_qwen.py       # 阿里云百炼测试
│   └── test_wanx.py       # 通义万相测试
├── config/                 # 配置文件
│   └── config.yaml.example
├── logs/                   # 日志目录
├── output/                 # 输出目录
├── run.py                  # 启动脚本
├── requirements.txt        # 依赖包
├── README.md              # Project documentation (English)
└── README.zh-CN.md         # 项目文档（中文）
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
  service: multi  # 可选: qwen_wanx, pollinations, craiyon, unsplash, multi
```

- **multi**: 自动降级（通义万相 → Unsplash → Craiyon → Pollinations → 文字封面）
- **qwen_wanx**: 通义万相（AI 生成，高质量，推荐）
- **unsplash**: Unsplash（真实照片，快速）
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

### 2026-01-21

#### 阿里云百炼和通义万相集成
- 🤖 集成阿里云百炼 (DashScope) 支持多种 LLM 生成故事
- 🎯 支持 DeepSeek、通义千问、Kimi、GLM 等多种模型
- 🎨 集成通义万相 (Wanx) AI 图片生成
- ✅ 支持 LLM 自动降级到模板生成
- 🔑 使用同一个 API Key（百炼+万相）

#### 图片生成优化
- 🎨 通义万相作为首选图片 API（稳定、高质量）
- ⚡ 批量提交任务后统一轮询，提升效率
- 🔄 自动降级：通义万相 → Unsplash → Craiyon → Pollinations
- 💾 优化缓存策略，支持断点续传

#### LLM 集成
- 🤖 支持阿里云百炼（DeepSeek、通义千问、Kimi、GLM）和 OpenAI GPT
- 🎯 优先使用阿里云百炼（有免费额度）
- 📝 从配置文件读取 API Key 和模型配置
- 🎬 LLM 生成按场景分段，兼容现有流程
- ⚙️ 支持配置文件自定义模型选择

#### 测试和文档
- 🧪 添加阿里云百炼 LLM 测试脚本
- 🧪 添加通义万相图片生成测试脚本
- 📚 创建 LLM 集成指南 (docs/LLM_GUIDE.md)
- 📝 更新配置说明和使用文档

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

#### 早期图片生成优化
- 🎨 集成多个免费图片 API（Pollinations / Craiyon / Unsplash）
- 🔄 自动降级机制（API 失败自动切换）
- 🛡️ Pollinations 超限检测（智能识别超限图片）
- 💾 优化缓存策略（基于故事标题+关键词）
- ⏱️ 请求间隔改为可配置（`image.request_interval`，默认 0 不等待）
- 📊 增强日志记录（详细记录每个 API 状态）

#### 性能优化
- 🚀 首次生成提升 2x（并行+缓存）
- 🚀 缓存生成提升 14x
- 🚀 图片生成提升 3x（并行处理）
- ⚡ 批量提交优化节省 10-15 秒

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

- GitHub: https://github.com/Dupenn/videoMaker
- Issues: https://github.com/Dupenn/videoMaker/issues
