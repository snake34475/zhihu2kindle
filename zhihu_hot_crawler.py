import os
import json
import re
import requests
import time
import copy
from datetime import date
from urllib.parse import urlparse

# ===================== 配置 =====================
CACHE_DIR = "cache"
HOT_LIMIT = 10  # 热榜条数
ANSWER_LIMIT = 3  # 每个问题取前3个高赞
COMMENT_LIMIT = 3  # 每个回答取前3个高赞评论
ENABLE_COMMENT_CRAWL = False  # 是否爬取评论（当前API可能失效）
os.makedirs(CACHE_DIR, exist_ok=True)

# 手机端UA（知乎对移动端更宽松，不强制登录）
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Linux; Android 10; SM-G973F) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/89.0.4389.105 Mobile Safari/537.36",
    "Referer": "https://www.zhihu.com/",
}


# ===================== 图片处理工具 =====================
def process_content_with_images(html_content, answer_id):
    """处理HTML内容，下载图片并替换为本地路径"""
    if not html_content:
        return html_content, {}

    # 查找所有img标签
    img_pattern = re.compile(r'<img[^>]+src="([^"]+)"[^>]*>', re.IGNORECASE)
    img_matches = list(img_pattern.finditer(html_content))

    images = {}  # 本地路径 -> 图片数据
    processed_content = html_content

    for idx, match in enumerate(img_matches):
        img_url = match.group(1)
        # 处理知乎图片URL
        if img_url.startswith("//"):
            img_url = "https:" + img_url
        elif not img_url.startswith("http"):
            continue  # 跳过相对路径

        try:
            # 下载图片
            img_resp = requests.get(img_url, headers=HEADERS, timeout=10, verify=False)
            img_resp.raise_for_status()
            img_data = img_resp.content

            # 生成本地文件名
            parsed_url = urlparse(img_url)
            ext = os.path.splitext(parsed_url.path)[1]
            if not ext:
                ext = ".jpg"  # 默认扩展名
            local_filename = f"images/{answer_id}_{idx}{ext}"

            # 存储图片数据
            images[local_filename] = img_data

            # 替换img标签的src
            old_img_tag = match.group(0)
            new_img_tag = re.sub(r'src="[^"]+"', f'src="{local_filename}"', old_img_tag)
            processed_content = processed_content.replace(old_img_tag, new_img_tag)

        except Exception as e:
            print(f"    下载图片失败: {img_url} - {e}")
            continue

    return processed_content, images


# ===================== 缓存工具 =====================
def get_today_cache_path():
    today = date.today().strftime("%Y%m%d")
    return os.path.join(CACHE_DIR, f"zhihu_hot_{today}.json")


def load_cache():
    path = get_today_cache_path()
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    return None


def save_cache(data):
    # 创建深拷贝，避免修改原始数据
    data_copy = copy.deepcopy(data)
    # 清理不可序列化的数据（如bytes）
    for q in data_copy:
        for ans in q.get("answers", []):
            # 清理images字段中的二进制数据
            if "images" in ans:
                # 将bytes值替换为None或删除整个字段
                # 这里我们保留字段但清除二进制数据
                cleaned_images = {}
                for img_path, img_data in ans["images"].items():
                    if isinstance(img_data, bytes):
                        # 无法序列化bytes，跳过
                        continue
                    cleaned_images[img_path] = img_data
                ans["images"] = cleaned_images
    path = get_today_cache_path()
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data_copy, f, ensure_ascii=False, indent=2)


# ===================== 1. 爬热榜（稳定移动端接口） =====================
def crawl_zhihu_hot(limit=HOT_LIMIT):
    print("正在获取知乎热榜（移动端接口）...")
    url = "https://api.zhihu.com/topstory/hot-list?limit=50"
    resp = requests.get(url, headers=HEADERS, timeout=15, verify=False)
    requests.packages.urllib3.disable_warnings()
    resp.raise_for_status()
    data = resp.json()

    hot_list = []
    for item in data.get("data", [])[:limit]:
        target = item.get("target", {})
        title = target.get("title", "无标题")
        qid = str(target.get("id", ""))
        hot = item.get("detail_text", "热度未知")
        hot_list.append(
            {
                "title": title,
                "id": qid,
                "url": f"https://www.zhihu.com/question/{qid}",
                "hot": hot,
                "answers": [],
            }
        )
    return hot_list


# ===================== 2. 爬完整高赞回答（免登录、纯API） =====================
def crawl_comments(aid, limit=COMMENT_LIMIT):
    """爬取单个回答的高赞评论"""
    # 尝试不同的评论API端点
    urls = [
        f"https://api.zhihu.com/v4/answers/{aid}/comments",
        f"https://www.zhihu.com/api/v4/answers/{aid}/comments",
        f"https://api.zhihu.com/answers/{aid}/comments",
    ]
    params = {
        "limit": limit,
        "offset": 0,
        "order_by": "score",  # 按赞数排序
    }

    data = None
    for url in urls:
        try:
            resp = requests.get(
                url, headers=HEADERS, params=params, timeout=15, verify=False
            )
            resp.raise_for_status()
            data = resp.json()
            break  # 成功则跳出循环
        except Exception as e:
            continue  # 尝试下一个URL

    if data is None:
        print(f"    爬取评论失败: 所有API端点都失败")
        return []

    comments = []
    for item in data.get("data", []):
        try:
            content = item.get("content", "")
            # 清理HTML标签
            content = (
                content.replace("<p>", "\n")
                .replace("</p>", "\n")
                .replace("<br/>", "\n")
            )
            content = "\n".join(
                [line.strip() for line in content.splitlines() if line.strip()]
            )
            comments.append(
                {
                    "author": item.get("author", {}).get("name", "匿名用户"),
                    "voteup": item.get("vote_count", 0),
                    "content": content,
                }
            )
        except Exception:
            continue
    time.sleep(0.5)  # 温柔限流
    return comments


