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
            ValueError: 参数无效
            RuntimeError: 字幕生成失败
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

            if audio_duration and audio_duration > 0:
                time_per_sentence = audio_duration / len(sentences)
            else:
                total_chars = sum(len(s) for s in sentences)
                audio_duration = total_chars / SUBTITLE_CHARS_PER_SECOND
                time_per_sentence = audio_duration / len(sentences)
            
            srt_content = []
            current_time = 0
            
            for i, sentence in enumerate(sentences, 1):
                start_time = current_time
                end_time = current_time + time_per_sentence
                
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
