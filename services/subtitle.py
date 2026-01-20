"""
字幕生成服务
"""

import re


class SubtitleGenerator:
    """字幕生成器"""
    
    def generate(self, text, output_path, audio_duration=None):
        """生成 SRT 字幕"""
        sentences = re.split(r'[。！？\n]+', text)
        sentences = [s.strip() for s in sentences if s.strip()]
        
        if audio_duration:
            time_per_sentence = audio_duration / len(sentences)
        else:
            total_chars = sum(len(s) for s in sentences)
            audio_duration = total_chars / 4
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
        
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write("\n".join(srt_content))
        
        print(f"✅ 字幕生成成功: {output_path}")
        return output_path
    
    def _format_time(self, seconds):
        """格式化时间为 SRT 格式"""
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        millis = int((seconds % 1) * 1000)
        return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"
