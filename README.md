# AI Timeline Data Fetcher

AI Timeline 数据抓取项目 - 基础框架 + arXiv API 集成

## 项目结构

```
ai-timeline-new/
├── config/                 # 配置文件
│   ├── __init__.py
│   └── settings.py         # 全局配置
├── src/
│   ├── __init__.py
│   ├── fetcher/            # 数据抓取模块
│   │   ├── __init__.py
│   │   ├── base.py         # 基础抓取类
│   │   ├── arxiv.py        # arXiv API 抓取器
│   │   └── rss_fetcher.py  # RSS 抓取器
│   ├── storage/            # 数据存储模块
│   │   ├── __init__.py
│   │   └── models.py       # SQLAlchemy 数据模型
│   ├── scheduler/          # 定时任务模块
│   │   └── __init__.py
│   ├── parser/             # 数据解析模块
│   │   └── __init__.py
│   └── utils/              # 工具模块
│       ├── __init__.py
│       └── logger.py       # 日志配置
├── data/                   # 数据库文件目录
├── logs/                   # 日志文件目录
├── requirements.txt        # 依赖列表
├── .env.example           # 环境变量示例
└── main.py                # 主程序入口
```

## 快速开始

### 1. 安装依赖

```bash
cd /root/.openclaw/workspace/projects/ai-timeline-new
pip install -r requirements.txt
```

### 2. 配置环境变量

```bash
cp .env.example .env
# 编辑 .env 文件（可选，使用默认配置即可运行）
```

### 3. 初始化数据库

```bash
python main.py --setup
```

### 4. 运行数据抓取

```bash
# 抓取 arXiv 论文（最近1天）
python main.py --arxiv

# 抓取 arXiv 论文（最近7天，最多100条）
python main.py --arxiv --days 7 --max-results 100

# 抓取所有 RSS 源
python main.py --rss

# 抓取特定 RSS 源
python main.py --rss --source openai

# 抓取所有数据源
python main.py --all

# 查看数据库统计
python main.py --stats
```

## 数据源

### 已实现

| 数据源 | 类型 | 状态 |
|-------|------|------|
| arXiv (cs.AI, cs.CL, cs.CV, cs.LG) | 官方 API | ✅ 可用 |
| OpenAI Blog | RSS | ✅ 可用 |
| Anthropic Blog | RSS | ✅ 可用 |
| Hugging Face Blog | RSS | ✅ 可用 |
| Google AI Blog | RSS | ✅ 可用 |

### 待扩展

- Reddit r/artificial (官方 API)
- MIT Technology Review (爬虫)
- TechCrunch AI (爬虫)

## 安全合规特性

✅ **API 优先**: 优先使用官方 API，零反爬风险  
✅ **礼貌爬取**: 请求间隔 3-5 秒，遵守 robots.txt  
✅ **User-Agent**: 包含联系方式，便于被联系  
✅ **错误处理**: 完善的重试机制和错误日志  
✅ **去重机制**: 基于 URL 自动去重  

## 数据模型

### source_events
存储原始抓取数据

### processed_events
存储已分类和评分的加工数据

### published_events
存储已审核通过的发布数据

## 配置说明

编辑 `config/settings.py` 或 `.env` 文件：

```python
# 数据库
DATABASE_URL=sqlite:///data/ai_timeline.db

# 爬取设置
DEFAULT_DELAY_SECONDS=5        # 请求间隔
DEFAULT_RETRY_TIMES=3          # 重试次数
ARXIV_MAX_RESULTS=50          # arXiv 最大结果数

# 定时任务
SCHEDULE_TIME=08:00           # 每日抓取时间
```

## 开发计划

- [x] 基础框架搭建
- [x] arXiv API 集成
- [x] RSS 抓取器
- [x] 数据模型设计
- [ ] 自动分类模块（大模型）
- [ ] 质量评分模块
- [ ] 定时任务调度
- [ ] 数据处理流程
- [ ] 管理后台

## 技术栈

- Python 3.8+
- SQLAlchemy (ORM)
- Requests (HTTP)
- feedparser (RSS)
- loguru (日志)
- schedule (定时任务)

## License

MIT