# 辩论赛转录处理工具

一个用于处理B站辩论赛视频的自动化工具，支持视频下载、语音转录、说话人分离和文本清洗。

## 功能特性

- 🎥 **视频下载**: 自动下载B站合集视频
- 🎤 **语音转录**: 使用FunASR进行高精度语音识别
- 👥 **说话人分离**: 自动识别和分离不同说话人
- 🧹 **文本清洗**: 使用LLM将转录文本清洗成标准辩论格式
- 📊 **数据筛选**: 支持按时长筛选对话片段
- 🔄 **批量处理**: 支持批量处理多个视频

## 文件结构

```
debate_transcription_tool/
├── process_playlist.py    # 主处理脚本 - 下载和转录
├── clean_transcription.py # 文本清洗脚本
├── config.yaml           # 配置文件
└── README.md             # 说明文档
```

## 安装依赖

```bash
pip install yt-dlp funasr openai pyyaml requests
```

## 配置说明

1. 复制 `config.yaml` 并修改其中的API密钥：
   ```yaml
   api:
     ai:
       api_key: "YOUR_API_KEY_HERE"  # 替换为你的API密钥
   ```

2. 根据你的GPU配置调整设备设置：
   ```yaml
   asr:
     device: "cuda:0"  # 根据你的GPU配置调整
   ```

3. 调整LLM参数：
   ```yaml
   llm:
     temperature: 0.1  # 温度参数
     max_tokens: 8192  # 最大token数
     timeout: 300  # 请求超时时间（秒）
   ```

## 使用方法

### 1. 下载和转录视频

```bash
python process_playlist.py
```

这个脚本会：
- 解析B站合集页面获取视频列表
- 下载每个视频的音频文件
- 使用FunASR进行语音转录和说话人分离
- 按时长筛选对话片段（默认50-300秒）

### 音视频下载选项

在 `config.yaml` 中可以配置下载格式：

```yaml
video:
  download:
    format: "bv*+ba/b"  # 最佳视频+音频（默认）
    # 其他选项：
    # "bestaudio"        # 只下载音频
    # "bestvideo"        # 只下载视频
    # "best"             # 最佳质量（视频+音频）
    # "worst"            # 最低质量
    # "bv*+ba/b"         # 最佳视频+最佳音频
```

**常用格式说明**：
- `bestaudio` - 只下载音频，文件更小，适合转录
- `bestvideo` - 只下载视频，包含画面
- `bv*+ba/b` - 最佳视频+最佳音频，质量最高但文件最大
- `best` - 自动选择最佳格式

### 2. 清洗转录文本

```bash
python clean_transcription.py
```

这个脚本会：
- 读取转录结果文件
- 使用LLM将转录文本清洗成标准八段格式
- 输出清洗后的文本和JSON文件

## 输出格式

### 转录输出
- `merged_speakers.json`: 结构化的说话人分离结果
- `merged_speakers.txt`: 人类可读的转录文本

### 清洗输出
- `*.txt`: 清洗后的标准八段格式文本
- `*.json`: 结构化的清洗结果

## 配置参数

### 说话人筛选阈值
在 `config.yaml` 中可以调整对话筛选的时长阈值：
```yaml
asr:
  speaker_merging:
    min_duration: 50.0  # 最小对话时长（秒）
    max_duration: 300.0  # 最大对话时长（秒）
```

### LLM参数
在 `config.yaml` 中可以调整LLM的参数：
```yaml
llm:
  temperature: 0.1
  max_tokens: 8192
  timeout: 300
```

### 网络请求参数
在 `config.yaml` 中可以调整网络请求参数：
```yaml
network:
  request_timeout: 30  # 网页请求超时（秒）
  video_request_timeout: 10  # 视频标题请求超时（秒）
```

### 语音识别参数
在 `config.yaml` 中可以调整语音识别参数：
```yaml
asr:
  device: "cuda:0"  # GPU设备
  batch_size_s: 300  # 批处理大小（秒）
  hotword: "新国辩"  # 热词
```

### 视频下载参数
在 `config.yaml` 中可以调整视频下载参数：
```yaml
video:
  download:
    format: "bestaudio"  # 下载格式
    output_dir: "./downloads"  # 输出目录
  timeout: 600  # 下载超时时间（秒）
```

**下载格式选项**：
- `bestaudio` - 只下载音频（推荐用于转录）
- `bestvideo` - 只下载视频
- `best` - 最佳质量（自动选择）
- `bv*+ba/b` - 最佳视频+最佳音频

## 注意事项

1. **API密钥**: 请确保在配置文件中设置正确的API密钥
2. **GPU内存**: FunASR需要较大的GPU内存，建议使用8GB以上的GPU
3. **网络连接**: 需要稳定的网络连接来下载视频和调用API
4. **存储空间**: 确保有足够的存储空间保存音频和转录文件

## 系统要求

- Python 3.8+
- CUDA支持的GPU（推荐）
- 至少8GB内存
- 稳定的网络连接

## 许可证

MIT License

## 贡献

欢迎提交Issue和Pull Request来改进这个工具。
