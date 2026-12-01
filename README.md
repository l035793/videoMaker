English | [简体中文](README.zh-CN.md)

# videoMaker - Automated Short-Video Generator

Generate short-form videos end-to-end: story/script → TTS narration → AI images → subtitles → final video.

## Features

- Smart story/script generation: templates, keyword-based, or LLM-generated
- DashScope (Alibaba Cloud Bailian) integration: DeepSeek / Qwen / Kimi / GLM and more (free tier available)
- Text-to-speech: Edge TTS (free, high quality), with precise WordBoundary subtitle timestamps
- Tongyi Wanxiang (Wanx) images: high-quality AI images (preferred, free tier available)
- Multi-API fallback for images: Wanx / Unsplash / Craiyon / Pollinations (auto switch)
- Automatic subtitles: SRT subtitles aligned to real speech timestamps when using Edge TTS
- Video composition: image slideshow + audio + subtitles
- Performance: batching + parallelism + caching
- Progress bar
- Resume support: continue after interruption
- Flexible YAML configuration

## Quick Start

### Install

```bash
# Clone
git clone https://github.com/Dupenn/videoMaker.git
cd videoMaker

# Install dependencies
pip install -r requirements.txt
```

### Basic Usage

```bash
# Generate a random video
python3 run.py

# Specify story type
python3 run.py 逆袭爽文

# Full arguments
python3 run.py 温情感人 女声-亲切 5
```

### Keyword-Based Story

```bash
python3 run.py 逆袭爽文 --keywords 婆婆,离婚,创业
python3 run.py 邻里纠纷 --keywords 楼上,跳绳,音响
```

## Usage Guide

### CLI

```bash
python3 run.py [故事类型] [语音类型] [图片数量] [options]
```

Parameters:

| Parameter | Meaning | Examples |
| --- | --- | --- |
| 故事类型 | Story style | 逆袭爽文、温情感人、悬疑反转、邻里纠纷、童话故事、少儿英语 |
| 语音类型 | TTS voice | 女声-温柔、女声-亲切、男声-沉稳、男声-温和 |
| 图片数量 | Number of images | 1-10 (default: 3) |

Options:

| Option | Meaning |
| --- | --- |
| `--keywords <k1,k2,k3>` | Generate story from keywords (comma-separated) |
| `--resume <dir>` | Resume from an output directory |
| `--ffmpeg-subtitle` | Burn subtitles with ffmpeg (experimental) |
| `--help` | Show help |

### Keywords

Format: `keyword1,keyword2,keyword3`

- keyword1: main character/object
- keyword2: conflict
- keyword3: resolution

The system can also recognize fairy-tale keywords (e.g., Little Red Riding Hood, the Big Bad Wolf) without you explicitly selecting a story type.

## Resume

```bash
python3 run.py --resume output/20260121_123456_title
```

## Configuration

```bash
# Copy the sample config
cp config/config.yaml.example config/config.yaml

# Edit (optional: set DashScope API key / model)
vim config/config.yaml

# Run
python3 run.py
```

### DashScope (Optional)

To generate richer stories and higher-quality images:

1. Open DashScope: https://dashscope.aliyun.com/
2. Sign up and enable DashScope (free tier available)
3. Create an API key
4. Edit `config/config.yaml`:

```yaml
story:
  use_llm: true
  llm_service: qwen
  llm_model: deepseek-v3.2
  qwen_api_key: sk-your-key
```

## Output Layout

```
output/
└── 20260121_173221_title/
    ├── story.json          # story/script
    ├── audio.mp3           # narration
    ├── subtitles.srt       # subtitles
    ├── final_video.mp4     # final video
    └── images/
        ├── scene_1.jpg
        ├── scene_2.jpg
        └── scene_3.jpg
```

## Project Structure

```
videoMaker/
├── videoMaker/             # source code
│   ├── auto_generate.py
│   ├── story_generator.py
│   ├── config.py
│   ├── logger.py
│   ├── utils/
│   └── services/
├── docs/
├── tests/
├── config/
├── logs/
├── output/
├── run.py
├── requirements.txt
├── README.md               # English
└── README.zh-CN.md          # 简体中文
```

## Quality Notes

- **Image fit**: `image.image_fit_mode: cover` (default) scales proportionally and center-crops to avoid distortion; use `stretch` to fill the frame.
- **Chinese subtitles**: `video.subtitle_font` is empty by default — the app auto-detects a system CJK font (PingFang on macOS, Microsoft YaHei on Windows, Noto/WenQuanYi on Linux). Set an absolute font path to override. If no CJK font is found, consider `video.use_ffmpeg_subtitle: true`.
- **Subtitle timing**: Edge TTS produces per-sentence WordBoundary timestamps and the subtitle generator uses them when available; otherwise duration is estimated by character count.
- **Request interval**: `image.request_interval` (default `0`) controls an optional wait before Pollinations requests; the previous hard-coded 1.5s wait is gone.

## Documentation

- `docs/CODE_COMMENTS.md`
- `docs/SUBTITLE_GUIDE.md`
- `docs/LLM_GUIDE.md`
- `docs/PHASE1_ARCHITECTURE.md`

## License

MIT License

## Contact

- GitHub: https://github.com/Dupenn/videoMaker
- Issues: https://github.com/Dupenn/videoMaker/issues
