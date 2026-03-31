# 知乎热榜爬虫 + EPUB 生成器

自动化抓取知乎热榜、高赞回答，生成Kindle可阅读的EPUB格式，并支持邮件推送。

## 功能特性

- ✅ 抓取知乎热榜前N名（默认10）
- ✅ 每个问题抓取前M个高赞回答（默认3）
- ✅ 下载图片并嵌入EPUB
- ✅ 生成带目录的EPUB，支持Kindle/阅读APP
- ✅ 可选邮件推送到Kindle邮箱
- ✅ 支持本地缓存，避免重复请求
- ✅ 命令行参数控制，方便自动化

## 安装依赖

```bash
pip install requests ebooklib
```

## 快速使用

### 基本命令
```bash
python main.py
```

### 常用场景
```bash
# 1. 使用缓存，不发送邮件（推荐定时任务）
python main.py --use-cache --no-send-email

# 2. 强制重新抓取，抓取前5个热榜，每个问题2个回答
python main.py --no-cache --hot-limit=5 --answer-limit=2 --no-send-email

# 3. 启用评论抓取（需API可用）
python main.py --enable-comments --no-send-email

# 4. 生成EPUB并发送邮件（需先配置config.json）
python main.py --use-cache --send-email
```

## 命令行参数详解

| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `--use-cache` | flag | True | 使用本地缓存 |
| `--no-cache` | flag | False | 忽略缓存，强制重新抓取 |
| `--hot-limit N` | int | 10 | 热榜条数 |
| `--answer-limit N` | int | 3 | 每个问题取前N个高赞回答 |
| `--comment-limit N` | int | 3 | 每个回答取前N个高赞评论 |
| `--enable-comments` | flag | False | 启用评论抓取（API可能失效） |
| `--send-email` | flag | True | 配置存在时发送邮件 |
| `--no-send-email` | flag | False | 禁用邮件发送 |
| `--quiet` | flag | False | 静默模式，减少输出 |

## 配置说明

### 邮件配置（可选）
1. 复制 `config_example.json` 为 `config.json`
2. 填写发件人邮箱、SMTP信息、Kindle邮箱

**QQ邮箱示例：**
```json
{
  "sender_email": "your_email@qq.com",
  "smtp_server": "smtp.qq.com",
  "smtp_port": 465,
  "sender_password": "your_authorization_code",
  "kindle_email": "your_kindle@kindle.com",
  "use_ssl": true
}
```

**Gmail示例：**
```json
{
  "sender_email": "your_email@gmail.com",
  "smtp_server": "smtp.gmail.com",
  "smtp_port": 587,
  "sender_password": "your_app_password",
  "kindle_email": "your_kindle@kindle.com",
  "use_ssl": false
}
```

## 定时任务配置

### Linux/macOS (cron)
```bash
# 每天8点运行，使用缓存，不发送邮件
0 8 * * * cd /path/to/zhihu_hot && python main.py --use-cache --no-send-email

# 每周一重新抓取，发送邮件
0 8 * * 1 cd /path/to/zhihu_hot && python main.py --no-cache --send-email
```

### Windows (任务计划程序)
1. 打开"任务计划程序"
2. 创建基本任务
3. 程序：`python`
4. 参数：`main.py --use-cache --no-send-email`
5. 起始位置：项目目录

### 青龙面板/小龙虾
```bash
# 添加脚本依赖：requests, ebooklib
# 定时规则：0 8 * * *
# 执行命令：python main.py --use-cache --no-send-email
```

## 输出说明

- **EPUB文件**：`output/知乎热榜_YYYYMMDD.epub`
- **缓存文件**：`cache/zhihu_hot_YYYYMMDD.json`
- **日志输出**：控制台显示抓取进度

## 文件结构
```
zhihu_hot/
├── main.py                 # 主程序入口
├── zhihu_hot_crawler.py    # 爬虫模块
├── epub_builder.py         # EPUB生成模块
├── push_email.py           # 邮件推送模块
├── config.json             # 邮件配置（需创建）
├── config_example.json     # 配置示例
├── cache/                  # 缓存目录
├── output/                 # EPUB输出目录
└── README.md               # 本文件
```

## 注意事项

1. **图片下载**：知乎图片可能防盗链，下载可能失败
2. **评论API**：知乎评论API可能返回404，默认禁用
3. **缓存机制**：同一天多次运行使用缓存，避免重复请求
4. **邮件发送**：需在亚马逊"已批准的发件人列表"中添加发件人邮箱
5. **编码问题**：Windows控制台中文可能乱码，不影响功能

## 故障排除

### 邮件发送失败
- 检查`config.json`配置是否正确
- 确认QQ邮箱已开启SMTP服务并获取授权码
- 确认Kindle邮箱地址正确

### 图片不显示
- 知乎图片防盗链，可能下载失败
- 检查网络连接

### 评论抓取失败
- 知乎评论API可能已变更
- 使用`--enable-comments`参数启用

### 缓存问题
- 删除`cache/`目录下对应日期的JSON文件可强制重新抓取
- 使用`--no-cache`参数忽略缓存

## 开发说明

- Python 3.6+
- 依赖：`requests`, `ebooklib`
- 可选依赖：`Pillow`（图片压缩，暂未实现）

## 许可证

MIT License