#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""抓取天池比赛论坛中标签为「文章」的帖子正文。

用法:
    python scrape_forum.py                      # 默认抓 532536 赛事的文章帖
    python scrape_forum.py --race-id 532536 --workers 4

产物:
    out/posts.jsonl     每行一篇，含标题/作者/标签/正文等完整字段
中断后重跑会自动跳过已抓到的帖子。需要 Markdown 时用 rebuild_md.py 从 jsonl 重建。
"""

import argparse
import json
import os
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

BASE = "https://tianchi.aliyun.com"
LIST_API = BASE + "/v3/proxy/forum/api/forum/post/list"
DETAIL_API = BASE + "/forum/api/forum/post/details"
LIST_REFERER = BASE + "/competition/entrance/{race_id}/forum"
DETAIL_REFERER = BASE + "/forum/post/{post_id}"

ARTICLE_TYPE = "0"  # 0=文章 1=问答 5=Notebook 4=直播

# key 与 id 恒等、gmtPublish 与 gmtCreate 恒等、attachmentObjList 接口遗留且恒为空
DROP_FIELDS = ("key", "gmtPublish", "attachmentObjList")

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36")


def get_json(url, params, referer, retries=5, timeout=30):
    full = url + "?" + urlencode(params)
    last = None
    for attempt in range(retries):
        try:
            req = Request(full, headers={
                "User-Agent": UA,
                "Referer": referer,
                "Accept": "application/json, text/plain, */*",
                "Accept-Language": "zh-CN,zh;q=0.9",
            })
            with urlopen(req, timeout=timeout) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except (HTTPError, URLError, TimeoutError, ValueError) as exc:
            last = exc
            time.sleep(min(2 ** attempt, 20))
    raise RuntimeError("请求失败 %s: %s" % (full, last))


def iter_posts(race_id, page_size, delay):
    """翻页拉取赛事论坛的全部帖子（不分类型）。"""
    referer = LIST_REFERER.format(race_id=race_id)
    page = 1
    while True:
        data = get_json(LIST_API, {
            "requestCode": race_id,
            "requestType": "race",
            "pageNum": page,
            "pageSize": page_size,
        }, referer)
        if data.get("code") != "SUCCESS" or not data.get("data"):
            raise RuntimeError("列表接口异常: %s" % data.get("message"))
        page_data = data["data"]
        items = page_data.get("list") or []
        if not items:
            break
        yield page, page_data, items
        if not page_data.get("hasNextPage"):
            break
        page += 1
        time.sleep(delay)


def fetch_detail(post_id):
    data = get_json(DETAIL_API, {"postId": post_id, "seo": "false"},
                    DETAIL_REFERER.format(post_id=post_id))
    if data.get("code") != "SUCCESS":
        raise RuntimeError("详情接口异常 %s: %s" % (post_id, data.get("message")))
    return data.get("data")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--race-id", default="532536", help="赛事 ID")
    ap.add_argument("--out", default="out", help="输出目录")
    ap.add_argument("--page-size", type=int, default=100, help="列表每页条数")
    ap.add_argument("--workers", type=int, default=4, help="详情并发数")
    ap.add_argument("--delay", type=float, default=0.3, help="每次请求后的间隔秒数")
    args = ap.parse_args()

    os.makedirs(args.out, exist_ok=True)
    jsonl_path = os.path.join(args.out, "posts.jsonl")

    done = set()
    if os.path.exists(jsonl_path):
        with open(jsonl_path, encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                try:
                    done.add(int(json.loads(line)["id"]))
                except (ValueError, KeyError):
                    pass
        print("已有 %d 篇，跳过" % len(done))

    lock = threading.Lock()
    fh = open(jsonl_path, "a", encoding="utf-8")
    counters = {"ok": 0, "fail": 0}

    def handle(item):
        post_id = int(item["id"])
        try:
            post = fetch_detail(post_id)
            if not post:
                raise RuntimeError("详情为空")
            post.setdefault("id", post_id)
            for field in DROP_FIELDS:
                post.pop(field, None)
            with lock:
                fh.write(json.dumps(post, ensure_ascii=False) + "\n")
                fh.flush()
                counters["ok"] += 1
                total = counters["ok"] + counters["fail"]
                if total % 20 == 0:
                    print("  已抓 %d 篇 (失败 %d)" % (counters["ok"], counters["fail"]))
        except Exception as exc:  # noqa: BLE001
            with lock:
                counters["fail"] += 1
            print("  失败 %s: %s" % (post_id, exc), file=sys.stderr)
        time.sleep(args.delay)

    total_seen = 0
    articles = 0
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        for page, page_data, items in iter_posts(args.race_id, args.page_size, args.delay):
            total_seen += len(items)
            targets = [it for it in items
                       if str(it.get("type")) == ARTICLE_TYPE and int(it["id"]) not in done]
            articles += len(targets)
            print("第 %d/%d 页: 本页 %d 条，文章 %d 条，累计待抓 %d"
                  % (page, page_data.get("pages"), len(items), len(targets), articles))
            list(pool.map(handle, targets))

    fh.close()
    print("完成: 列表共 %d 条，本次新增 %d 篇，失败 %d 篇 -> %s"
          % (total_seen, counters["ok"], counters["fail"], args.out))


if __name__ == "__main__":
    main()
