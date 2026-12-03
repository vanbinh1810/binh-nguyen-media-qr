#!/usr/bin/env python3
"""
Bình Nguyễn Media — Instant QR Photo Delivery Generator
Tự động đóng gói ảnh sự kiện/tiệc cưới/photobooth thành trang web tĩnh,
tạo thẻ mã QR sắc nét và đẩy lên GitHub Pages / Cloudflare Pages.
"""

from __future__ import annotations

import argparse
import html
import json
import os
import re
import secrets
import shutil
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

try:
    from PIL import Image, ImageDraw, ImageFont, ImageOps
    HAS_PIL = True
except ImportError:
    HAS_PIL = False

try:
    import qrcode
    HAS_QR = True
except ImportError:
    HAS_QR = False

ROOT_DIR = Path(__file__).resolve().parent
CONFIG_PATH = ROOT_DIR / "config.json"
TEMPLATE_PATH = ROOT_DIR / "templates" / "gallery_template.html"
IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp"}


def load_config() -> dict:
    with CONFIG_PATH.open("r", encoding="utf-8") as f:
        return json.load(f)


def slugify(text: str) -> str:
    text = text.lower().strip()
    replacements = {
        "àáạảãâầấậẩẫăằắặẳẵ": "a",
        "èéẹẻẽêềếệểễ": "e",
        "ìíịỉĩ": "i",
        "òóọỏõôồốộổỗơờớợởỡ": "o",
        "ùúụủũưừứựửữ": "u",
        "ỳýỵỷỹ": "y",
        "đ": "d",
    }
    for chars, repl in replacements.items():
        for ch in chars:
            text = text.replace(ch, repl)
    text = re.sub(r"[^a-z0-9]+", "-", text).strip("-")
    return text or "album"


def collect_images(source: Path) -> list[Path]:
    if source.is_file():
        return [source] if source.suffix.lower() in IMAGE_EXTS else []
    if source.is_dir():
        files = [
            p for p in sorted(source.iterdir())
            if p.is_file() and p.suffix.lower() in IMAGE_EXTS and not p.name.startswith(".")
        ]
        return files
    return []


def build_contact_links(contact: dict) -> str:
    links: list[str] = []
    phone = (contact.get("phone") or "").strip()
    if phone:
        tel = re.sub(r"[^0-9+]", "", phone)
        links.append(f'<a class="social-pill" href="tel:{html.escape(tel)}">Hotline: {html.escape(phone)}</a>')
    zalo = (contact.get("zalo_url") or "").strip()
    if zalo:
        links.append(f'<a class="social-pill" href="{html.escape(zalo)}" target="_blank" rel="noopener">Zalo</a>')
    fb = (contact.get("facebook_url") or "").strip()
    if fb:
        links.append(f'<a class="social-pill" href="{html.escape(fb)}" target="_blank" rel="noopener">Facebook</a>')
    ig = (contact.get("instagram_url") or "").strip()
    if ig:
        links.append(f'<a class="social-pill" href="{html.escape(ig)}" target="_blank" rel="noopener">Instagram</a>')
    email = (contact.get("email") or "").strip()
    if email:
        links.append(f'<a class="social-pill" href="mailto:{html.escape(email)}">Email</a>')
    if not links:
        return ""
    return '<div class="social-row">' + "".join(links) + "</div>"


def make_thumbnail(src: Path, dst: Path, max_width: int, quality: int) -> bool:
    if not HAS_PIL:
        return False
    try:
        with Image.open(src) as img:
            img = ImageOps.exif_transpose(img)
            if img.mode in ("RGBA", "P"):
                img = img.convert("RGB")
            if img.width > max_width:
                ratio = max_width / float(img.width)
                new_size = (max_width, max(1, int(img.height * ratio)))
                img = img.resize(new_size, Image.Resampling.LANCZOS)
            dst.parent.mkdir(parents=True, exist_ok=True)
            img.save(dst, format="JPEG", quality=quality, optimize=True)
        return True
    except Exception as exc:
        print(f"[Cảnh báo] Không tạo được ảnh xem trước cho {src.name}: {exc}")
        return False


