# makeMoney - 短视频自动生成系统

## 项目描述
自动生成短视频爆款故事，从文案到成品视频一键完成。

## 功能特点
- ✅ 自动生成家庭伦理爆款故事文案
- ✅ 文字转语音（TTS）- 使用 Edge TTS（免费）
- ✅ AI 图片生成 - 使用 Pollinations AI（免费）
- ✅ 自动生成字幕
- ✅ 视频自动合成（多图轮播+音频+字幕）
- ✅ 模块化设计，方便替换服务
- ✅ 按标题独立目录，支持多任务并行

## 支持的故事类型
- 逆袭爽文
- 温情感人
- 悬疑反转
- 邻里纠纷

## 支持的语音类型
- 女声-温柔（默认）
- 女声-亲切
- 男声-沉稳
- 男声-温和

## 安装
```bash
pip install -r requirements.txt
```

## 使用

### 一键生成视频
```bash
# 随机生成（3张图片）
python3 auto_generate.py

# 指定故事类型
python3 auto_generate.py 悬疑反转

# 指定故事类型、语音和图片数量
python3 auto_generate.py 温情感人 女声-亲切 5

# 查看帮助
python3 auto_generate.py --help
```

### 单独使用各模块
```bash
# 只生成故事文案
python3 main.py 逆袭爽文
```

## 输出文件结构
```
output/
└── 20260120_173221_楼上天天半夜跳绳，我一招让她闭嘴了/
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
├── config.py               # 配置文件（方便替换服务）
├── utils.py                # 工具函数
├── main.py                 # 故事文案生成
├── auto_generate.py        # 自动化流程
├── services/               # 服务模块（可替换）
│   ├── tts.py             # TTS服务接口
│   ├── image.py           # 图片生成接口
│   ├── video.py           # 视频合成
│   └── subtitle.py        # 字幕生成
├── requirements.txt        # 依赖包
└── output/                 # 输出目录
```

## 技术栈
- Edge TTS - 免费文字转语音
- Pollinations AI - 免费 AI 图片生成
- MoviePy - 视频处理
- Pillow - 图片处理

## 扩展性
系统采用模块化设计，可以轻松替换服务：

### 替换 TTS 服务
编辑 `config.py`，修改 `TTS_SERVICE` 配置，然后在 `services/tts.py` 中添加新的实现类。

### 替换图片生成服务
编辑 `config.py`，修改 `IMAGE_SERVICE` 配置，然后在 `services/image.py` 中添加新的实现类。

### 支持多任务并行
按标题创建独立目录，不同任务互不干扰，可以同时运行多个生成任务。
