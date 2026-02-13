"""
TTS 服务接口 - 方便替换不同的 TTS 服务
"""

import asyncio
import os
from abc import ABC, abstractmethod
from config import TTS_SERVICE, TTS_CONFIG
from logger import setup_logger
from exceptions import TTSError, ValidationError
from constants import VOICE_MAPPING

logger = setup_logger()


class TTSBase(ABC):
    """TTS 服务基类"""
    
    @abstractmethod
    def text_to_speech(self, text, output_path, voice=None):
        """文字转语音"""
        pass


class EdgeTTS(TTSBase):
    """Edge TTS 实现"""
    
    def __init__(self):
        try:
            import edge_tts
            self.edge_tts = edge_tts
            self.voices = TTS_CONFIG.get("edge", {}).get("voices", VOICE_MAPPING)
        except ImportError as e:
            logger.error(f"导入 edge_tts 失败: {e}")
            raise TTSError(f"导入 edge_tts 失败: {e}")
    
    async def _generate(self, text, output_path, voice):
        communicate = self.edge_tts.Communicate(text, voice)
        await communicate.save(output_path)
    
    def text_to_speech(self, text, output_path, voice="女声-温柔"):
        if not text or not text.strip():
            raise ValidationError("文本内容不能为空")
        
        if not output_path:
            raise ValidationError("输出路径不能为空")
        
        try:
            os.makedirs(os.path.dirname(output_path), exist_ok=True)
            voice_id = self.voices.get(voice, self.voices["女声-温柔"])
            logger.info(f"开始生成语音: {voice} -> {output_path}")
            asyncio.run(self._generate(text, output_path, voice_id))
            
            if not os.path.exists(output_path):
                raise TTSError("语音文件生成失败")
            
            logger.info(f"✅ 语音生成成功: {output_path}")
            return output_path
        except TTSError:
            raise
        except Exception as e:
            logger.error(f"❌ 语音生成失败: {e}")
            raise TTSError(f"语音生成失败: {e}")


# 工厂函数
def get_tts_service():
    """获取 TTS 服务实例"""
    if TTS_SERVICE == "edge":
        return EdgeTTS()
    else:
        raise TTSError(f"不支持的 TTS 服务: {TTS_SERVICE}")