def generate_qr_card(url: str, title: str, brand_name: str, out_path: Path) -> Path | None:
    if not HAS_QR:
        print("[Lưu ý] Chưa cài thư viện qrcode. Chạy: pip install -r requirements.txt")
        return None

    out_path.parent.mkdir(parents=True, exist_ok=True)
    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=12,
        border=3,
    )
    qr.add_data(url)
    qr.make(fit=True)
    qr_img = qr.make_image(fill_color="#1c1917", back_color="#ffffff").convert("RGB")

    if not HAS_PIL:
        qr_img.save(out_path)
        return out_path

    # Tạo thẻ QR có nhận diện thương hiệu Bình Nguyễn Media
    card_w = max(720, qr_img.width + 140)
    card_h = qr_img.height + 270
    card = Image.new("RGB", (card_w, card_h), "#faf7f2")
    draw = ImageDraw.Draw(card)

    font_path = ROOT_DIR / "itim.ttf"
    try:
        font_brand = ImageFont.truetype(str(font_path), 40)
        font_title = ImageFont.truetype(str(font_path), 28)
        font_sub = ImageFont.truetype(str(font_path), 22)
    except Exception:
        font_brand = ImageFont.load_default()
        font_title = ImageFont.load_default()
        font_sub = ImageFont.load_default()

    # Viền mảnh sang trọng
    draw.rounded_rectangle(
        [(22, 22), (card_w - 22, card_h - 22)],
        radius=28,
        outline="#b88746",
        width=3,
        fill="#ffffff",
    )

    draw.text((card_w / 2, 72), brand_name.upper(), fill="#b88746", font=font_brand, anchor="mm")
    draw.text((card_w / 2, 122), "Quét mã QR để nhận ảnh gốc ngay", fill="#1c1917", font=font_title, anchor="mm")

    qr_x = (card_w - qr_img.width) // 2
    qr_y = 158
    card.paste(qr_img, (qr_x, qr_y))

    short_title = title if len(title) <= 42 else title[:39] + "..."
    draw.text((card_w / 2, qr_y + qr_img.height + 34), short_title, fill="#1c1917", font=font_title, anchor="mm")
    draw.text((card_w / 2, qr_y + qr_img.height + 72), url, fill="#6e655e", font=font_sub, anchor="mm")

    card.save(out_path, format="PNG")
    return out_path


def render_session_page(
    session_dir: Path,
    rel_url_path: str,
    image_files: list[Path],
    title: str,
    theme: str,
    config: dict,
    font_rel_path: str,
) -> tuple[Path, str]:
    img_cfg = config.get("image_processing", {})
    create_thumbs = bool(img_cfg.get("create_web_thumbs", True)) and HAS_PIL
    thumb_max_w = int(img_cfg.get("thumb_max_width", 1200))
    thumb_q = int(img_cfg.get("thumb_quality", 84))

    session_dir.mkdir(parents=True, exist_ok=True)
    photos_meta: list[dict] = []

    for idx, src in enumerate(image_files, start=1):
        ext = src.suffix.lower()
        clean_name = f"binhnguyenmedia-{idx:02d}{ext}" if len(image_files) > 1 else src.name
        dst_full = session_dir / clean_name
        if src.resolve() != dst_full.resolve():
            shutil.copy2(src, dst_full)

        thumb_rel = clean_name
        if create_thumbs and len(image_files) > 1:
            thumb_name = f"thumb-{idx:02d}.jpg"
            if make_thumbnail(dst_full, session_dir / "thumbs" / thumb_name, thumb_max_w, thumb_q):
                thumb_rel = f"thumbs/{thumb_name}"

        photos_meta.append({
            "full": clean_name,
            "thumb": thumb_rel,
            "filename": clean_name,
        })

    if len(photos_meta) == 1:
        p = photos_meta[0]
        gallery_html = (
            f'<div class="hero-frame" data-open-idx="0">'
            f'<img src="{html.escape(p["thumb"])}" alt="{html.escape(title)}">'
            f"</div>"
        )
        primary_action_html = (
            f'<a class="btn btn-primary" href="{html.escape(p["full"])}" '
            f'download="{html.escape(p["filename"])}">Tải ảnh gốc về máy</a>'
        )
        count_text = "1 ảnh gốc chất lượng cao"
    else:
        cards = []
        for i, p in enumerate(photos_meta):
            cards.append(
                f'<div class="photo-card">'
                f'<img src="{html.escape(p["thumb"])}" alt="Ảnh {i+1}" loading="lazy" data-open-idx="{i}">'
                f'<div class="photo-card-bar">'
                f"<span>Ảnh #{i+1:02d}</span>"
                f'<a class="mini-btn" href="{html.escape(p["full"])}" download="{html.escape(p["filename"])}">Tải gốc</a>'
                f"</div></div>"
            )
        gallery_html = '<div class="gallery-grid">' + "".join(cards) + "</div>"
        primary_action_html = (
            f'<button type="button" class="btn btn-primary" id="downloadAllBtn">'
            f"Tải toàn bộ {len(photos_meta)} ảnh gốc</button>"
        )
        count_text = f"{len(photos_meta)} ảnh gốc chất lượng cao"

    base_url = config.get("base_url", "").rstrip("/")
    page_url = f"{base_url}/{rel_url_path.strip('/')}/"
    og_image_url = f"{page_url}{photos_meta[0]['thumb']}"
    timestamp = datetime.now().strftime("%d/%m/%Y %H:%M")

    template = TEMPLATE_PATH.read_text(encoding="utf-8")
    replacements = {
        "{{THEME}}": html.escape(theme),
        "{{FONT_PATH}}": html.escape(font_rel_path),
        "{{BRAND_NAME}}": html.escape(config.get("brand_name", "Bình Nguyễn Media")),
        "{{BRAND_SUB}}": html.escape(config.get("brand_sub", "Bình Nguyễn Photographer · Huế")),
        "{{TAGLINE}}": html.escape(config.get("tagline", "")),
        "{{LOCATION}}": html.escape(config.get("location", "Huế")),
        "{{SESSION_TITLE}}": html.escape(title),
        "{{PHOTO_COUNT_TEXT}}": html.escape(count_text),
        "{{TIMESTAMP}}": html.escape(timestamp),
        "{{OG_IMAGE_URL}}": html.escape(og_image_url),
        "{{GALLERY_HTML}}": gallery_html,
        "{{PRIMARY_ACTION_HTML}}": primary_action_html,
        "{{CONTACT_LINKS_HTML}}": build_contact_links(config.get("contact", {})),
        "{{PHOTOS_JSON}}": json.dumps(photos_meta, ensure_ascii=False),
        "{{SESSION_TITLE_JSON}}": json.dumps(title, ensure_ascii=False),
        "{{BRAND_NAME_JSON}}": json.dumps(config.get("brand_name", "Bình Nguyễn Media"), ensure_ascii=False),
    }
    output_html = template
    for key, val in replacements.items():
        output_html = output_html.replace(key, val)

    index_file = session_dir / "index.html"
    index_file.write_text(output_html, encoding="utf-8")
    return index_file, page_url


