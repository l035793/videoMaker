"""
TTS 服务接口 - 方便替换不同的 TTS 服务
"""

import asyncio
import json
import os
import re
from abc import ABC, abstractmethod
from typing import List, Dict, Optional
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

    def generate_with_timestamps(self, text, output_path, voice=None) -> Optional[str]:
        """
        生成语音并输出逐句时间信息（可选能力）。

        默认实现退化为普通语音生成，不产生时间文件；支持的服务可覆盖此方法。

        Returns:
            时间信息 JSON 文件路径；不支持时返回 None
        """
        self.text_to_speech(text, output_path, voice)
        return None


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

    async def _generate_with_words(self, text, output_path, voice) -> List[Dict]:
        """流式生成语音并收集 WordBoundary 事件。"""
        # edge-tts >= 7 默认 boundary="SentenceBoundary"，不会发 WordBoundary；
        # 显式要求 WordBoundary，同时兼容旧版本（无该参数）。
        kwargs = {}
        try:
            import inspect
            if "boundary" in inspect.signature(self.edge_tts.Communicate.__init__).parameters:
                kwargs["boundary"] = "WordBoundary"
        except (ValueError, TypeError):
            pass
        communicate = self.edge_tts.Communicate(text, voice, **kwargs)
        words: List[Dict] = []
        with open(output_path, "wb") as f:
            async for message in communicate.stream():
                if message["type"] == "audio":
                    f.write(message["data"])
                elif message["type"] in ("WordBoundary", "SentenceBoundary"):
                    words.append({
                        "text": message["text"],
                        # edge-tts 的 offset/duration 单位为 100 纳秒
                        "start": message["offset"] / 10_000_000,
                        "end": (message["offset"] + message["duration"]) / 10_000_000,
                    })
        return words

    @staticmethod
    def _words_to_sentences(text: str, words: List[Dict]) -> List[Dict]:
        """
        将逐词时间戳聚合到与 subtitle 相同的分句规则上。

        Args:
            text: 原始文本
            words: WordBoundary 事件列表，每项含 text/start/end（秒）

        Returns:
            逐句时间列表 [{text, start, end}]；无法对齐时返回空列表
        """
        # 计算每句在原文本中的结束字符位置（与 subtitle 的切分规则一致，跳过标点）
        sentence_ends = []
        pos = 0
        for part in re.split(r'([。！？.!?\n]+)', text):
            if re.fullmatch(r'[。！？.!?\n]+', part):
                pos += len(part)
                continue
            stripped = part.strip()
            if stripped:
                end_char = pos + len(part.rstrip())
                sentence_ends.append((stripped, end_char))
            pos += len(part)

        if not sentence_ends or not words:
            return []

        # 用单一搜索指针把每个 word 在原文中定位，按其结束位置归入句子；
        # 纯标点/空白 word 不参与对齐，避免把句子边界推后。
        result: List[Dict] = []
        word_idx = 0
        search_from = 0
        for sentence_text, end_char in sentence_ends:
            current_start = None
            current_end = None
            while word_idx < len(words):
                word = words[word_idx]
                word_text = word["text"]
                if not word_text.strip(" ，。！？,.!?\n"):
                    # 跳过纯标点，不推进搜索指针
                    word_idx += 1
                    continue
                idx = text.find(word_text, search_from)
                if idx == -1:
                    word_idx += 1
                    continue
                if idx >= end_char:
                    break
                # 仅在真正消费该 word 时推进指针
                search_from = idx + len(word_text)
                if current_start is None:
                    current_start = word["start"]
                current_end = word["end"]
                word_idx += 1
            result.append({
                "text": sentence_text,
                "start": current_start if current_start is not None else 0.0,
                "end": current_end if current_end is not None else 0.0,
            })

        return result

    def generate_with_timestamps(self, text, output_path, voice="女声-温柔") -> Optional[str]:
        """
        生成语音并输出逐句时间信息 sidecar 文件。

        Args:
            text: 文本内容
            output_path: 音频输出路径
            voice: 语音类型

        Returns:
            时间信息 JSON 文件路径；无 WordBoundary 事件时返回 None
        """
        if not text or not text.strip():
            raise ValidationError("文本内容不能为空")
        if not output_path:
            raise ValidationError("输出路径不能为空")

        try:
            os.makedirs(os.path.dirname(output_path), exist_ok=True)
            voice_id = self.voices.get(voice, self.voices["女声-温柔"])
            logger.info(f"开始生成语音（含时间戳）: {voice} -> {output_path}")
            words = asyncio.run(self._generate_with_words(text, output_path, voice_id))

            if not os.path.exists(output_path):
                raise TTSError("语音文件生成失败")

            sentences = self._words_to_sentences(text, words)
            if not sentences or any(item["end"] <= item["start"] for item in sentences):
                logger.warning("⚠️  WordBoundary 时间戳未完全对齐，字幕将使用估算时长")
                logger.info(f"✅ 语音生成成功: {output_path}")
                return None

            timing_path = output_path + ".timing.json"
            with open(timing_path, "w", encoding="utf-8") as f:
                json.dump({"sentences": sentences}, f, ensure_ascii=False, indent=2)
            logger.info(f"✅ 语音生成成功，时间戳已保存: {timing_path} ({len(sentences)} 句)")
            return timing_path
        except TTSError:
            raise
        except Exception as e:
            logger.error(f"❌ 语音生成失败: {e}")
            raise TTSError(f"语音生成失败: {e}")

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
