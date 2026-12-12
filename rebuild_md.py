#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""从 posts.jsonl 重建 markdown/<id>.md。

用法:
    python rebuild_md.py
    python rebuild_md.py --src out/posts.jsonl --out out/markdown
"""

import argparse
import json
import os

BASE = "https://tianchi.aliyun.com"


def to_markdown(post):
    tags = [t for t in (post.get("tags") or "").split(",") if t]
    head = [
        "---",
        "id: %s" % post.get("id"),
        "title: %s" % json.dumps(post.get("title") or "", ensure_ascii=False),
        "author: %s" % json.dumps(post.get("nickName") or "", ensure_ascii=False),
        "publish: %s" % post.get("gmtCreate"),
        "tags: %s" % json.dumps(tags, ensure_ascii=False),
        "views: %s" % post.get("viewCount"),
        "comments: %s" % post.get("commentCount"),
        "upvotes: %s" % post.get("upVote"),
        "url: %s/forum/post/%s" % (BASE, post.get("id")),
        "---",
        "",
        "# %s" % (post.get("title") or ""),
        "",
    ]
    body = post.get("originalBody") or post.get("body") or ""
    return "\n".join(head) + body + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default="out/posts.jsonl")
    ap.add_argument("--out", default="out/markdown")
    args = ap.parse_args()

    os.makedirs(args.out, exist_ok=True)
    count = 0
    with open(args.src, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            post = json.loads(line)
            path = os.path.join(args.out, "%d.md" % int(post["id"]))
            with open(path, "w", encoding="utf-8") as mf:
                mf.write(to_markdown(post))
            count += 1
    print("已重建 %d 篇 -> %s" % (count, args.out))


if __name__ == "__main__":
    main()