def git_push_session(session_dir: Path, slug: str, config: dict) -> None:
    git_cfg = config.get("git", {})
    remote = git_cfg.get("remote", "origin")
    branch = git_cfg.get("branch", "main")
    if not (ROOT_DIR / ".git").exists():
        print("[Git] Chưa khởi tạo git repo trong thư mục này — bỏ qua tự động push.")
        return
    try:
        subprocess.run(["git", "add", str(session_dir)], cwd=ROOT_DIR, check=True)
        subprocess.run(["git", "commit", "-m", f"Add photo session: {slug}"], cwd=ROOT_DIR, check=True)
        subprocess.run(["git", "push", remote, branch], cwd=ROOT_DIR, check=True)
        print(f"[Git] Đã đẩy album '{slug}' lên {remote}/{branch} thành công!")
    except subprocess.CalledProcessError as exc:
        print(f"[Git lỗi] Không thể push tự động (mã {exc.returncode}). Hãy kiểm tra kết nối git.")


def publish_once(
    source: Path,
    title: str | None,
    slug: str | None,
    theme: str | None,
    push: bool,
    open_qr: bool,
    demo_mode: bool = False,
) -> None:
    config = load_config()
    images = collect_images(source)
    if not images:
        print(f"[Lỗi] Không tìm thấy ảnh (.jpg/.png/.webp) trong: {source}")
        sys.exit(1)

    now_tag = datetime.now().strftime("%Y%m%d-%H%M")
    final_title = title or ("Ảnh của bạn đã sẵn sàng" if len(images) == 1 else f"Album ảnh — {datetime.now().strftime('%d/%m/%Y')}")
    final_theme = theme or config.get("theme", "editorial")

    if demo_mode:
        session_dir = ROOT_DIR / "demo"
        rel_url_path = "demo"
        font_rel_path = "../itim.ttf"
        final_slug = "demo"
    else:
        if slug:
            final_slug = slugify(slug)
        else:
            final_slug = f"{now_tag}-{secrets.token_hex(2)}"
        session_dir = ROOT_DIR / "s" / final_slug
        rel_url_path = f"s/{final_slug}"
        font_rel_path = "../../itim.ttf"

    index_file, page_url = render_session_page(
        session_dir=session_dir,
        rel_url_path=rel_url_path,
        image_files=images,
        title=final_title,
        theme=final_theme,
        config=config,
        font_rel_path=font_rel_path,
    )

    print(f"✓ Đã tạo trang trả ảnh ({len(images)} ảnh): {index_file}")
    print(f"✓ Đường dẫn nhận ảnh: {page_url}")

    qr_dir = ROOT_DIR / config.get("qr", {}).get("output_dir", "qr_codes")
    qr_path = generate_qr_card(
        url=page_url,
        title=final_title,
        brand_name=config.get("brand_name", "Bình Nguyễn Media"),
        out_path=qr_dir / f"qr-{final_slug}.png",
    )
    if qr_path:
        print(f"✓ Đã xuất thẻ mã QR: {qr_path}")
        if open_qr and sys.platform.startswith("win"):
            try:
                os.startfile(str(qr_path))  # type: ignore[attr-defined]
            except Exception:
                pass

    should_push = push or bool(config.get("git", {}).get("auto_push", False))
    if should_push and not demo_mode:
        git_push_session(session_dir, final_slug, config)


