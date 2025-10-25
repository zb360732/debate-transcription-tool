#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
转录文件清洗脚本
================
使用LLM将转录文件清洗成标准八段格式
"""

import os
import json
import re
from pathlib import Path
from typing import Dict, List, Any
import yaml
from openai import OpenAI

def load_config(config_path: str = "config.yaml") -> Dict[str, Any]:
    """加载配置文件"""
    config_file = Path(config_path)
    if not config_file.exists():
        raise FileNotFoundError(f"配置文件不存在: {config_path}")
    
    with open(config_file, 'r', encoding='utf-8') as f:
        return yaml.safe_load(f)

def setup_environment_from_config(config: Dict[str, Any]) -> None:
    """从配置文件设置环境变量"""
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

def get_llm_client(config: Dict[str, Any]) -> OpenAI:
    """获取LLM客户端"""
    api_config = config.get('api', {})
    ai_config = api_config.get('ai', {})
    
    # 获取AI配置
    api_key = ai_config.get('api_key') or os.environ.get('AI_API_KEY')
    base_url = ai_config.get('base_url') or os.environ.get('AI_BASE_URL')
    
    if not api_key:
        raise ValueError("未设置AI API密钥")
    
    if base_url:
        print(f"🤖 使用AI API: {base_url}")
        return OpenAI(
            api_key=api_key,
            base_url=base_url
        )
    else:
        print("🤖 使用默认OpenAI API")
        return OpenAI(api_key=api_key)

def extract_json_from_text(text: str) -> str:
    """
    从文本中提取JSON内容，使用括号匹配方法
    
    Args:
        text: 原始文本
        
    Returns:
        提取的JSON字符串
    """
    # 查找第一个左括号
    start_idx = text.find('{')
    if start_idx == -1:
        return ""
    
    # 从第一个左括号开始，使用括号匹配找到对应的右括号
    bracket_count = 0
    end_idx = start_idx
    
    for i in range(start_idx, len(text)):
        if text[i] == '{':
            bracket_count += 1
        elif text[i] == '}':
            bracket_count -= 1
            if bracket_count == 0:
                end_idx = i
                break
    
    if bracket_count == 0:
        return text[start_idx:end_idx+1]
    
    return ""

def validate_json_structure(data: Dict[str, Any]) -> bool:
    """
    验证JSON结构是否符合要求
    
    Args:
        data: 解析后的JSON数据
        
    Returns:
        是否符合结构要求
    """
    required_fields = [
        "辩题", "正方一辩立论", "反方一辩立论", 
        "正方二辩陈词", "反方二辩陈词",
        "反方三辩小结", "正方三辩小结",
        "正方四辩结辩", "反方四辩结辩"
    ]
    
    # 检查必需字段
    for field in required_fields:
        if field not in data:
            print(f"❌ 缺少必需字段: {field}")
            return False
    
    # 检查字段值不为空
    for field in required_fields:
        if not data[field] or data[field].strip() == "":
            print(f"❌ 字段为空: {field}")
            return False
    
    return True

def clean_transcription_with_llm(client: OpenAI, transcription_text: str, filename: str, model: str = "deepseek-chat", model_config: Dict[str, Any] = None) -> Dict[str, Any]:
    """
    使用LLM清洗转录文本
    
    Args:
        client: LLM客户端
        transcription_text: 转录文本
        filename: 文件名
        model: 模型名称
        model_config: 模型配置参数
        
    Returns:
        清洗后的结构化数据
    """
    
    prompt = f"""
你是一个专业的辩论赛转录文本清洗专家。请将以下转录文本清洗成标准的八段格式。

转录文件：{filename}
转录内容：
{transcription_text}

请按照以下格式输出JSON，严格遵循八段结构：

{{
    "辩题": "辩题内容",
    "正方一辩立论": "正方一辩立论内容",
    "正方一辩得分": "",
    "反方一辩立论": "反方一辩立论内容", 
    "反方一辩得分": "",
    "正方二辩陈词": "正方二辩陈词内容",
    "正方二辩得分": "",
    "反方二辩陈词": "反方二辩陈词内容",
    "反方二辩得分": "",
    "反方三辩小结": "反方三辩小结内容",
    "反方三辩得分": "",
    "正方三辩小结": "正方三辩小结内容",
    "正方三辩得分": "",
    "正方四辩结辩": "正方四辩结辩内容",
    "正方四辩得分": "",
    "反方四辩结辩": "反方四辩结辩内容",
    "反方四辩得分": ""
}}

