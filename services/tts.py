"""
TTS 服务接口 - 方便替换不同的 TTS 服务
"""

import asyncio
from abc import ABC, abstractmethod
from config import TTS_SERVICE, TTS_CONFIG


class TTSBase(ABC):
    """TTS 服务基类"""
    
    @abstractmethod
    def text_to_speech(self, text, output_path, voice=None):
        """文字转语音"""
        pass


class EdgeTTS(TTSBase):
    """Edge TTS 实现"""
    
    def __init__(self):
        import edge_tts
        self.edge_tts = edge_tts
        self.voices = TTS_CONFIG["edge"]["voices"]
    
    async def _generate(self, text, output_path, voice):
        communicate = self.edge_tts.Communicate(text, voice)
        await communicate.save(output_path)
    
    def text_to_speech(self, text, output_path, voice="女声-温柔"):
        voice_id = self.voices.get(voice, self.voices["女声-温柔"])
        asyncio.run(self._generate(text, output_path, voice_id))
        print(f"✅ 语音生成成功: {output_path}")
        return output_path


# 工厂函数
def get_tts_service():
    """获取 TTS 服务实例"""
    if TTS_SERVICE == "edge":
        return EdgeTTS()
    else:
        raise ValueError(f"不支持的 TTS 服务: {TTS_SERVICE}")
