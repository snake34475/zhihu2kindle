import os
import html
import re
import tempfile
import requests
import io
from ebooklib import epub
from datetime import date  # 👈 修复了这里

# ===================== 配置 =====================
OUTPUT_DIR = "output"
os.makedirs(OUTPUT_DIR, exist_ok=True)


def generate_epub(data):
    book = epub.EpubBook()
    book.set_identifier("zhihu-hot-epub")
    book.set_title("知乎热榜 · 每日精选")
    book.set_language("zh-CN")
    book.add_author("知乎热榜爬虫")

    # 1. CSS样式
    css_content = """
    body {
        font-family: "Microsoft YaHei", "PingFang SC", "Hiragino Sans GB", sans-serif;
        line-height: 1.6;
        margin: 1em;
        padding: 0;
    }
    h1 {
        font-size: 1.8em;
        margin: 1em 0 0.5em 0;
        color: #333;
        border-bottom: 1px solid #eee;
        padding-bottom: 0.3em;
    }
    h2 {
        font-size: 1.4em;
        margin: 1em 0 0.5em 0;
        color: #444;
    }
    h3 {
        font-size: 1.2em;
        margin: 1em 0 0.5em 0;
        color: #555;
    }
    h4 {
        font-size: 1.1em;
        margin: 0.8em 0 0.4em 0;
        color: #666;
    }
    p {
        margin: 0.8em 0;
        text-align: justify;
    }
    .hot-info {
        color: #888;
        font-size: 0.9em;
        margin-bottom: 1em;
    }
    .answer {
        margin: 1.5em 0;
        padding: 0.8em;
        border-left: 3px solid #ddd;
        background-color: #f9f9f9;
    }
    .answer-header {
        font-weight: bold;
        color: #333;
        margin-bottom: 0.5em;
    }
    .answer-content {
        line-height: 1.7;
    }
    .comments {
        margin-top: 1em;
        margin-left: 1em;
        border-left: 2px solid #ccc;
        padding-left: 1em;
    }
    .comment {
        margin: 0.5em 0;
        font-size: 0.95em;
    }
    .comment-author {
        font-weight: bold;
        color: #555;
    }
    .comment-content {
        margin-left: 1em;
        color: #666;
    }
    img {
        max-width: 100%;
        height: auto;
        display: block;
        margin: 1em auto;
    }
    """
    css_item = epub.EpubItem(
        uid="style",
        file_name="style/default.css",
        media_type="text/css",
        content=css_content,
    )
    book.add_item(css_item)

    # 2. 封面
    cover = epub.EpubHtml(title="封面", file_name="cover.xhtml", lang="zh")
    cover.add_item(css_item)
    cover.content = """
    <div style="text-align:center; margin-top:100px;">
        <h1>知乎热榜 · 每日精选</h1>
        <p>自动抓取 · 高赞回答 · 离线阅读</p>
    </div>
    """
    book.add_item(cover)
    book.spine = [cover]

    # 2. 目录（带锚点）
    toc = []
    for idx, q in enumerate(data, 1):
        qid = q["id"]
        title = q["title"]
        hot = q["hot"]

        # 问题章节
        q_ch = epub.EpubHtml(title=title, file_name=f"q_{qid}.xhtml", lang="zh")
        q_ch.add_item(css_item)
        content = f"""
        <h1 id="q{idx}">{idx}. {html.escape(title)}</h1>
        <p class="hot-info">{html.escape(hot)}</p>
        <hr/>
        """

        # 插入回答（带锚点）
        for a_idx, ans in enumerate(q["answers"], 1):
            # 处理回答内容中的图片
            answer_content = ans["content"]
            images = ans.get("images", {})

            # 将图片添加到EPUB中
            for img_path, img_data in images.items():
                # 确保文件名在EPUB中是唯一的
                epub_img_path = f"images/{qid}_{a_idx}_{os.path.basename(img_path)}"
                # 根据扩展名确定媒体类型
                ext = os.path.splitext(img_path)[1].lower()
                media_type = "image/jpeg"  # 默认
                if ext == ".png":
                    media_type = "image/png"
                elif ext == ".gif":
                    media_type = "image/gif"
                elif ext == ".webp":
                    media_type = "image/webp"

                # 创建EpubImage
                img_item = epub.EpubImage(
                    uid=f"img_{qid}_{a_idx}_{os.path.basename(img_path)}",
                    file_name=epub_img_path,
                    media_type=media_type,
                    content=img_data,
                )
                book.add_item(img_item)

                # 更新answer_content中的img标签src
                # 注意：img标签的src可能使用相对路径，需要替换为正确的EPUB路径
                # 这里假设img标签的src属性就是img_path
                answer_content = answer_content.replace(
                    f'src="{img_path}"', f'src="{epub_img_path}"'
                )

            content += f"""
            <div class="answer">
                <h3 id="a{idx}_{a_idx}" class="answer-header">【{a_idx}】{html.escape(ans["author"])}（{ans["voteup"]} 赞）</h3>
                <div class="answer-content">{answer_content}</div>
            """
            # 如果有评论，显示评论
            comments = ans.get("comments", [])
            if comments:
                content += """
                <div class="comments">
                    <h4>高赞评论</h4>
                """
                for c_idx, comment in enumerate(comments, 1):
                    author = html.escape(comment.get("author", "匿名用户"))
                    voteup = comment.get("voteup", 0)
                    comment_content = html.escape(comment.get("content", ""))
                    content += f"""
                    <div class="comment">
                        <div class="comment-author">{c_idx}. {author}（{voteup} 赞）</div>
                        <div class="comment-content">{comment_content}</div>
                    </div>
                    """
                content += "</div>"
            content += "</div>"

        q_ch.content = content
        book.add_item(q_ch)
        book.spine.append(q_ch)
        toc.append(epub.Link(f"q_{qid}.xhtml#q{idx}", title, f"q{idx}"))

    # 3. 生成目录
    book.toc = toc
    book.add_item(epub.EpubNcx())
    book.add_item(epub.EpubNav())

    # 4. 保存
    filename = f"知乎热榜_{date.today().strftime('%Y%m%d')}.epub"
    path = os.path.join(OUTPUT_DIR, filename)
    epub.write_epub(path, book, {})
    print(f"\nEPUB 已生成：{path}")
    return path
