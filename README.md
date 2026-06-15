# 湖北省政府时政要闻爬虫

每日定时爬取「时政要闻」栏目的新闻（标题、时间、来源、正文），并保存为CSV文件。

## 文件说明

- `spider.py` : 主爬虫脚本
- `news_data.csv` : 爬取结果（增量追加）
- `seen_urls.txt` : 记录已爬取的URL，用于去重
- `error.log` : 错误日志

## 手动运行

```bash
pip install -r requirements.txt
python spider.py
```

## GitHub Actions

每天北京时间9:00自动运行，并将变更推送到仓库。