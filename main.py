import argparse
import os
from zhihu_hot_crawler import get_zhihu_data
from epub_builder import generate_epub
from push_email import send_epub_to_kindle


def parse_args():
    parser = argparse.ArgumentParser(description="知乎热榜爬虫 + EPUB 生成 + 邮件推送")
    parser.add_argument(
        "--use-cache", action="store_true", default=True, help="使用缓存（默认）"
    )
    parser.add_argument(
        "--no-cache", action="store_true", help="忽略缓存，强制重新抓取"
    )
    parser.add_argument("--hot-limit", type=int, default=10, help="热榜条数（默认10）")
    parser.add_argument(
        "--answer-limit", type=int, default=3, help="每个问题取前N个高赞回答（默认3）"
    )
    parser.add_argument(
        "--comment-limit", type=int, default=3, help="每个回答取前N个高赞评论（默认3）"
    )
    parser.add_argument(
        "--enable-comments", action="store_true", help="启用评论抓取（当前API可能失效）"
    )
    parser.add_argument(
        "--send-email",
        action="store_true",
        default=True,
        help="如果配置存在则发送邮件（默认）",
    )
    parser.add_argument("--no-send-email", action="store_true", help="不发送邮件")
    parser.add_argument("--quiet", action="store_true", help="静默模式，减少输出")
    return parser.parse_args()


def main():
    args = parse_args()

    # 处理缓存参数
    use_cache = args.use_cache and not args.no_cache

    # 处理邮件参数
    send_email = args.send_email and not args.no_send_email

    if not args.quiet:
        print("=== 知乎热榜爬虫 + EPUB 生成 ===")

    # 获取数据
    data = get_zhihu_data(
        use_cache=use_cache,
        hot_limit=args.hot_limit,
        answer_limit=args.answer_limit,
        comment_limit=args.comment_limit,
        enable_comments=args.enable_comments,
    )

    # 生成EPUB
    epub_path = generate_epub(data)

    if not args.quiet:
        print("\n全部完成！可直接导入 Kindle/阅读APP")

    # 发送邮件
    if send_email:
        config_file = "config.json"
        if os.path.exists(config_file):
            if not args.quiet:
                print("\n尝试发送邮件到Kindle...")
            try:
                send_epub_to_kindle(epub_path)
            except Exception as e:
                print(f"发送失败: {e}")
        else:
            if not args.quiet:
                print(f"\n提示: 配置文件 {config_file} 不存在，跳过邮件发送。")
                print("如需邮件推送，请参考 config_example.json 创建配置文件。")


if __name__ == "__main__":
    main()
