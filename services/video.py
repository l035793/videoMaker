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
    
    def compose(self, image_paths, audio_path, output_path):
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
