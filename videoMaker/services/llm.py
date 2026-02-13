"""
大模型故事生成服务
支持多个 LLM API
"""

import os
import requests
from abc import ABC, abstractmethod
from typing import Optional, Dict
from logger import setup_logger
from exceptions import StoryGenerationError

logger = setup_logger()


def _build_prompt_common(story_type: str, keywords: Optional[str], num_scenes: int) -> str:
    """构建通用 prompt"""
    base_prompt = f"""请创作一个{story_type}类型的短视频故事。

要求：
1. 故事长度：300-500字
2. 场景数量：{num_scenes}个（每个场景用空行分隔）
3. 情节紧凑，有冲突和反转
4. 适合短视频呈现
5. 语言口语化，接地气
6. 每个场景独立成段，场景之间用空行分隔
"""
    
    if keywords:
        base_prompt += f"\n关键元素：{keywords}\n"
    
    base_prompt += """
请按以下格式输出：

标题：[故事标题]

场景1：
[第一个场景的内容，80-150字]

场景2：
[第二个场景的内容，80-150字]

场景3：
[第三个场景的内容，80-150字]

关键词：[3-5个关键词，逗号分隔]

注意：每个场景要独立完整，场景之间用空行分隔。
"""
    
    return base_prompt


def _parse_story_common(content: str) -> Dict[str, str]:
    """解析 LLM 返回的故事"""
    lines = content.strip().split('\n')
    
    title = ""
    scenes = []
    keywords = ""
    current_scene = []
    
    for line in lines:
        line = line.strip()
        
        if line.startswith("标题：") or line.startswith("标题:"):
            title = line.split("：", 1)[-1].split(":", 1)[-1].strip()
        elif line.startswith("场景") and ("：" in line or ":" in line):
            # 保存上一个场景
            if current_scene:
                scenes.append("\n".join(current_scene))
                current_scene = []
            # 处理同一行的场景内容
            scene_text = line.split("：", 1)[-1].split(":", 1)[-1].strip()
            if scene_text:
                current_scene.append(scene_text)
        elif line.startswith("关键词：") or line.startswith("关键词:"):
            keywords = line.split("：", 1)[-1].split(":", 1)[-1].strip()
        elif line and not line.startswith("注意"):
            # 收集场景内容
            current_scene.append(line)
    
    # 保存最后一个场景
    if current_scene:
        scenes.append("\n".join(current_scene))
    
    # 用双换行符连接场景
    story_content = "\n\n".join(scenes) if scenes else "\n\n".join(current_scene)
    
    return {
        "title": title or "AI生成故事",
        "content": story_content,
        "keywords": keywords or "AI, 故事"
    }


class LLMBase(ABC):
    """大模型基类"""
    
    @abstractmethod
    def generate_story(self, story_type: str, keywords: Optional[str] = None, 
                      num_scenes: int = 3) -> Dict[str, str]:
        """生成故事"""
        pass


class OpenAILLM(LLMBase):
    """OpenAI GPT 实现"""
    
    def __init__(self, api_key: Optional[str] = None, model: Optional[str] = None):
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        self.api_url = "https://api.openai.com/v1/chat/completions"
        self.model = model or "gpt-3.5-turbo"
        
        if not self.api_key:
            logger.warning("未设置 OpenAI API Key")
    
    def generate_story(self, story_type: str, keywords: Optional[str] = None, 
                      num_scenes: int = 3) -> Dict[str, str]:
        """使用 OpenAI 生成故事"""
        if not self.api_key:
            raise StoryGenerationError("OpenAI API Key 未设置")
        
        # 构建 prompt
        prompt = self._build_prompt(story_type, keywords, num_scenes)
        
        try:
            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json"
            }
            
            data = {
                "model": self.model,
                "messages": [
                    {"role": "system", "content": "你是一个专业的短视频故事创作者，擅长创作吸引人的故事。"},
                    {"role": "user", "content": prompt}
                ],
                "temperature": 0.8,
                "max_tokens": 1000
            }
            
            logger.info(f"🤖 使用 OpenAI 生成{story_type}故事...")
            response = requests.post(self.api_url, headers=headers, json=data, timeout=30)
            response.raise_for_status()
            
            result = response.json()
            content = result["choices"][0]["message"]["content"]
            
            # 解析返回的故事
            story = self._parse_story(content)
            logger.info(f"✅ OpenAI 故事生成成功")
            return story
            
        except Exception as e:
            logger.error(f"❌ OpenAI 生成失败: {e}")
            raise StoryGenerationError(f"OpenAI 生成失败: {e}")
    
    def _build_prompt(self, story_type: str, keywords: Optional[str], num_scenes: int) -> str:
        """构建 prompt"""
        return _build_prompt_common(story_type, keywords, num_scenes)
    
    def _parse_story(self, content: str) -> Dict[str, str]:
        """解析 LLM 返回的故事"""
        return _parse_story_common(content)


