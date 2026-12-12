# 2026 Qoder 高校创造力大赛 · 论坛文章帖存档

比赛主页：https://tianchi.aliyun.com/competition/entrance/532536

## 数据

- `out/posts.jsonl` — 该赛事论坛中标签为「文章」(`type=0`) 的全部帖子，11125 篇，每行一条 JSON，共 31 个字段（标题、作者、正文 `originalBody`、标签、浏览/评论/赞、发布时间等）。
- [点击下载 out.7z（40 MB）](https://github.com/Xpercent/tianchi-qoder-forum-archive/releases) — 数据不随仓库分发，从 Releases 获取，解压后即 `out/posts.jsonl`

## 脚本

```bash
# 抓取，可断点续跑，已抓到的帖子会跳过
python scrape_forum.py
python scrape_forum.py --race-id 532536 --workers 5 --delay 0.25

# 从 jsonl 重建 Markdown
python rebuild_md.py                        # out/posts.jsonl -> out/markdown/<id>.md
```

只依赖 Python 3 标准库。

## 采集方式

论坛是 SPA，帖子数据来自两个无需登录的接口：

- 列表 `GET /v3/proxy/forum/api/forum/post/list?requestCode=<赛事ID>&requestType=race&pageNum=N&pageSize=100`
- 详情 `GET /forum/api/forum/post/details?postId=<ID>&seo=false`

列表接口不支持按类型过滤，脚本全量翻页后本地筛 `type=0`（1=问答、5=Notebook、4=直播）。
