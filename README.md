# Daily Briefing Agent

个人日报自动化系统 - 本地运行的微信公众号内容聚合与日报生成工具。

## 功能特点

- 自动抓取指定公众号文章（通过 WeRSS RSS Feed）
- 分类存储到 SQLite 数据库
- 使用 Ollama 本地模型进行文章评分与筛选
- 自动生成摘要
- 输出 HTML 日报
- 邮件发送日报

## 环境要求

- Windows 操作系统
- Python 3.8+
- Ollama（本地模型推理）
- WeRSS 账号和已配置的公众号 RSS Feed

## 项目结构

```
daily_briefing/
├── main.py           # 主入口
├── fetcher.py        # RSS 抓取模块
├── database.py       # 数据库模块
├── selector.py       # 文章评分与筛选
├── summarizer.py     # 摘要生成
├── renderer.py       # HTML 日报渲染
├── mailer.py         # 邮件发送
├── scheduler.py      # 任务调度
├── config.yaml       # 配置文件
├── requirements.txt  # 依赖列表
├── README.md         # 说明文档
├── logs/             # 日志目录
└── data/             # 数据库目录
```

## 安装步骤

### 1. 克隆项目

```bash
cd daily_briefing
```

### 2. 安装 Python 依赖

```bash
pip install -r requirements.txt
```

### 3. 配置 WeRSS

1. 访问 [WeRSS](https://werss.app) 并登录
2. 添加要订阅的公众号
3. 获取各公众号的 RSS Feed URL
4. 将 Feed URL 配置到 `config.yaml`

### 4. 配置 Ollama

```bash
# 安装 Ollama
# 下载地址: https://ollama.ai

# 拉取模型
ollama pull qwen2.5:7b
```

### 5. 配置 config.yaml

编辑 `config.yaml` 文件：

```yaml
accounts:
  politics:
    - name: "时政要闻"
      feed_url: "https://werss.app/feeds/your-politics-feed-url"
      enabled: true
  # ... 其他板块配置

smtp:
  host: "smtp.gmail.com"
  port: 587
  use_tls: true
  sender_email: "your-email@gmail.com"
  sender_password: "your-app-password"
  recipient_email: "recipient@example.com"

ollama:
  host: "http://localhost:11434"
  model: "qwen2.5:7b"
```

## 使用方法

### 抓取文章

```bash
python main.py fetch
```

### 生成日报

```bash
python main.py report
```

## Windows 任务计划

### 每6小时抓取文章

1. 打开「任务计划程序」
2. 创建基本任务
3. 触发器：每日，每6小时
4. 操作：启动程序
5. 程序：`python`
6. 参数：`main.py fetch`

### 每天09:00生成日报

1. 打开「任务计划程序」
2. 创建基本任务
3. 触发器：每日，09:00
4. 操作：启动程序
5. 程序：`python`
6. 参数：`main.py report`

## 工作流程

1. **抓取阶段**（每6小时）
   - 读取 config.yaml 获取 feed\_url
   - 使用 feedparser 解析 RSS
   - 清洗 HTML 内容
   - 保存到 SQLite 数据库
   - 自动去重
2. **日报生成**（每天09:00）
   - 获取前一个自然日的文章
   - 每个板块筛选1-2篇优质文章
   - 使用 Ollama 生成摘要
   - 生成 HTML 日报
   - 发送邮件

## 固定板块

| 板块         | 说明 |
| ---------- | -- |
| politics   | 时政 |
| finance    | 财经 |
| culture    | 文化 |
| technology | 科技 |
| lifestyle  | 生活 |

## 数据库

SQLite 数据库文件：`data/daily_briefing.db`

### 表结构

**accounts 表**

- id: 主键
- account\_name: 公众号名称
- category: 分类
- feed\_url: RSS Feed URL
- enabled: 是否启用

**articles 表**

- id: 主键
- title: 标题
- link: 原文链接（唯一键）
- pub\_time: 发布时间
- account\_name: 公众号名称
- category: 分类
- content: 内容
- score: 评分
- summary: 摘要
- selected: 是否入选日报

## 注意事项

- 请勿使用 RSSHub
- 只解析 RSS XML Feed，不调用 WeRSS API
- 摘要长度控制在 200-300 字python main.py fetchpython main.py fetch

