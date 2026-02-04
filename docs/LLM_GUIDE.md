# 大模型故事生成指南

## 概述

系统支持使用大模型（LLM）生成更加多样化和生动的故事内容，替代固定的预设模板。

## 支持的 LLM

### 1. OpenAI GPT
- **模型**: gpt-3.5-turbo
- **优势**: 质量高，响应快
- **获取 API Key**: https://platform.openai.com/api-keys

### 2. 通义千问（Qwen）
- **模型**: qwen-turbo
- **优势**: 国内访问快，中文理解好
- **获取 API Key**: https://dashscope.console.aliyun.com/

## 配置方式

### 方式1: 环境变量（推荐）

```bash
# OpenAI
export OPENAI_API_KEY=sk-xxxxx

# 通义千问
export QWEN_API_KEY=sk-xxxxx

# 运行
python3 run.py
```

### 方式2: 配置文件

```yaml
# config.yaml
story:
  use_llm: true
  llm_service: auto  # 或 openai, qwen
  openai_api_key: sk-xxxxx  # 可选
  qwen_api_key: sk-xxxxx    # 可选
```

### 方式3: 禁用 LLM

```yaml
# config.yaml
story:
  use_llm: false  # 使用预设模板
```

## 自动降级机制

系统会按以下顺序尝试：

```
1. OpenAI GPT (如果配置了 API Key)
   ↓ 失败
2. 通义千问 (如果配置了 API Key)
   ↓ 失败
3. 预设模板 (保底方案)
```

## 使用示例

### 基础使用

```bash
# 自动使用 LLM 生成
python3 run.py 逆袭爽文

# 带关键字
python3 run.py 温情感人 --keywords 母亲,误会,和解
```

### 日志示例

```
🤖 使用 OpenAI 生成逆袭爽文故事...
✅ OpenAI 故事生成成功
✅ 标题: 被嫌弃的我，三年后让他们刮目相看
✅ 字数: 456 字
```

## LLM 生成的优势

### vs 预设模板

| 特性 | 预设模板 | LLM 生成 |
|------|----------|----------|
| 多样性 | ⭐⭐ | ⭐⭐⭐⭐⭐ |
| 质量 | ⭐⭐⭐ | ⭐⭐⭐⭐ |
| 速度 | ⭐⭐⭐⭐⭐ | ⭐⭐⭐ |
| 成本 | 免费 | 需要 API 费用 |
| 稳定性 | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐ |

### 适用场景

**推荐使用 LLM**：
- 需要大量不同的故事
- 追求故事质量和创意
- 有 API 预算

**推荐使用模板**：
- 快速测试
- 无 API 预算
- 对故事多样性要求不高

## Prompt 设计

系统会自动构建 prompt：

```
请创作一个{story_type}类型的短视频故事。

要求：
1. 故事长度：300-500字
2. 场景数量：3个
3. 情节紧凑，有冲突和反转
4. 适合短视频呈现
5. 语言口语化，接地气

关键元素：{keywords}

请按以下格式输出：
标题：[故事标题]
正文：[故事内容]
关键词：[关键词]
```

## 成本估算

### OpenAI GPT-3.5-turbo
- **输入**: ~$0.0005 / 1K tokens
- **输出**: ~$0.0015 / 1K tokens
- **单个故事**: ~$0.002-0.005 (约 ¥0.01-0.04)

### 通义千问
- **价格**: 更便宜
- **单个故事**: ~¥0.005-0.01

## 故障排查

### 问题1: LLM 生成失败

```
⚠️  OpenAI 生成失败: API key not found
⚠️  所有 LLM 均失败，将使用预设模板
```

**解决**：
1. 检查 API Key 是否正确
2. 检查网络连接
3. 查看 API 余额

### 问题2: 生成的故事格式不对

**解决**：
- 系统会自动解析
- 如果解析失败，会使用预设模板

### 问题3: 速度慢

**解决**：
- LLM 生成需要 3-10 秒
- 可以禁用 LLM 使用模板（秒级）

## 最佳实践

1. **混合使用** - 部分使用 LLM，部分使用模板
2. **缓存故事** - 好的故事可以保存复用
3. **监控成本** - 定期检查 API 使用量
4. **备用方案** - 始终保留预设模板作为备用

## 扩展

### 添加新的 LLM

1. 在 `videoMaker/services/llm.py` 中添加新类
2. 继承 `LLMBase`
3. 实现 `generate_story()` 方法
4. 在 `MultiLLMGenerator` 中注册

### 自定义 Prompt

修改 `_build_prompt()` 方法：

```python
def _build_prompt(self, story_type, keywords, num_scenes):
    return f"你的自定义 prompt..."
```

## 参考资源

- [OpenAI API 文档](https://platform.openai.com/docs)
- [通义千问 API 文档](https://help.aliyun.com/zh/dashscope/)
- [项目文档](../README.md)

---

**最后更新**: 2026-01-21