要求：
1. 严格按照八段格式输出（注意正方四辩结辩和反方四辩结辩的顺序是随机的）
2. 所有文字内容禁止使用markdown格式
3. 得分部分暂时留空
4. 确保内容完整性和逻辑性
5. 如果某些段落缺失，用"内容缺失"标记
6. 保持原始内容的准确性，不要添加或删除重要信息
7. 直接输出json格式，不要有任何其他内容
"""

    # 获取模型参数，使用配置文件中的值或默认值
    if model_config is None:
        model_config = {}
    
    temperature = model_config.get('llm_temperature', 0.1)
    max_tokens = model_config.get('max_tokens', 8192)
    top_p = model_config.get('top_p', 1.0)
    frequency_penalty = model_config.get('frequency_penalty', 0.0)
    presence_penalty = model_config.get('presence_penalty', 0.0)
    timeout = model_config.get('timeout', 60)
    
    try:
        response = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": "你是一个专业的辩论赛转录文本清洗专家，擅长将转录文本整理成标准格式。"},
                {"role": "user", "content": prompt}
            ],
            temperature=temperature,
            max_tokens=max_tokens,
            top_p=top_p,
            frequency_penalty=frequency_penalty,
            presence_penalty=presence_penalty,
            timeout=timeout
        )
        
        result_text = response.choices[0].message.content.strip()
        
        # 尝试解析JSON
        try:
            # 清理返回内容，提取JSON部分
            cleaned_text = extract_json_from_text(result_text)
            
            if not cleaned_text:
                print(f"❌ 无法从返回内容中提取JSON")
                print(f"原始返回内容: {result_text}")
                return None
            
            # 解析JSON
            result_data = json.loads(cleaned_text)
            
            # 验证JSON结构
            if not validate_json_structure(result_data):
                print(f"❌ JSON结构验证失败")
                return None
            
            return result_data
            
        except json.JSONDecodeError as e:
            print(f"❌ JSON解析失败: {e}")
            print(f"清理后的内容: {cleaned_text[:500]}...")
            return None
            
    except Exception as e:
        print(f"❌ LLM调用失败: {e}")
        return None

def check_file_has_missing_content(file_path: Path) -> bool:
    """
    检查文件是否包含"内容缺失"
    
    Args:
        file_path: 文件路径
        
    Returns:
        是否包含"内容缺失"
    """
    if not file_path.exists():
        return True  # 文件不存在，需要处理
    
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
            return "内容缺失" in content
    except Exception as e:
        print(f"⚠️ 读取文件失败 {file_path}: {e}")
        return True  # 读取失败，重新处理

def format_cleaned_text(cleaned_data: Dict[str, Any]) -> str:
    """
    将清洗后的数据格式化为标准八段格式
    
    Args:
        cleaned_data: 清洗后的数据
        
    Returns:
        格式化后的文本
    """
    if not cleaned_data:
        return "清洗失败"
    
    # 构建八段格式文本
    sections = [
        ("", cleaned_data.get("辩题", "辩题缺失")),
        ("正方一辩立论：", cleaned_data.get("正方一辩立论", "内容缺失")),
        ("", cleaned_data.get("正方一辩得分", "")),
        ("反方一辩立论：", cleaned_data.get("反方一辩立论", "内容缺失")),
        ("", cleaned_data.get("反方一辩得分", "")),
        ("正方二辩陈词：", cleaned_data.get("正方二辩陈词", "内容缺失")),
        ("", cleaned_data.get("正方二辩得分", "")),
        ("反方二辩陈词：", cleaned_data.get("反方二辩陈词", "内容缺失")),
        ("", cleaned_data.get("反方二辩得分", "")),
        ("反方三辩小结：", cleaned_data.get("反方三辩小结", "内容缺失")),
        ("", cleaned_data.get("反方三辩得分", "")),
        ("正方三辩小结：", cleaned_data.get("正方三辩小结", "内容缺失")),
        ("", cleaned_data.get("正方三辩得分", "")),
        ("正方四辩结辩：", cleaned_data.get("正方四辩结辩", "内容缺失")),
        ("", cleaned_data.get("正方四辩得分", "")),
        ("反方四辩结辩：", cleaned_data.get("反方四辩结辩", "内容缺失")),
        ("", cleaned_data.get("反方四辩得分", ""))
    ]
    
    formatted_lines = []
    for label, content in sections:
        if label:  # 有标签的行
            formatted_lines.append(f"{label}{content}")
        else:  # 无标签的行（辩题和得分）
            if content.strip():
                formatted_lines.append(content)
    
    return "\n".join(formatted_lines)

def process_transcription_file(input_file: Path, output_dir: Path, client: OpenAI, model: str, model_config: Dict[str, Any] = None) -> bool:
    """
    处理单个转录文件
    
    Args:
        input_file: 输入文件路径
        output_dir: 输出目录
        client: LLM客户端
        model: 模型名称
        model_config: 模型配置参数
        
    Returns:
        是否处理成功
    """
    print(f"📝 处理文件: {input_file.name}")
    
    # 生成输出文件名（基于目录名，去掉前面的ID）
    video_dir_name = input_file.parent.name
    # 去掉前面的BV开头的ID部分
    if '_' in video_dir_name:
        # 找到第一个下划线，去掉前面的ID部分
        name_parts = video_dir_name.split('_', 1)
        if len(name_parts) > 1:
            clean_name = name_parts[1]  # 取第一个下划线后的部分
        else:
            clean_name = video_dir_name
    else:
        clean_name = video_dir_name
    
    # 检查输出文件是否已存在且不包含"内容缺失"
    output_file = output_dir / f"{clean_name}.txt"
    json_file = output_dir / f"{clean_name}.json"
    
    if output_file.exists() and json_file.exists():
        if not check_file_has_missing_content(output_file):
            print(f"⏭️ 跳过文件: {input_file.name} (输出文件已存在且无内容缺失)")
            return True
        else:
            print(f"🔄 重新处理文件: {input_file.name} (输出文件存在但包含内容缺失)")
    
    try:
        # 读取转录文件
        with open(input_file, 'r', encoding='utf-8') as f:
            transcription_text = f.read()
        
        if not transcription_text.strip():
            print(f"⚠️ 文件为空: {input_file.name}")
            return False
        
        # 使用LLM清洗
        print(f"🤖 使用LLM清洗文本...")
        cleaned_data = clean_transcription_with_llm(client, transcription_text, input_file.name, model, model_config)
        
        if not cleaned_data:
            print(f"❌ LLM清洗失败: {input_file.name}")
            return False
        
        # 格式化输出
        formatted_text = format_cleaned_text(cleaned_data)
        
        # 保存清洗后的文件
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(formatted_text)
        
        # 保存JSON格式
        with open(json_file, 'w', encoding='utf-8') as f:
            json.dump(cleaned_data, f, ensure_ascii=False, indent=2)
        
        print(f"✅ 处理完成: {input_file.name}")
        print(f"📄 输出文件: {output_file}")
        print(f"📄 JSON文件: {json_file}")
        return True
        
    except Exception as e:
        print(f"❌ 处理文件失败 {input_file.name}: {e}")
        return False

def main():
    """主函数"""
    print("🧹 开始清洗转录文件\n")
    
    # 加载配置
    try:
        config = load_config()
        setup_environment_from_config(config)
        print("✅ 配置文件加载成功")
    except Exception as e:
        print(f"❌ 配置加载失败: {e}")
        return
    
    # 设置路径
    output_config = config.get('output', {})
    root_dir = output_config.get('root_dir', './outputs')
    playlist_dir = output_config.get('playlist_dir', 'playlist')
    cleaned_dir = output_config.get('cleaned_dir', 'cleaned_transcriptions')
    
    input_dir = Path(root_dir) / playlist_dir
    output_dir = Path(root_dir) / cleaned_dir
    output_dir.mkdir(parents=True, exist_ok=True)
    
    print(f"📁 输入目录: {input_dir}")
    print(f"📁 输出目录: {output_dir}")
    
    # 获取LLM客户端和模型配置
    try:
        api_config = config.get('api', {})
        ai_config = api_config.get('ai', {})
        llm_config = config.get('llm', {})
        model = ai_config.get('model_name') or os.environ.get('AI_MODEL_NAME') or 'deepseek-chat'
        client = get_llm_client(config)
        print(f"🤖 使用模型: {model}")
        print(f"🔧 模型参数: temperature={llm_config.get('temperature', 0.1)}, max_tokens={llm_config.get('max_tokens', 8192)}")
    except Exception as e:
        print(f"❌ LLM客户端初始化失败: {e}")
        return
    
    # 查找所有转录文件
    transcription_files = []
    for video_dir in input_dir.iterdir():
        if video_dir.is_dir():
            # 查找merged_speakers.txt文件
            txt_file = video_dir / "merged_speakers.txt"
            if txt_file.exists():
                transcription_files.append(txt_file)
    
    if not transcription_files:
        print("❌ 未找到任何转录文件")
        return
    
    print(f"📊 找到 {len(transcription_files)} 个转录文件\n")
    
    # 处理每个文件
    success_count = 0
    for i, txt_file in enumerate(transcription_files, 1):
        print(f"{'='*60}")
        print(f"📝 处理文件 {i}/{len(transcription_files)}")
        
        try:
            if process_transcription_file(txt_file, output_dir, client, model, llm_config):
                success_count += 1
        except Exception as e:
            print(f"❌ 处理文件 {i} 时出错: {e}")
            import traceback
            traceback.print_exc()
        
        print(f"📈 进度: {i}/{len(transcription_files)} (成功: {success_count})")
        print()
    
    print(f"{'='*60}")
    print(f"🎉 清洗完成!")
    print(f"📊 总计: {len(transcription_files)} 个文件")
    print(f"✅ 成功: {success_count} 个")
    print(f"❌ 失败: {len(transcription_files) - success_count} 个")
    print(f"📁 输出目录: {output_dir}")

if __name__ == "__main__":
    main()
