# 代码注释说明

本文档说明项目中各模块的核心逻辑和关键代码。

## auto_generate.py - 主流程

### 核心函数

**generate_video()** - 视频生成主流程
```python
# 6个主要步骤：
# 1. 生成/加载故事文案（支持关键字自定义）
# 2. 生成语音（Edge TTS）
# 3. 并行生成图片（3线程，支持缓存）
# 4. 生成字幕（SRT格式）
# 5. 合成视频（MoviePy或ffmpeg）
# 6. 完成输出

# 断点续传逻辑：
# - 检查每个步骤的输出文件是否存在
# - 存在则跳过，不存在则执行
# - 通过 check_resume() 函数实现
```

**check_resume()** - 断点续传检查
```python
# 检查项目目录中的文件：
# - story.json: 文案文件
# - audio.mp3: 语音文件
# - images/*.jpg: 图片文件
# - subtitles.srt: 字幕文件
# - final_video.mp4: 最终视频
```

**main()** - 命令行参数解析
```python
# 参数解析逻辑：
# - 使用索引遍历 sys.argv
# - 支持位置参数（故事类型、语音、图片数）
# - 支持选项参数（--resume, --keywords, --ffmpeg-subtitle）
# - 参数优先级：命令行 > 配置文件 > 默认值
```

## main.py - 文案生成

### 核心函数

**generate_story()** - 故事生成入口
```python
# 两种生成方式：
# 1. 预设模板：从 STORY_TYPES 中随机选择
# 2. 关键字生成：调用 generate_story_from_keywords()
```

**generate_story_from_keywords()** - 关键字生成
```python
# 根据故事类型调用不同的生成函数：
# - 逆袭爽文: generate_comeback_story()
# - 温情感人: generate_touching_story()
# - 悬疑反转: generate_suspense_story()
# - 邻里纠纷: generate_neighbor_story()

# 关键字使用：
# - keyword_list[0]: 主要角色/事物
# - keyword_list[1]: 冲突点
# - keyword_list[2]: 解决方式
```

## services/image.py - 图片生成

### 核心逻辑

**generate_images_parallel()** - 并行生成
```python
# 使用 ThreadPoolExecutor 实现并行：
# 1. 创建线程池（默认3个worker）
# 2. 提交所有图片生成任务
# 3. 使用 as_completed() 获取完成的任务
# 4. 失败自动使用备用文字封面

# 性能提升：串行90s → 并行30s（3倍）
```

**缓存机制**
```python
# MD5 哈希缓存：
# 1. 对提示词计算 MD5 值作为缓存键
# 2. 检查缓存目录是否存在该文件
# 3. 存在则直接复制，不存在则生成并缓存

# 缓存目录：output/.cache/images/
# 性能提升：首次30s → 缓存<1s（30倍+）
```

## services/video.py - 视频合成

### 核心逻辑

**compose()** - 视频合成主函数
```python
# 合成流程：
# 1. 加载音频，获取时长
# 2. 验证图片文件
# 3. 创建图片片段（每张图片显示时长 = 总时长 / 图片数）
# 4. 拼接图片片段
# 5. 添加音频
# 6. 添加字幕（MoviePy或ffmpeg）
# 7. 渲染输出

# 资源管理：
# - 使用 try-finally 确保资源释放
# - audio.close() 和 video.close()
```

**字幕方案**
```python
# 方案1: MoviePy（默认）
# - 纯Python实现，无需额外依赖
# - 使用 TextClip 创建字幕片段
# - 使用 CompositeVideoClip 合成

# 方案2: ffmpeg（实验性）
# - 需要安装 ffmpeg
# - 使用 subtitles 滤镜烧录
# - 速度更快但兼容性问题
```

## services/subtitle.py - 字幕生成

### 核心逻辑

**generate()** - 字幕生成
```python
# 生成流程：
# 1. 按标点符号分割句子
# 2. 计算每句显示时长（总时长 / 句子数）
# 3. 生成 SRT 格式字幕
# 4. 写入文件

# SRT 格式：
# 序号
# 开始时间 --> 结束时间
# 字幕文本
# 空行
```

## config.py - 配置管理

### 核心逻辑

**load_config()** - 配置加载
```python
# 配置优先级：
# 1. 读取 config.yaml（如果存在）
# 2. 与默认配置合并
# 3. 用户配置覆盖默认配置

# 配置项：
# - tts: TTS服务配置
# - image: 图片生成配置（并发数、缓存）
# - video: 视频渲染配置（preset、threads）
# - output: 输出目录配置
```

## utils.py - 工具函数

### 核心函数

**sanitize_filename()** - 文件名清理
```python
# 清理逻辑：
# 1. 移除非法字符（<>:"/\|?*）
# 2. 限制长度（最多50字符）
# 3. 验证清理后不为空
```

**create_project_dir()** - 创建项目目录
```python
# 目录命名：时间戳_标题
# 格式：20260121_123456_标题
# 结构：
# - 项目根目录
#   - images/ （图片目录）
```

## logger.py - 日志系统

### 核心逻辑

**setup_logger()** - 日志配置
```python
# 双输出：
# 1. 文件输出：logs/YYYYMMDD.log
# 2. 控制台输出：实时显示

# 日志级别：INFO
# 格式：时间 - 级别 - 消息
```

## 性能优化要点

### 1. 并行处理
- 图片生成使用 ThreadPoolExecutor
- 3个线程并发下载
- 提速 3 倍

### 2. 缓存机制
- MD5 哈希作为缓存键
- 相同提示词直接复用
- 提速 30 倍+

### 3. 视频渲染
- preset: faster（编码速度优先）
- threads: 4（多线程编码）
- 提速 1.6 倍

### 4. 断点续传
- 检查每步输出文件
- 跳过已完成步骤
- 节省重复时间

## 错误处理策略

### 1. 参数验证
- 提前验证所有输入参数
- 给出清晰的错误提示
- 防止运行时错误

### 2. 异常捕获
- 每个服务模块独立异常处理
- 记录详细日志
- 向上抛出便于追踪

### 3. 资源清理
- 使用 try-finally 确保清理
- 关闭文件句柄和视频对象
- 防止资源泄漏

### 4. 容错机制
- 图片生成失败使用备用封面
- 字幕添加失败继续生成无字幕视频
- 单个图片失败不影响其他图片

## 扩展点

### 1. 添加新的 TTS 服务
```python
# 在 services/tts.py 中：
# 1. 继承 TTSBase 类
# 2. 实现 text_to_speech() 方法
# 3. 在 get_tts_service() 中添加分支
```

### 2. 添加新的图片服务
```python
# 在 services/image.py 中：
# 1. 继承 ImageGeneratorBase 类
# 2. 实现 generate_image() 方法
# 3. 在 get_image_service() 中添加分支
```

### 3. 添加新的故事类型
```python
# 在 main.py 中：
# 1. 在 STORY_TYPES 中添加预设模板
# 2. 或创建新的 generate_xxx_story() 函数
# 3. 在 generate_story_from_keywords() 中添加分支
```

## 调试技巧

### 1. 查看日志
```bash
# 实时查看
tail -f logs/20260121.log

# 搜索错误
grep "ERROR" logs/20260121.log
```

### 2. 断点续传测试
```bash
# 中断生成（Ctrl+C）
# 然后继续
python3 auto_generate.py --resume output/项目目录
```

### 3. 单独测试模块
```bash
# 只生成文案
python3 main.py 逆袭爽文

# 测试关键字
python3 main.py 逆袭爽文 --keywords 测试,关键字,生成
```
