#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
B站合集视频批量处理脚本
====================
功能：下载合集中的所有视频，每个视频单独处理并保存到独立目录
"""

import os
import sys
import json
import subprocess
import re
import requests
import time
from pathlib import Path
from typing import List, Dict, Any
from datetime import datetime
import yaml

def load_config(config_path: str = "config.yaml") -> Dict[str, Any]:
    """加载配置文件"""
    config_file = Path(config_path)
    if not config_file.exists():
        raise FileNotFoundError(f"配置文件不存在: {config_path}")
    
    with open(config_file, 'r', encoding='utf-8') as f:
        config = yaml.safe_load(f)
    
    return config

def setup_environment_from_config(config: Dict[str, Any]) -> None:
    """根据配置文件设置环境变量"""
    api_config = config.get('api', {})
    
    # 设置通用AI配置
    ai_config = api_config.get('ai', {})
    if ai_config.get('api_key'):
        os.environ['AI_API_KEY'] = ai_config['api_key']
    if ai_config.get('base_url'):
        os.environ['AI_BASE_URL'] = ai_config['base_url']
    if ai_config.get('model_name'):
        os.environ['AI_MODEL_NAME'] = ai_config['model_name']
    
    # 设置Tavily API Key
    if api_config.get('tavily_api_key'):
        os.environ['TAVILY_API_KEY'] = api_config['tavily_api_key']

def get_playlist_videos(playlist_url: str, config: Dict[str, Any]) -> List[Dict[str, str]]:
    """
    通过解析网页HTML获取合集中的所有视频
    
    Args:
        playlist_url: 合集URL
        config: 配置字典
        
    Returns:
        视频信息列表，每个包含title和url
    """
    print(f"🌐 解析合集页面: {playlist_url}")
    
    try:
        # 从配置文件获取请求头
        network_config = config.get('network', {})
        headers_config = network_config.get('headers', {})
        
        headers = {
            'User-Agent': headers_config.get('user_agent', 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'),
            'Referer': headers_config.get('referer', 'https://www.bilibili.com/'),
            'Accept': headers_config.get('accept', 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8'),
            'Accept-Language': headers_config.get('accept_language', 'zh-CN,zh;q=0.9,en;q=0.8'),
            'Accept-Encoding': headers_config.get('accept_encoding', 'gzip, deflate, br'),
            'Connection': headers_config.get('connection', 'keep-alive'),
            'Upgrade-Insecure-Requests': headers_config.get('upgrade_insecure_requests', '1'),
        }
        
        # 从配置文件获取超时时间
        timeout = network_config.get('request_timeout', 30)
        
        # 发送请求获取页面内容
        response = requests.get(playlist_url, headers=headers, timeout=timeout)
        response.raise_for_status()
        
        html_content = response.text
        print(f"✅ 成功获取页面内容，长度: {len(html_content)} 字符")
        
        # 查找所有data-key属性
        # 匹配模式：data-key="BVxxxxxxxxxx"
        pattern = r'data-key="(BV[a-zA-Z0-9]+)"'
        video_ids = re.findall(pattern, html_content)
        
        print(f"🔍 找到 {len(video_ids)} 个视频ID")
        
        if not video_ids:
            print("❌ 未找到任何视频ID")
            return []
        
        # 去重并生成视频信息
        unique_video_ids = list(set(video_ids))
        print(f"📊 去重后共 {len(unique_video_ids)} 个唯一视频ID")
        
        videos = []
        for i, video_id in enumerate(unique_video_ids, 1):
            # 构建视频URL
            video_url = f"https://www.bilibili.com/video/{video_id}?vd_source=f887b960344295d58c371488afcc2338"
            
            # 尝试获取视频标题
            title = f"视频_{i:02d}_{video_id}"
            try:
                title = get_video_title(video_url, headers, config)
            except Exception as e:
                print(f"⚠️ 获取视频 {video_id} 标题失败: {e}")
            
            # 过滤包含"表演"和"哲理"的视频
            if "表演" in title or "哲理" in title:
                print(f"🚫 跳过视频: {title} (包含表演或哲理)")
                continue
            
            videos.append({
                'title': title,
                'url': video_url,
                'video_id': video_id
            })
            
            print(f"  {len(videos):2d}. {title} - {video_id}")
        
        print(f"✅ 过滤后共 {len(videos)} 个视频")
        return videos
        
    except requests.RequestException as e:
        print(f"❌ 请求失败: {e}")
        return []
    except Exception as e:
        print(f"❌ 解析失败: {e}")
        return []

def get_video_title(video_url: str, headers: Dict[str, str], config: Dict[str, Any]) -> str:
    """
    获取单个视频的标题
    """
    try:
        timeout = config.get('network', {}).get('video_request_timeout', 10)
        response = requests.get(video_url, headers=headers, timeout=timeout)
        response.raise_for_status()
        
        html_content = response.text
        
        # 查找标题，通常在<title>标签中
        title_pattern = r'<title>([^<]+)</title>'
        title_match = re.search(title_pattern, html_content)
        
        if title_match:
            title = title_match.group(1).strip()
            # 清理标题，移除B站后缀
            title = re.sub(r'_\s*哔哩哔哩_bilibili.*$', '', title)
            title = re.sub(r'_\s*哔哩哔哩.*$', '', title)
            return title
        
        return f"未知标题_{video_url.split('/')[-1].split('?')[0]}"
        
    except Exception as e:
        return f"获取标题失败_{video_url.split('/')[-1].split('?')[0]}"

def get_playlist_videos_fallback(playlist_url: str) -> List[Dict[str, str]]:
    """
    备用方法：手动指定视频列表
    """
    print("🔄 使用备用方法：手动指定视频列表")
    
    # 手动添加合集中的所有视频URL
    videos = [
        {
            'title': '第十一届新国辩_初赛C组第二场南京大学vs悉尼大学',
            'url': ''
        },
        {
            'title': '第十届新国辩_明星表演赛_放弃坚持更难',
            'url': ''
        }
    ]
    
    print(f"✅ 手动添加 {len(videos)} 个视频")
    return videos

def safe_filename(filename: str) -> str:
    """生成安全的文件名"""
    import re
    # 移除或替换不安全的字符
    filename = re.sub(r'[<>:"/\\|?*]', '_', filename)
    filename = re.sub(r'\s+', '_', filename)  # 空格替换为下划线
    filename = filename.strip('._')  # 移除开头和结尾的点和下划线
    return filename[:100]  # 限制长度

def download_video_audio(video_url: str, output_dir: Path, config: Dict[str, Any]) -> str:
    """
    下载视频并转换为音频
    
    Args:
        video_url: 视频URL
        output_dir: 输出目录
        
    Returns:
        音频文件路径
    """
    print(f"📥 下载视频: {video_url}")
    
    # 确保输出目录存在
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # 检查是否已经存在音频文件
    wav_files = list(output_dir.glob("*.wav"))
    if wav_files:
        latest_wav = max(wav_files, key=lambda x: x.stat().st_mtime)
        print(f"✅ 发现已存在的音频文件: {latest_wav}")
        return str(latest_wav)
    
    try:
        # 从配置文件获取下载参数
        video_config = config.get('video', {})
        download_config = video_config.get('download', {})
        timeout = video_config.get('timeout', 600)
        
        # 使用yt-dlp下载音频
        cmd = [
            "yt-dlp",
            "-f", download_config.get('format', 'bestaudio'),
            "--extract-audio",
            "--audio-format", "wav",
            "--audio-quality", "0",
            "-o", str(output_dir / "%(title)s.%(ext)s"),
            video_url
        ]
        
        print(f"🔧 执行命令: {' '.join(cmd)}")
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        
        if result.returncode == 0:
            print("✅ 视频下载成功")
            
            # 查找生成的音频文件
            wav_files = list(output_dir.glob("*.wav"))
            if wav_files:
                audio_file = str(wav_files[0])
                print(f"🎵 音频文件: {audio_file}")
                return audio_file
            else:
                print("❌ 未找到生成的音频文件")
                return None
        else:
            print(f"❌ 下载失败: {result.stderr}")
            return None
            
    except subprocess.TimeoutExpired:
        print("❌ 下载超时")
        return None
    except Exception as e:
        print(f"❌ 下载出错: {e}")
        return None

def transcribe_audio(audio_file: str, output_dir: Path, config: Dict[str, Any]) -> Dict[str, Any]:
    """
    使用FunASR转录音频
    
    Args:
        audio_file: 音频文件路径
        output_dir: 输出目录
        
    Returns:
        转录结果
    """
    print(f"🎤 开始转录: {audio_file}")
    
    try:
        from funasr import AutoModel
        
        # 从配置文件获取ASR参数
        asr_config = config.get('asr', {})
        device = asr_config.get('device', 'cuda:0')
        batch_size_s = asr_config.get('batch_size_s', 300)
        hotword = asr_config.get('hotword', '新国辩')
        
        # 加载带说话人分离的模型
        model = AutoModel(
            model="paraformer-zh", 
            model_revision="v2.0.4",
            vad_model="fsmn-vad", 
            vad_model_revision="v2.0.4",
            punc_model="ct-punc-c", 
            punc_model_revision="v2.0.4",
            spk_model="cam++", 
            spk_model_revision="v2.0.2",
            device=device,
        )
        
        # 进行转录
        res = model.generate(
            input=audio_file,
            batch_size_s=batch_size_s,
            hotword=hotword
        )
        
        # 保存原始转录结果
        json_path = output_dir / "transcription.json"
        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(res, f, ensure_ascii=False, indent=2)
        
        print(f"✅ 转录完成，结果保存到: {json_path}")
        return res
        
    except Exception as e:
        print(f"❌ 转录失败: {e}")
        import traceback
        traceback.print_exc()
        return None

def merge_consecutive_speakers(sentence_info: List[Dict[str, Any]], min_duration: float = 60.0, max_duration: float = 300.0) -> List[Dict[str, Any]]:
    """
    合并连续的相同说话人，只保留指定时长范围内的对话
    """
    if not sentence_info:
        return []
    
    merged = []
    current_speaker = None
    current_text = ""
    current_start = None
    current_end = None
    
    for sentence in sentence_info:
        speaker = sentence.get('spk', '未知')
        text = sentence.get('text', '').strip()
        start = sentence.get('start', 0)
        end = sentence.get('end', 0)
        
        # 如果是同一个说话人，合并文本
        if speaker == current_speaker:
            current_text += " " + text if current_text else text
            current_end = end
        else:
            # 保存前一个说话人的内容（只保存时长在指定范围内的）
            if current_speaker is not None:
                duration = (current_end - current_start) / 1000 if current_start and current_end else 0
                if min_duration <= duration <= max_duration:
                    merged.append({
                        'speaker': current_speaker,
                        'text': current_text,
                        'start': current_start,
                        'end': current_end,
                        'duration': duration
                    })
            
            # 开始新的说话人
            current_speaker = speaker
            current_text = text
            current_start = start
            current_end = end
    
    # 添加最后一个说话人的内容
    if current_speaker is not None:
        duration = (current_end - current_start) / 1000 if current_start and current_end else 0
        if min_duration <= duration <= max_duration:
            merged.append({
                'speaker': current_speaker,
                'text': current_text,
                'start': current_start,
                'end': current_end,
                'duration': duration
            })
    
    return merged

def process_speaker_merging(transcription_result: Dict[str, Any], output_dir: Path, config: Dict[str, Any]) -> None:
    """
    处理说话人合并
    """
    print("🎯 开始说话人合并处理...")
    
    if not transcription_result or not isinstance(transcription_result, list) or len(transcription_result) == 0:
        print("❌ 转录结果为空")
        return
    
    result = transcription_result[0]
    sentence_info = result.get('sentence_info', [])
    
    print(f"📊 原始句子数量: {len(sentence_info)}")
    
    # 从配置文件获取说话人合并参数
    asr_config = config.get('asr', {})
    speaker_config = asr_config.get('speaker_merging', {})
    min_duration = speaker_config.get('min_duration', 50.0)
    max_duration = speaker_config.get('max_duration', 300.0)
    
    # 合并连续说话人，只保留指定时长范围的对话
    merged_speakers = merge_consecutive_speakers(sentence_info, min_duration=min_duration, max_duration=max_duration)
    
    print(f"📊 合并后对话数量: {len(merged_speakers)}")
    
    # 统计说话人信息
    speaker_stats = {}
    for conv in merged_speakers:
        speaker = conv['speaker']
        if speaker not in speaker_stats:
            speaker_stats[speaker] = {'count': 0, 'total_duration': 0}
        speaker_stats[speaker]['count'] += 1
        speaker_stats[speaker]['total_duration'] += conv['duration']
    
    print("📈 说话人统计:")
    for speaker, stats in speaker_stats.items():
        print(f"  {speaker}: {stats['count']} 次发言, 总时长 {stats['total_duration']:.1f}秒")
    
    # 准备输出数据
    output_data = {
        'metadata': {
            'total_sentences': len(sentence_info),
            'merged_conversations': len(merged_speakers),
            'processing_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        },
        'conversations': merged_speakers
    }
    
    # 保存JSON文件
    json_output = output_dir / "merged_speakers.json"
    print(f"💾 保存JSON文件: {json_output}")
    with open(json_output, 'w', encoding='utf-8') as f:
        json.dump(output_data, f, ensure_ascii=False, indent=2)
    
    # 保存TXT文件
    txt_output = output_dir / "merged_speakers.txt"
    print(f"💾 保存TXT文件: {txt_output}")
    with open(txt_output, 'w', encoding='utf-8') as f:
        f.write(f"说话人合并结果 - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write("=" * 50 + "\n\n")
        
        for i, conv in enumerate(merged_speakers, 1):
            f.write(f"对话 {i} - 说话人: {conv['speaker']}\n")
            f.write(f"时长: {conv['duration']:.1f}秒\n")
            f.write(f"时间: {conv['start']/1000:.1f}s - {conv['end']/1000:.1f}s\n")
            f.write(f"内容: {conv['text']}\n")
            f.write("-" * 30 + "\n\n")
    
    print("✅ 处理完成!")


def download_all_audios(videos: List[Dict[str, str]], base_output_dir: Path, config: Dict[str, Any]) -> List[Dict[str, str]]:
    """
    第一阶段：下载所有视频的音频
    """
    print("📥 第一阶段：下载所有音频文件\n")
    
    downloaded_videos = []
    success_count = 0
    
    for i, video_info in enumerate(videos, 1):
        title = video_info['title']
        url = video_info['url']
        
        print(f"📥 下载音频 {i}/{len(videos)}: {title}")
        
        # 创建视频专用目录
        safe_title = safe_filename(title)
        video_id = video_info.get('video_id', f'video_{i:02d}')
        video_dir = base_output_dir / f"{video_id}_{safe_title}"
        video_dir.mkdir(parents=True, exist_ok=True)
        
        # 下载音频
        audio_file = download_video_audio(url, video_dir, config)
        if audio_file:
            downloaded_videos.append({
                **video_info,
                'audio_file': audio_file,
                'video_dir': str(video_dir)
            })
            success_count += 1
            print(f"✅ 音频 {i} 下载成功")
        else:
            print(f"❌ 音频 {i} 下载失败")
        
        print(f"📈 下载进度: {i}/{len(videos)} (成功: {success_count})")
        
        # 添加延迟，避免请求过于频繁
        if i < len(videos):
            delay = config.get('misc', {}).get('download_delay', 3)
            print(f"⏳ 等待{delay}秒...")
            time.sleep(delay)
        
        print()
    
    print(f"📥 下载阶段完成! 成功下载 {success_count}/{len(videos)} 个音频")
    return downloaded_videos

def transcribe_all_audios(downloaded_videos: List[Dict[str, str]], config: Dict[str, Any]) -> None:
    """
    第二阶段：转录所有音频
    """
    print("🎤 第二阶段：转录所有音频文件\n")
    
    success_count = 0
    
    for i, video_info in enumerate(downloaded_videos, 1):
        title = video_info['title']
        audio_file = video_info['audio_file']
        video_dir = Path(video_info['video_dir'])
        
        print(f"🎤 转录音频 {i}/{len(downloaded_videos)}: {title}")
        
        try:
            # 转录音频
            transcription_result = transcribe_audio(audio_file, video_dir, config)
            if transcription_result:
                # 处理说话人合并
                process_speaker_merging(transcription_result, video_dir, config)
                success_count += 1
                print(f"✅ 音频 {i} 转录成功")
            else:
                print(f"❌ 音频 {i} 转录失败")
        except Exception as e:
            print(f"❌ 转录音频 {i} 时出错: {e}")
            import traceback
            traceback.print_exc()
        
        print(f"📈 转录进度: {i}/{len(downloaded_videos)} (成功: {success_count})\n")
    
    print(f"🎤 转录阶段完成! 成功转录 {success_count}/{len(downloaded_videos)} 个音频")

def main():
    """主函数"""
    print("🚀 开始批量处理B站合集视频\n")
    
    # 加载配置
    try:
        config = load_config()
        setup_environment_from_config(config)
        print("✅ 配置文件加载成功")
    except Exception as e:
        print(f"❌ 配置加载失败: {e}")
        return
    
    # 合集URL
    playlist_url = "https://www.bilibili.com/video/BV15M411t7zS/?vd_source=f887b960344295d58c371488afcc2338"
    
    # 获取合集视频列表
    videos = get_playlist_videos(playlist_url, config)
    if not videos:
        print("❌ 无法获取合集视频列表")
        return
    
    # 设置输出目录
    output_config = config.get('output', {})
    root_dir = output_config.get('root_dir', './outputs')
    playlist_dir = output_config.get('playlist_dir', 'playlist')
    base_output_dir = Path(root_dir) / playlist_dir
    base_output_dir.mkdir(parents=True, exist_ok=True)
    
    print(f"📁 基础输出目录: {base_output_dir}")
    print(f"📊 共需处理 {len(videos)} 个视频\n")
    
    # 第一阶段：下载所有音频
    downloaded_videos = download_all_audios(videos, base_output_dir, config)
    
    if not downloaded_videos:
        print("❌ 没有成功下载任何音频文件")
        return
    
    # 第二阶段：转录所有音频
    transcribe_all_audios(downloaded_videos, config)
    
    print(f"\n🎉 批量处理完成!")
    print(f"📊 总计: {len(videos)} 个视频")
    print(f"✅ 下载成功: {len(downloaded_videos)} 个")
    print(f"📁 输出目录: {base_output_dir}")

if __name__ == "__main__":
    main()