class DashScopeLLM(LLMBase):
    """阿里云百炼 DashScope 平台实现
    
    支持多种模型：
    - 通义千问系列：qwen-plus, qwen-max, qwen-flash, qwen-turbo
    - DeepSeek系列：deepseek-v3.2, deepseek-v3.1, deepseek-r1
    - Kimi系列：kimi-k2-thinking
    - GLM系列：glm-4.7, glm-4.6, glm-4.5
    """
    
    def __init__(self, api_key: Optional[str] = None, model: Optional[str] = None):
        self.api_key = api_key or os.getenv("DASHSCOPE_API_KEY") or os.getenv("QWEN_API_KEY")
        self.api_url = "https://dashscope.aliyuncs.com/api/v1/services/aigc/text-generation/generation"
        # 默认使用 deepseek-v3.2，也可以通过参数或配置文件指定其他模型
        # 推荐模型: deepseek-v3.2, qwen-plus, qwen-max, qwen-flash
        self.model = model or os.getenv("DASHSCOPE_MODEL") or os.getenv("QWEN_MODEL", "deepseek-v3.2")
        
        if not self.api_key:
            logger.warning("未设置阿里云百炼 API Key")
    
    def generate_story(self, story_type: str, keywords: Optional[str] = None, 
                      num_scenes: int = 3) -> Dict[str, str]:
        """使用阿里云百炼生成故事"""
        if not self.api_key:
            raise StoryGenerationError("阿里云百炼 API Key 未设置")
        
        prompt = self._build_prompt(story_type, keywords, num_scenes)
        
        try:
            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json"
            }
            
            data = {
                "model": self.model,
                "input": {
                    "messages": [
                        {"role": "system", "content": "你是一个专业的短视频故事创作者。"},
                        {"role": "user", "content": prompt}
                    ]
                },
                "parameters": {
                    "temperature": 0.8
                }
            }
            
            logger.info(f"🤖 使用阿里云百炼({self.model})生成{story_type}故事...")
            response = requests.post(self.api_url, headers=headers, json=data, timeout=30)
            response.raise_for_status()
            
            result = response.json()
            content = result["output"]["text"]
            
            story = self._parse_story(content)
            logger.info(f"✅ 阿里云百炼故事生成成功")
            return story
            
        except Exception as e:
            logger.error(f"❌ 阿里云百炼生成失败: {e}")
            raise StoryGenerationError(f"阿里云百炼生成失败: {e}")
    
    def _build_prompt(self, story_type: str, keywords: Optional[str], num_scenes: int) -> str:
        """构建 prompt（与 OpenAI 相同）"""
        return _build_prompt_common(story_type, keywords, num_scenes)
    
    def _parse_story(self, content: str) -> Dict[str, str]:
        """解析故事（与 OpenAI 相同）"""
        return _parse_story_common(content)


class MultiLLMGenerator:
    """多 LLM 自动降级生成器"""
    
    def __init__(self, config: Optional[Dict] = None):
        self.llms = []
        
        # 从配置或环境变量获取 API Key
        if config is None:
            try:
                from config import load_config
                config = load_config("config/config.yaml")
            except Exception as exc:
                logger.warning(f"加载配置失败，将使用空配置: {exc}")
                config = {}
        
        story_config = config.get('story', {})
        llm_service = (story_config.get('llm_service') or 'auto').lower()
        
        # 获取配置的模型名称
        llm_model = story_config.get('llm_model', 'deepseek-v3.2')
        
        # 收集可用 LLM
        dashscope_key = story_config.get('qwen_api_key') or os.getenv("QWEN_API_KEY") or os.getenv("DASHSCOPE_API_KEY")
        openai_key = story_config.get('openai_api_key') or os.getenv("OPENAI_API_KEY")
        openai_model = story_config.get('openai_model', 'gpt-3.5-turbo')

        def add_dashscope():
            if dashscope_key:
                try:
                    dashscope_llm = DashScopeLLM(dashscope_key, llm_model)
                    self.llms.append(("DashScope", dashscope_llm))
                except Exception as exc:
                    logger.warning(f"初始化 DashScope LLM 失败: {exc}")

        def add_openai():
            if openai_key:
                try:
                    openai_llm = OpenAILLM(openai_key, openai_model)
                    self.llms.append(("OpenAI", openai_llm))
                except Exception as exc:
                    logger.warning(f"初始化 OpenAI LLM 失败: {exc}")

        if llm_service in ("qwen", "dashscope", "aliyun"):
            add_dashscope()
        elif llm_service in ("openai",):
            add_openai()
        else:
            # auto / multi / unknown: 先 DashScope 再 OpenAI
            add_dashscope()
            add_openai()
        
        if not self.llms:
            logger.warning("⚠️  未配置任何 LLM API Key，将使用预设模板")
    
    def generate_story(self, story_type: str, keywords: Optional[str] = None, 
                      num_scenes: int = 3) -> Optional[Dict[str, str]]:
        """尝试使用 LLM 生成故事"""
        if not self.llms:
            return None
        
        for llm_name, llm in self.llms:
            try:
                logger.info(f"📡 尝试使用 {llm_name}...")
                story = llm.generate_story(story_type, keywords, num_scenes)
                logger.info(f"✅ {llm_name} 生成成功")
                return story
            except Exception as e:
                logger.warning(f"⚠️  {llm_name} 失败: {e}")
                continue
        
        logger.warning("⚠️  所有 LLM 均失败，将使用预设模板")
        return None


def get_llm_generator() -> MultiLLMGenerator:
    """获取 LLM 生成器实例"""
    return MultiLLMGenerator()
