# 情感文案随拍视频 · 工作流跑通说明

> 目标：把「文案 → 配音 → 配图 → 字幕 → 竖屏成片」这条管线在本地跑通，并用自己写的情感随拍文案直接出片。
> 基线项目：[Dupenn/videoMaker](https://github.com/Dupenn/videoMaker)（MIT），本目录在其之上新增了自定义文案入口 `custom_run.py`。

## 一、本次跑通结果（2026-12-02 实测）

| 成片 | 模式 | 时长 | 画幅 | 字幕 | 结果 |
|---|---|---|---|---|---|
| `output/20261202_091307_女儿嫌我丢人，十年后她哭着喊妈/` | 内置故事模板 | 111.72 s | 1080×1920 竖屏 | 28 条（估算时长） | ✅ 出片 h264+aac |
| `output/20261202_092608_后来才懂/` | 自定义情感文案 | 24.65 s | 1080×1920 竖屏 | 6 条（TTS 精确时间戳对齐） | ✅ 出片 h264+aac |

两条链路均验证：文案落盘 → edge-tts 配音 → 配图（多 API 降级 + 文字封面兜底）→ SRT 字幕 → MoviePy 竖屏合成，全环节无报错。

## 二、环境前提（已在本机就绪）

- Python 3.12、ffmpeg 4.4、pip
- 依赖：`pip install -r requirements.txt`（edge-tts / requests / pillow / moviepy≥2.0 / tqdm / pyyaml）
- 中文字体：系统已装 Noto Sans CJK（`/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc`），字幕中文可正常渲染、无乱码
- 配置：`config/config.yaml`（由 `config/config.yaml.example` 复制），默认 `use_llm: false`、图片 `multi` 降级、竖屏 1080×1920

## 三、两种出片方式

### 1. 内置模板（快速验证管线）

```bash
python3 run.py 温情感人 女声-温柔 3
# 可选类型：逆袭爽文 / 温情感人 / 悬疑反转 / 邻里纠纷 / 童话故事 / 少儿英语
# 可选语音：女声-温柔 / 女声-亲切 / 男声-沉稳 / 男声-温和
```

### 2. 自定义情感随拍文案（日常用这条）

把写好的文案放进 `input/文案.txt`，然后：

```bash
python3 custom_run.py --file input/文案.txt --title 后来才懂 --voice 女声-温柔 --num-images 3
```

参数：
- `--file`：文案纯文本路径，每行/每句一段，空行可分段
- `--title`：视频标题，同时作为项目目录名
- `--voice`：配音类型，同上
- `--num-images`：配图数量 1–10
- `--keywords`：配图关键词（逗号分隔），缺省用标题
- `--ffmpeg-subtitle`：改用 ffmpeg 烧录字幕（MoviePy 字幕异常时的备选）

## 四、接入自己的情感文案模板

`custom_run.py` 不挑文案内容，只把 `txt` 原文送进配音与字幕。按既定随拍模板落稿即可：

**五段固定结构**
1. **扎心钩子**（首句 ≤12 字，直呼 / 反常识 / 场景独白）
2. **具体细节铺陈**（旧物、动作、原话，1–3 个）
3. **转折**（期待→落空 / 让步→反转 / 时间→顿悟）
4. **金句**（1–2 句，单独成行，能脱离上下文成立）
5. **软提问收尾**（引导评论，不喊口号、不说教）

**字数节奏**
- 15 s 口播：80–95 字
- 30 s 口播：150–180 字
- 本次示例 `input/文案.txt` 为 102 字，成片约 24.65 s

示例文案（遗憾告别，已在第二条成片中使用）：

```
后来才懂，不是所有喜欢都有结果。
我把聊天记录翻到了底，最后一句还是上个月那句“忙完再说”。
我没再追问，你也没再主动。
有些人只负责陪你走一程，教会你怎么去爱，然后转身离开。
遗憾归遗憾，路还是要往前赶。
你用了多久，才不再点开那个人的头像？
```

## 五、管线环节与可替换点

| 环节 | 现状实现 | 接入/替换位置 |
|---|---|---|
| 文案 | 模板 / 关键字填充 / 外部 txt | `story_generator.py`、`custom_run.py` |
| 配音 | edge-tts 免费音色（晓晓/晓伊/云希/云健） | `services/tts.py`；克隆音色需在此替换为音色克隆服务 |
| 配图 | 通义万相 → Unsplash → Craiyon → Pollinations → 文字封面兜底 | `services/image.py` |
| 字幕 | SRT，优先用 TTS 逐句时间戳，缺失时按字数估算 | `services/subtitle.py` |
| 合成 | MoviePy 2.x，1080×1920、30fps、h264+aac、白字黑边字幕 | `services/video.py` |
| BGM | **暂未接入**（当前成片只有旁白） | 合成前在 `services/video.py` 混入背景音乐并压旁白音量 |

## 六、现状限制（需留意）

1. **免费图床在当前网络环境大多不可用**：Unsplash 503、Craiyon 504、Pollinations 402/限流，3 张里常只有 1 张 AI 图，其余回退为文字封面。要稳定高质量配图，建议配阿里云百炼 Key 走通义万相（见下），或改用自备随拍素材 / 自有生图接口。
2. **克隆音色尚未接入**：现用 edge-tts 固定音色；如需复用自己的克隆音色，需在 `services/tts.py` 增加对应 TTS 实现。
3. **BGM 未混音**：现成片无背景音乐；"沿用原 BGM" 的需求需在合成环节加音频混音。
4. **长片渲染偏慢**：111 秒片子 MoviePy 逐帧合成约 11 分钟；15–25 秒随拍片通常 2–4 分钟。可调 `config.yaml` 的 `video.preset`（如 `ultrafast`）提速。
5. **配图与文案未必严格对应**：免费图床按关键词出图，情绪匹配度有限；情感随拍更稳的做法是自备素材图/视频片段。

## 七、可选增强

### 配置阿里云百炼（提升配图与文案质量）

编辑 `config/config.yaml`：

```yaml
story:
  use_llm: true
  llm_service: qwen
  llm_model: deepseek-v3.2
  qwen_api_key: sk-你的密钥
image:
  service: multi   # 通义万相作为首选
```

百炼新用户有免费额度，同一 Key 同时支持文案生成与通义万相配图。

### 产物目录结构（每条成片一份）

```
output/<时间戳>_<标题>/
├── story.json        # 文案（标题 / 正文 / 关键词）
├── audio.mp3         # 旁白配音
├── audio.mp3.timing.json  # 逐句时间戳（可选，用于字幕对齐）
├── subtitles.srt     # 字幕
├── final_video.mp4   # 成片
└── images/           # 配图 scene_1.jpg ...
```

## 八、仓库与下一步

- 代码已推送到 GitHub：`l035793/videoMaker`（基于 Dupenn/videoMaker 的 fork，含本目录增量 `custom_run.py`、`input/文案.txt`、本说明）。
- 待接入：BGM 混音、克隆音色；接入后再批量出片。