def watch_folder(inbox: Path, theme: str | None, push: bool, open_qr: bool) -> None:
    inbox.mkdir(parents=True, exist_ok=True)
    print(f"Đang theo dõi thư mục xuất ảnh: {inbox.resolve()}")
    print("Hãy xuất ảnh từ Photoshop / Lightroom / máy ảnh vào thư mục này. Nhấn Ctrl+C để dừng.")
    seen: set[str] = set()
    try:
        while True:
            current = [p for p in collect_images(inbox) if p.name not in seen]
            if current:
                # Chờ 2 giây để máy ảnh / Photoshop ghi xong hàng loạt ảnh
                time.sleep(2.0)
                batch = [p for p in collect_images(inbox) if p.name not in seen]
                for p in batch:
                    seen.add(p.name)
                print(f"\nPhát hiện {len(batch)} ảnh mới — đang tạo album & mã QR...")
                publish_once(
                    source=inbox,
                    title=None,
                    slug=None,
                    theme=theme,
                    push=push,
                    open_qr=open_qr,
                )
                # Chuyển ảnh đã xử lý sang inbox/done để đợt sau chỉ xuất ảnh mới
                done_dir = inbox / "done" / datetime.now().strftime("%Y%m%d-%H%M%S")
                done_dir.mkdir(parents=True, exist_ok=True)
                for p in batch:
                    if p.exists():
                        shutil.move(str(p), str(done_dir / p.name))
                seen.clear()
            time.sleep(1.5)
    except KeyboardInterrupt:
        print("\nĐã dừng chế độ theo dõi.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Bình Nguyễn Media — Tạo trang trả ảnh & mã QR tức thì")
    parser.add_argument("source", nargs="?", help="Đường dẫn tới 1 ảnh hoặc thư mục chứa ảnh")
    parser.add_argument("--title", help="Tiêu đề album / tên khách hàng / tên sự kiện")
    parser.add_argument("--slug", help="Mã album tuỳ chọn (vd: cuoi-minh-lan)")
    parser.add_argument("--theme", choices=["editorial", "dark", "pastel"], help="Giao diện trang trả ảnh")
    parser.add_argument("--push", action="store_true", help="Tự động git commit & push sau khi tạo")
    parser.add_argument("--no-open", action="store_true", help="Không tự mở ảnh mã QR trên Windows")
    parser.add_argument("--watch", metavar="FOLDER", help="Theo dõi thư mục xuất ảnh (Photoshop/Lightroom)")
    parser.add_argument("--rebuild-demo", action="store_true", help="Tạo lại trang demo/index.html từ cấu hình hiện tại")
    args = parser.parse_args()

    config = load_config()
    open_qr = (not args.no_open) and bool(config.get("qr", {}).get("auto_open_on_windows", True))

    if args.rebuild_demo:
        publish_once(
            source=ROOT_DIR / "demo" / "sample-photobooth.jpg",
            title="Ảnh của bạn đã sẵn sàng",
            slug="demo",
            theme=args.theme,
            push=False,
            open_qr=False,
            demo_mode=True,
        )
        return

    if args.watch:
        watch_folder(Path(args.watch), args.theme, args.push, open_qr)
        return

    if not args.source:
        parser.print_help()
        sys.exit(1)

    publish_once(
        source=Path(args.source),
        title=args.title,
        slug=args.slug,
        theme=args.theme,
        push=args.push,
        open_qr=open_qr,
    )


if __name__ == "__main__":
    main()
