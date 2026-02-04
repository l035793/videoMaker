# videoMaker 项目开发规则

## 📋 目录

- [代码规范](#代码规范)
- [架构原则](#架构原则)
- [异常处理](#异常处理)
- [日志规范](#日志规范)
- [API 集成](#api-集成)
- [性能优化](#性能优化)
- [测试规范](#测试规范)
- [提交规范](#提交规范)

---

## 代码规范

### 1. Python 代码风格

- 遵循 **PEP 8** 规范
- 使用 **4 个空格** 缩进
- 行长度不超过 **120 字符**
- 使用 **类型注解**（Type Hints）

```python
def generate_image(self, prompt: str, output_path: str, max_retries: int = 3) -> Optional[str]:
    """生成图片"""
    pass
```

### 2. 命名规范

| 类型 | 规范 | 示例 |
|------|------|------|
| 类名 | PascalCase | `ImageGenerator`, `MultiAPIImageGenerator` |
| 函数/方法 | snake_case | `generate_image()`, `check_resume()` |
| 变量 | snake_case | `output_path`, `max_retries` |
| 常量 | UPPER_SNAKE_CASE | `MAX_RETRIES`, `CACHE_DIR` |
| 私有方法 | _snake_case | `_get_cache_path()`, `_is_rate_limit_image()` |

### 3. 文档字符串

所有公共函数必须有完整的 docstring：

```python
def generate_image(self, prompt: str, output_path: str) -> Optional[str]:
    """
    生成图片
    
    Args:
        prompt: 图片提示词
        output_path: 输出路径
        
    Returns:
        生成的图片路径，失败返回 None
        
    Raises:
        ValidationError: 参数验证失败
        ImageGenerationError: 图片生成失败
    """
```

---

## 架构原则

### 1. 模块化设计

```
videoMaker/
├── exceptions.py      # 统一异常定义
├── constants.py       # 常量集中管理
├── models/            # 数据模型
├── services/          # 服务模块（独立、可替换）
├── utils/             # 工具函数
└── config.py          # 配置管理
```

### 2. 单一职责原则

- 每个模块只负责一个功能
- 服务类只处理特定服务（TTS、图片、视频等）
- 工具函数保持简单和通用

### 3. 依赖注入

```python
# 使用工厂模式
tts_service = get_tts_service()
image_service = get_image_service()
```

### 4. 配置外部化

- 所有配置项放在 `config.yaml`
- 使用 `constants.py` 管理常量
- 避免硬编码

---

## 异常处理

### 1. 使用自定义异常

```python
from exceptions import ImageGenerationError, ValidationError

# ❌ 错误
raise ValueError("参数错误")

# ✅ 正确
raise ValidationError("参数错误")
```

### 2. 异常层级

```
VideoMakerError (基类)
├── ConfigError
├── StoryGenerationError
├── TTSError
├── ImageGenerationError
├── VideoCompositionError
├── SubtitleGenerationError
├── ValidationError
└── ResumeError
```

### 3. 异常处理规范

```python
try:
    result = api.generate_image(prompt, output_path)
except ValidationError:
    # 参数错误，直接抛出
    raise
except ImageGenerationError as e:
    # 业务错误，记录日志后处理
    logger.error(f"图片生成失败: {e}")
    return None
except Exception as e:
    # 未知错误，包装后抛出
    logger.error(f"未知错误: {e}")
    raise ImageGenerationError(f"图片生成异常: {e}")
```

---

## 日志规范

### 1. 日志级别

| 级别 | 使用场景 | 示例 |
|------|----------|------|
| INFO | 正常流程 | `logger.info("✅ 图片生成成功")` |
| WARNING | 可恢复错误 | `logger.warning("⚠️ API 失败，尝试下一个")` |
| ERROR | 严重错误 | `logger.error("❌ 所有 API 均失败")` |

### 2. 日志格式

```python
# ✅ 使用 emoji 增强可读性
logger.info("🎨 开始生成图片")
logger.info("📡 尝试使用 Unsplash API...")
logger.info("✅ 生成成功")
logger.warning("⚠️ 检测到超限")
logger.error("❌ 生成失败")

# ✅ 包含关键信息
logger.info(f"图片验证通过: {img_size}, {file_size} bytes")
logger.error(f"Pollinations 检测到超限: 大小={file_size}, 尺寸={img_size}")
```

### 3. 日志内容

- 包含操作名称
- 包含关键参数
- 包含结果状态
- 避免敏感信息（API Key 等）

---

## API 集成

### 1. 多 API 自动降级

```python
class MultiAPIImageGenerator:
    def __init__(self):
        self.apis = [
            ("Unsplash", UnsplashAPI()),      # 优先
            ("Craiyon", CraiyonAI()),         # 备用
            ("Pollinations", PollinationsAI()), # 最后
        ]
    
    def generate_image(self, prompt, output_path):
        for api_name, api in self.apis:
            try:
                result = api.generate_image(prompt, output_path)
                if result:
                    return result
            except Exception as e:
                logger.warning(f"{api_name} 失败: {e}")
                continue
        
        # 所有 API 失败，使用保底方案
        return self.generate_simple_cover(...)
```

### 2. API 请求规范

- **添加超时**: `timeout=30`
- **添加重试**: `max_retries=3`
- **添加间隔**: `time.sleep(1.5)`
- **错误处理**: 捕获并记录所有异常

### 3. 缓存策略

```python
# 缓存键 = MD5(完整 prompt)
cache_key = hashlib.md5(prompt.encode()).hexdigest()

# Prompt 必须包含故事特定信息
prompt = f"{title}, {keywords}, scene, style"
```

### 4. 超限检测

```python
# 检测特定特征
if self._is_rate_limit_image(file_size, img_size):
    logger.error("检测到超限图片")
    raise ImageGenerationError("API 已达限制")
```

---

## 性能优化

### 1. 并行处理

```python
# 使用 ThreadPoolExecutor 并行生成图片
with ThreadPoolExecutor(max_workers=3) as executor:
    futures = [executor.submit(generate, prompt) for prompt in prompts]
```

### 2. 缓存机制

- **图片缓存**: 基于 prompt MD5
- **缓存位置**: `output/.cache/images/`
- **缓存检查**: 生成前先检查缓存

### 3. 资源管理

```python
# 使用 context manager
with open(file, 'rb') as f:
    data = f.read()

# 及时关闭资源
try:
    audio = AudioFileClip(path)
    # 使用 audio
finally:
    audio.close()
```

---

## 测试规范

### 1. 单元测试

```python
def test_generate_image():
    api = PollinationsAI()
    result = api.generate_image("test", "/tmp/test.jpg")
    assert result is not None
    assert os.path.exists(result)
```

### 2. 集成测试

```python
def test_multi_api_fallback():
    # 测试 API 降级机制
    api = MultiAPIImageGenerator()
    result = api.generate_image("test", "/tmp/test.jpg")
    assert result is not None
```

### 3. 架构测试

运行 `test_architecture.py` 验证：
- 异常类正常工作
- 常量定义正确
- 数据模型可用
- 服务模块可导入

---

## 提交规范

### 1. Commit 消息格式

```
<type>: <subject>

<body>

<footer>
```

### 2. Type 类型

| Type | 说明 | 示例 |
|------|------|------|
| feat | 新功能 | `feat: 添加少儿英语故事类型` |
| fix | Bug 修复 | `fix: 修复 Pollinations 超限检测` |
| docs | 文档更新 | `docs: 更新 README` |
| style | 代码格式 | `style: 格式化代码` |
| refactor | 重构 | `refactor: 重构图片服务` |
| perf | 性能优化 | `perf: 优化并行处理` |
| test | 测试 | `test: 添加单元测试` |
| chore | 构建/工具 | `chore: 更新依赖` |

### 3. 示例

```bash
feat: 添加 Pollinations 超限图片智能检测

问题：
- Pollinations 超限时返回特定图片
- 大小约 130-140KB，尺寸 576x1024

解决方案：
1. 记录超限图片特征
2. 检测到超限立即停止
3. 自动切换到其他 API

效果：
- 快速识别超限状态
- 避免浪费请求
```

---

## 项目特定规则

### 1. 图片生成

- **Prompt 格式**: `{title}, {keywords}, {scene}, {style}`
- **请求间隔**: 1.5 秒
- **超时设置**: 30 秒
- **重试次数**: 3 次
- **缓存策略**: 基于完整 prompt

### 2. 故事生成

- **支持类型**: 逆袭爽文、温情感人、悬疑反转、邻里纠纷、童话故事、少儿英语
- **关键字格式**: `关键字1,关键字2,关键字3`
- **智能识别**: 自动识别童话关键词

### 3. 视频生成

- **默认尺寸**: 1080x1920 (竖屏)
- **默认帧率**: 30 FPS
- **编码预设**: faster
- **字幕方式**: MoviePy（默认）

### 4. 文件命名

- **项目目录**: `YYYYMMDD_HHMMSS_标题`
- **图片文件**: `scene_1.jpg`, `scene_2.jpg`
- **视频文件**: `final_video.mp4`
- **音频文件**: `audio.mp3`
- **字幕文件**: `subtitles.srt`

---

## 禁止事项

### ❌ 绝对禁止

1. **硬编码配置** - 所有配置必须在 `config.yaml` 或 `constants.py`
2. **使用通用异常** - 必须使用自定义异常
3. **忽略错误** - 所有异常必须处理或记录
4. **暴露敏感信息** - API Key 等不能出现在日志中
5. **阻塞主线程** - 耗时操作使用异步或多线程

### ⚠️ 谨慎使用

1. **全局变量** - 尽量避免，使用配置或参数传递
2. **递归** - 注意深度限制
3. **大文件操作** - 注意内存使用
4. **频繁 I/O** - 考虑缓存和批处理

---

## 文档更新规范

### 📝 必须更新文档的情况

当代码有以下**重大变更**时，必须同步更新相关文档：

#### 1. 新增功能
- 更新 `README.md` 的功能列表
- 更新 `README.md` 的使用示例
- 更新 `README.md` 的更新日志
- 如有必要，创建专门的功能文档

#### 2. API 变更
- 更新 `README.md` 的 API 说明
- 更新相关配置示例
- 更新使用示例

#### 3. 配置变更
- 更新 `config.yaml.example`
- 更新 `README.md` 的配置说明
- 说明新旧配置的兼容性

#### 4. 架构变更
- 更新或创建架构文档（如 `PHASE1_ARCHITECTURE.md`）
- 更新 `README.md` 的项目结构
- 更新 `CONTRIBUTING.md` 的架构原则

#### 5. 依赖变更
- 更新 `requirements.txt`
- 在 `README.md` 中说明新依赖的用途

### 📋 文档更新清单

提交重大变更时，检查以下文档是否需要更新：

- [ ] `README.md` - 项目说明和使用指南
  - [ ] 功能列表
  - [ ] 使用示例
  - [ ] 配置说明
  - [ ] 更新日志
- [ ] `CONTRIBUTING.md` - 开发规则（如有架构变更）
- [ ] `config.yaml.example` - 配置示例（如有配置变更）
- [ ] `docs/` 目录下的相关文档
- [ ] 代码注释和 docstring

### 📝 更新日志格式

在 `README.md` 的更新日志中使用以下格式：

```markdown
### YYYY-MM-DD

#### 分类标题
- 🎨 emoji 描述变更内容
- ✨ 新增功能说明
- 🐛 Bug 修复说明
- 📝 文档更新说明
```

**Emoji 使用规范**：

| Emoji | 含义 | 使用场景 |
|-------|------|----------|
| ✨ | 新功能 | 添加新功能 |
| 🐛 | Bug 修复 | 修复 Bug |
| 🚀 | 性能优化 | 性能提升 |
| 🏗️ | 架构变更 | 架构优化 |
| 📝 | 文档 | 文档更新 |
| 🎨 | 样式/格式 | 代码格式化 |
| 🔧 | 配置 | 配置变更 |
| 🛡️ | 安全 | 安全相关 |
| 💾 | 数据 | 数据相关 |
| 🔄 | 重构 | 代码重构 |

### ⚠️ 文档更新注意事项

1. **及时更新** - 代码提交时同步更新文档
2. **保持一致** - 文档内容与代码实现保持一致
3. **清晰准确** - 使用清晰的语言，避免歧义
4. **示例完整** - 提供完整可运行的示例
5. **版本标注** - 在更新日志中标注日期和版本

### ⚠️ 重要规则

**每次项目代码有较大变更时，必须将相关变更内容更新到文档中！**

这包括但不限于：
- 新增功能 → 更新 README.md 功能列表和使用示例
- 修改 API → 更新 API 文档和配置说明
- 架构调整 → 更新架构文档
- 配置变更 → 更新 config.yaml.example
- 性能优化 → 更新性能对比数据

**不更新文档的 PR 将不会被合并！**

### 🔍 文档审查

提交 PR 时，审查者会检查：

- 文档是否与代码变更同步
- 示例是否可运行
- 说明是否清晰
- 格式是否规范

---

## 代码审查清单

提交代码前检查：

- [ ] 代码符合 PEP 8 规范
- [ ] 所有函数有类型注解
- [ ] 所有公共函数有 docstring
- [ ] 使用自定义异常
- [ ] 添加适当的日志
- [ ] 没有硬编码配置
- [ ] 没有敏感信息
- [ ] 测试通过
- [ ] Commit 消息规范
- [ ] **文档已同步更新**（重要！）

### 文档更新检查

如果代码有重大变更，确认已更新：

- [ ] README.md 的功能列表和使用示例
- [ ] README.md 的更新日志
- [ ] config.yaml.example（如有配置变更）
- [ ] 相关技术文档（如有架构变更）
- [ ] 代码注释和 docstring

---

## 参考资源

- [PEP 8 -- Style Guide for Python Code](https://www.python.org/dev/peps/pep-0008/)
- [Google Python Style Guide](https://google.github.io/styleguide/pyguide.html)
- [项目文档](docs/)
- [架构说明](docs/PHASE1_ARCHITECTURE.md)

---

**最后更新**: 2026-01-21
**维护者**: videoMaker Team
