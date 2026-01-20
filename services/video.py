"""
视频合成服务
"""

import moviepy
import os
from config import VIDEO_CONFIG


class VideoComposer:
    """视频合成器"""
    
    def __init__(self):
        self.config = VIDEO_CONFIG
    
    def compose(self, image_paths, audio_path, output_path, subtitle_path=None):
        """合成视频"""
        print("\n🎬 开始合成视频...")
        
        # 加载音频
        audio = moviepy.AudioFileClip(audio_path)
        duration = audio.duration
        print(f"音频时长: {duration:.2f} 秒")
        
        # 处理图片
        if isinstance(image_paths, str):
            image_paths = [image_paths]
        
        num_images = len(image_paths)
        time_per_image = duration / num_images
        print(f"图片数量: {num_images}, 每张显示: {time_per_image:.2f} 秒")
        
        # 创建图片片段
        clips = []
        for i, img_path in enumerate(image_paths):
            clip = moviepy.ImageClip(img_path)
            clip = clip.with_duration(time_per_image)
            clip = clip.resized((self.config["width"], self.config["height"]))
            clips.append(clip)
        
        # 拼接并添加音频
        video = moviepy.concatenate_videoclips(clips, method="compose")
        video = video.with_audio(audio)
        
        # 添加字幕
        if subtitle_path and os.path.exists(subtitle_path):
            print("正在添加字幕...")
            from moviepy import TextClip, CompositeVideoClip
            
            # 解析 SRT 字幕
            subtitles = self._parse_srt(subtitle_path)
            subtitle_clips = []
            
            for sub in subtitles:
                txt_clip = TextClip(
                    text=sub['text'],
                    font='Arial',
                    font_size=48,
                    color='white',
                    stroke_color='black',
                    stroke_width=2,
                    method='caption',
                    size=(self.config["width"] - 100, None)
                )
                txt_clip = txt_clip.with_position(('center', 'bottom')).with_start(sub['start']).with_duration(sub['duration'])
                subtitle_clips.append(txt_clip)
            
            video = CompositeVideoClip([video] + subtitle_clips)
        
        # 输出视频
        print("正在渲染视频...")
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        video.write_videofile(
            output_path,
            fps=self.config["fps"],
            codec=self.config["codec"],
            audio_codec=self.config["audio_codec"],
            preset='medium'
        )
        
        audio.close()
        video.close()
        
        print(f"✅ 视频生成成功: {output_path}")
        return output_path
    
    def _parse_srt(self, srt_path):
        """解析 SRT 字幕文件"""
        with open(srt_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        subtitles = []
        blocks = content.strip().split('\n\n')
        
        for block in blocks:
            lines = block.split('\n')
            if len(lines) >= 3:
                time_line = lines[1]
                text = ' '.join(lines[2:])
                
                # 解析时间
                times = time_line.split(' --> ')
                start = self._time_to_seconds(times[0])
                end = self._time_to_seconds(times[1])
                
                subtitles.append({
                    'start': start,
                    'duration': end - start,
                    'text': text
                })
        
        return subtitles
    
    def _time_to_seconds(self, time_str):
        """将 SRT 时间格式转换为秒"""
        time_str = time_str.replace(',', '.')
        h, m, s = time_str.split(':')
        return int(h) * 3600 + int(m) * 60 + float(s)