def crawl_answers(
    qid,
    title,
    answer_limit=ANSWER_LIMIT,
    comment_limit=COMMENT_LIMIT,
    enable_comments=ENABLE_COMMENT_CRAWL,
):
    print(f"正在爬回答：{title[:30]}...")
    url = f"https://api.zhihu.com/v4/questions/{qid}/answers?limit={answer_limit}&offset=0&sort_by=default"
    include = (
        "data.is_normal,data.content,data.voteup_count,"
        "data.author.membertype,data.author.name,data.author.headline"
    )
    params = {"include": include}

    try:
        resp = requests.get(
            url, headers=HEADERS, params=params, timeout=15, verify=False
        )
        resp.raise_for_status()
        res = resp.json()
    except Exception as e:
        print(f"  ⚠️  爬取失败：{e}")
        return []

    answers = []
    for ans in res.get("data", []):
        try:
            content = ans.get("content", "")
            # 处理图片，下载并替换路径
            aid = ans.get("id")
            if aid:
                content, images = process_content_with_images(content, aid)
            else:
                images = {}

            # 清理HTML，保留基本标签
            # 允许的标签
            allowed_tags = [
                "p",
                "br",
                "b",
                "i",
                "strong",
                "em",
                "code",
                "pre",
                "blockquote",
                "ul",
                "ol",
                "li",
                "h1",
                "h2",
                "h3",
                "h4",
                "h5",
                "h6",
                "img",
                "a",
                "div",
                "span",
            ]
            # 简单的HTML清理：移除script和style标签
            content = re.sub(
                r"<script[^>]*>.*?</script>",
                "",
                content,
                flags=re.IGNORECASE | re.DOTALL,
            )
            content = re.sub(
                r"<style[^>]*>.*?</style>", "", content, flags=re.IGNORECASE | re.DOTALL
            )

            # 移除所有标签属性，只保留src和href（对于img和a标签）
            def clean_tag(match):
                tag = match.group(0)
                tag_name = match.group(1).lower()
                if tag_name not in allowed_tags:
                    return ""
                if tag_name == "img":
                    # 保留src属性
                    src_match = re.search(r'src="([^"]+)"', tag)
                    if src_match:
                        return f'<img src="{src_match.group(1)}">'
                    return ""
                elif tag_name == "a":
                    # 保留href属性
                    href_match = re.search(r'href="([^"]+)"', tag)
                    if href_match:
                        return f'<a href="{href_match.group(1)}">'
                    return "<a>"
                else:
                    return f"<{tag_name}>"

            # 清理开始标签
            content = re.sub(r"<(\w+)[^>]*>", clean_tag, content)

            # 清理结束标签
            def clean_end_tag(match):
                tag_name = match.group(1).lower()
                if tag_name in allowed_tags:
                    return f"</{tag_name}>"
                return ""

            content = re.sub(r"</(\w+)>", clean_end_tag, content)

            # 转换简单的Markdown格式为HTML
            # 粗体
            content = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", content)
            # 斜体
            content = re.sub(r"\*(.+?)\*", r"<em>\1</em>", content)
            # 行内代码
            content = re.sub(r"`(.+?)`", r"<code>\1</code>", content)

            # 压缩连续空白行
            content = re.sub(r"\n\s*\n", "\n\n", content)
            content = content.strip()

            aid = ans.get("id")
            if enable_comments and aid:
                comments = crawl_comments(aid, limit=comment_limit)
            else:
                comments = []
            answers.append(
                {
                    "author": ans.get("author", {}).get("name", "匿名用户"),
                    "voteup": ans.get("voteup_count", 0),
                    "content": content,
                    "comments": comments,
                    "images": images,
                }
            )
        except Exception:
            continue
    time.sleep(0.8)  # 温柔限流
    return answers


# ===================== 主入口 =====================
def get_zhihu_data(
    use_cache=True,
    hot_limit=HOT_LIMIT,
    answer_limit=ANSWER_LIMIT,
    comment_limit=COMMENT_LIMIT,
    enable_comments=ENABLE_COMMENT_CRAWL,
):
    if use_cache:
        cache = load_cache()
        if cache:
            print("使用本地缓存")
            # 补充缺失字段（兼容旧缓存）
            for q in cache:
                for ans in q.get("answers", []):
                    if "comments" not in ans:
                        ans["comments"] = []
            return cache
    hot_list = crawl_zhihu_hot(limit=hot_limit)
    for q in hot_list:
        q["answers"] = crawl_answers(
            q["id"],
            q["title"],
            answer_limit=answer_limit,
            comment_limit=comment_limit,
            enable_comments=enable_comments,
        )
    save_cache(hot_list)
    return hot_list


if __name__ == "__main__":
    data = get_zhihu_data()
    print(f"\n全部完成：{len(data)} 个问题，每个带{ANSWER_LIMIT}条高赞")
