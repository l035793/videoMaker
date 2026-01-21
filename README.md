# makeMoney - 短视频自动生成系统

## 项目描述
自动生成短视频爆款故事，从文案到成品视频一键完成。

## ✨ 新特性 (v2.0)
- 🚀 **性能提升 2x**: 并行图片生成 + 智能缓存
- 📊 **进度条显示**: 实时查看生成进度
- 💾 **断点续传**: 中断后可继续生成
- ⚙️ **YAML 配置**: 灵活自定义所有参数
- 🛡️ **异常处理**: 全面的错误处理和日志
- 📝 **类型注解**: 更好的代码提示和检查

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

# 断点续传（中断后继续）
python3 auto_generate.py --resume output/20260121_123456_标题

# 查看帮助
python3 auto_generate.py --help
```

### 自定义配置
```bash
# 复制配置示例
cp config.yaml.example config.yaml

# 编辑配置文件
vim config.yaml

# 使用自定义配置运行
python3 auto_generate.py
```

### 单独使用各模块
```bash
# 只生成故事文案
python3 main.py 逆袭爽文
```

## 性能对比

| 场景 | v1.0 | v2.0 | 提升 |
|------|------|------|------|
| 首次生成 | ~210s | ~105s | **2x** |
| 缓存生成 | ~210s | ~15s | **14x** |
| 图片生成 | ~90s | ~30s | **3x** |

## 输出文件结构
```
output/
└── 20260121_173221_楼上天天半夜跳绳，我一招让她闭嘴了/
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
├── config.py               # 配置文件（支持YAML）
├── config.yaml.example     # 配置示例
├── logger.py               # 日志系统
├── utils.py                # 工具函数
├── main.py                 # 故事文案生成
├── auto_generate.py        # 自动化流程
├── services/               # 服务模块（可替换）
│   ├── tts.py             # TTS服务接口
│   ├── image.py           # 图片生成接口（支持并行+缓存）
│   ├── video.py           # 视频合成
│   └── subtitle.py        # 字幕生成
├── requirements.txt        # 依赖包
├── logs/                   # 日志目录
└── output/                 # 输出目录
    └── .cache/            # 缓存目录
```

## 技术栈
- Edge TTS - 免费文字转语音
- Pollinations AI - 免费 AI 图片生成
- MoviePy - 视频处理
- Pillow - 图片处理
- tqdm - 进度条显示
- PyYAML - 配置文件解析

## 扩展性
系统采用模块化设计，可以轻松替换服务：

### 替换 TTS 服务
编辑 `config.yaml`，修改 `tts.service` 配置，然后在 `services/tts.py` 中添加新的实现类。

### 替换图片生成服务
编辑 `config.yaml`，修改 `image.service` 配置，然后在 `services/image.py` 中添加新的实现类。

### 调整性能参数
```yaml
# config.yaml
image:
  parallel_workers: 5  # 增加并发数

video:
  preset: medium       # 提升质量
  threads: 8          # 增加线程数
```

## 高级功能

### 查看日志
```bash
# 实时查看日志
tail -f logs/20260121.log

# 查看所有日志
ls logs/
```

### 清理缓存
```bash
# 清理图片缓存（释放磁盘空间）
rm -rf output/.cache/images/*
```

### 批量生成
```bash
# 使用循环批量生成
for type in 逆袭爽文 温情感人 悬疑反转 邻里纠纷; do
    python3 auto_generate.py "$type"
done
```

## 优化文档
- [批次1优化报告](OPTIMIZATION_BATCH1.md) - 异常处理和日志
- [批次2优化报告](OPTIMIZATION_BATCH2.md) - 性能优化
- [总体优化报告](OPTIMIZATION_SUMMARY.md) - 完整优化总结

## 常见问题

### Q: 图片生成失败怎么办？
A: 系统会自动使用备用文字封面，不影响视频生成。

### Q: 如何提升视频质量？
A: 修改 `config.yaml` 中的 `video.preset` 为 `medium` 或 `slow`。

### Q: 生成中断了怎么办？
A: 使用 `--resume` 参数继续：`python3 auto_generate.py --resume output/项目目录`

### Q: 如何加快生成速度？
A: 增加 `image.parallel_workers` 和 `video.threads` 参数。

## 许可证
本项目采用 [MIT License](LICENSE) 开源协议。

这意味着你可以：
- ✅ 自由使用、复制、修改本项目
- ✅ 用于商业或个人项目
- ✅ 分发和再授权
- ✅ 无需支付任何费用

唯一要求：保留原始版权声明和许可证声明。

## 更新日志

### v2.0 (2026-01-21)
- ✨ 新增进度条显示
- ✨ 新增断点续传功能
- ✨ 新增 YAML 配置支持
- 🚀 性能提升 2x（并行+缓存）
- 🛡️ 全面异常处理和日志
- 📝 添加类型注解和文档

### v1.0 (2026-01-20)
- 🎉 初始版本发布
- ✅ 基础视频生成功能
