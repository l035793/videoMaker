"""
视频合成服务
"""

import moviepy
import os
from config import VIDEO_CONFIG
from logger import setup_logger

logger = setup_logger()


class VideoComposer:
    """视频合成器"""
    
    def __init__(self):
        self.config = VIDEO_CONFIG
    
    def compose(self, image_paths, audio_path, output_path, subtitle_path=None):
        """合成视频"""
        if not image_paths:
            raise ValueError("图片列表不能为空")
        
        if not audio_path or not os.path.exists(audio_path):
            raise ValueError(f"音频文件不存在: {audio_path}")
        
        if not output_path:
            raise ValueError("输出路径不能为空")
        
        logger.info("🎬 开始合成视频...")
        
        audio = None
        video = None
        
        try:
            # 加载音频
            audio = moviepy.AudioFileClip(audio_path)
            duration = audio.duration
            logger.info(f"音频时长: {duration:.2f} 秒")
            
            # 处理图片
            if isinstance(image_paths, str):
                image_paths = [image_paths]
            
            # 验证图片文件
            valid_images = [img for img in image_paths if os.path.exists(img)]
            if not valid_images:
                raise ValueError("没有有效的图片文件")
            
            num_images = len(valid_images)
            time_per_image = duration / num_images
            logger.info(f"图片数量: {num_images}, 每张显示: {time_per_image:.2f} 秒")
            
            # 创建图片片段
            clips = []
            for i, img_path in enumerate(valid_images):
                try:
                    clip = moviepy.ImageClip(img_path)
                    clip = clip.with_duration(time_per_image)
                    clip = clip.resized((self.config["width"], self.config["height"]))
                    clips.append(clip)
                except Exception as e:
                    logger.warning(f"⚠️  图片 {img_path} 处理失败: {e}")
            
            if not clips:
                raise RuntimeError("没有成功处理的图片片段")
            
            # 拼接并添加音频
            video = moviepy.concatenate_videoclips(clips, method="compose")
            video = video.with_audio(audio)
            
            # 添加字幕
            if subtitle_path and os.path.exists(subtitle_path):
                logger.info("正在添加字幕...")
                try:
                    from moviepy import TextClip, CompositeVideoClip
                    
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
                except Exception as e:
                    logger.warning(f"⚠️  字幕添加失败，继续生成无字幕视频: {e}")
            
            # 输出视频
            logger.info("正在渲染视频...")
            os.makedirs(os.path.dirname(output_path), exist_ok=True)
            video.write_videofile(
                output_path,
                fps=self.config["fps"],
                codec=self.config["codec"],
                audio_codec=self.config["audio_codec"],
                preset=self.config.get("preset", "medium"),
                threads=self.config.get("threads", 4),
                logger=None
            )
            
            if not os.path.exists(output_path):
                raise RuntimeError("视频文件生成失败")
            
            logger.info(f"✅ 视频生成成功: {output_path}")
            return output_path
            
        except Exception as e:
            logger.error(f"❌ 视频合成失败: {e}")
            raise
        finally:
            if audio:
                audio.close()
            if video:
                video.close()
    
    def _parse_srt(self, srt_path):
        """解析 SRT 字幕文件"""
        try:
            with open(srt_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            subtitles = []
            blocks = content.strip().split('\n\n')
            
            for block in blocks:
                lines = block.split('\n')
                if len(lines) >= 3:
                    time_line = lines[1]
                    text = ' '.join(lines[2:])
                    
                    times = time_line.split(' --> ')
                    start = self._time_to_seconds(times[0])
                    end = self._time_to_seconds(times[1])
                    
                    subtitles.append({
                        'start': start,
                        'duration': end - start,
                        'text': text
                    })
            
            return subtitles
        except Exception as e:
            logger.error(f"字幕解析失败: {e}")
            return []
    
    def _time_to_seconds(self, time_str):
        """将 SRT 时间格式转换为秒"""
        time_str = time_str.replace(',', '.')
        h, m, s = time_str.split(':')
        return int(h) * 3600 + int(m) * 60 + float(s)
