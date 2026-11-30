"""
字幕生成服务
"""

import re
import os
from typing import Optional
from logger import setup_logger
from exceptions import SubtitleGenerationError, ValidationError
from constants import SUBTITLE_CHARS_PER_SECOND

logger = setup_logger()


class SubtitleGenerator:
    """字幕生成器"""
    
    def generate(
        self,
        text: str,
        output_path: str,
        audio_duration: Optional[float] = None,
        audio_path: Optional[str] = None,
    ) -> str:
        """
        生成 SRT 字幕
        
        Args:
            text: 文本内容
            output_path: 输出文件路径
            audio_duration: 音频时长（秒），None则自动估算
            audio_path: 音频文件路径（可选，用于自动读取时长）
            
        Returns:
            生成的字幕文件路径
            
        Raises:
            ValidationError: 参数无效
            SubtitleGenerationError: 字幕生成失败
        """
        if not text or not text.strip():
            raise ValidationError("文本内容不能为空")
        
        if not output_path:
            raise ValidationError("输出路径不能为空")
        
        try:
            logger.info("开始生成字幕...")
            
            sentences = re.split(r'[。！？.!?\n]+', text)
            sentences = [s.strip() for s in sentences if s.strip()]
            
            if not sentences:
                raise ValidationError("没有有效的句子可生成字幕")
            
            if audio_duration is None and audio_path and os.path.exists(audio_path):
                try:
                    try:
                        from moviepy import AudioFileClip
                    except ImportError:
                        from moviepy.editor import AudioFileClip
                    audio = AudioFileClip(audio_path)
                    try:
                        audio_duration = audio.duration
                        logger.info(f"从音频读取时长: {audio_duration:.2f} 秒")
                    finally:
                        audio.close()
                except Exception as e:
                    logger.warning(f"⚠️  读取音频时长失败，使用估算值: {e}")

            # 按每句字数比例分配时长，长句显示更久，更贴近真实语音节奏
            if not audio_duration or audio_duration <= 0:
                total_chars = sum(len(s) for s in sentences)
                audio_duration = total_chars / SUBTITLE_CHARS_PER_SECOND
            durations = self.allocate_durations(sentences, audio_duration)

            srt_content = []
            current_time = 0

            for i, (sentence, duration) in enumerate(zip(sentences, durations), 1):
                start_time = current_time
                end_time = current_time + duration

                start = self._format_time(start_time)
                end = self._format_time(end_time)

                srt_content.append(f"{i}")
                srt_content.append(f"{start} --> {end}")
                srt_content.append(sentence)
                srt_content.append("")

                current_time = end_time
            
            os.makedirs(os.path.dirname(output_path), exist_ok=True)
            with open(output_path, 'w', encoding='utf-8') as f:
                f.write("\n".join(srt_content))
            
            if not os.path.exists(output_path):
                raise SubtitleGenerationError("字幕文件生成失败")
            
            logger.info(f"✅ 字幕生成成功: {output_path} ({len(sentences)} 条)")
            return output_path
            
        except (ValidationError, SubtitleGenerationError):
            raise
        except Exception as e:
            logger.error(f"❌ 字幕生成失败: {e}")
            raise SubtitleGenerationError(f"字幕生成失败: {e}")
    
    @staticmethod
    def allocate_durations(sentences: list, total_duration: float) -> list:
        """
        按每句字数比例分配字幕时长。

        Args:
            sentences: 句子列表
            total_duration: 字幕总时长（秒），必须大于 0

        Returns:
            与 sentences 等长的时长列表（秒），累加约等于 total_duration

        Raises:
            ValidationError: total_duration 非正数
        """
        if total_duration <= 0:
            raise ValidationError("总时长必须大于 0")
        weights = [max(len(s), 1) for s in sentences]
        total_weight = sum(weights)
        return [total_duration * (w / total_weight) for w in weights]

    def _format_time(self, seconds: float) -> str:
        """
        格式化时间为 SRT 格式
        
        Args:
            seconds: 秒数
            
        Returns:
            SRT 时间格式字符串 (HH:MM:SS,mmm)
        """
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        millis = int((seconds % 1) * 1000)
        return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"
