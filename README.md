# Bình Nguyễn Media — Hệ thống Trả Ảnh Gốc Tức Thì Qua Mã QR

Phiên bản nâng cấp hoàn chỉnh từ mẫu `rebox-photobooth`, được thiết kế riêng cho **Bình Nguyễn Media (Huế)** để trả ảnh tiệc cưới, sự kiện, du lịch và photobooth trực tiếp tại hiện trường mà không cần thuê server hay app trung gian.

## Điểm nâng cấp chính
- **Trang chủ thương hiệu (`index.html`)**: Thay thế trang chuyển hướng thô bằng trang giới thiệu **Bình Nguyễn Media** kèm ô nhập mã album nhanh.
- **Hỗ trợ cả 1 ảnh (Photobooth) lẫn nhiều ảnh (Album sự kiện)**: Tự động chuyển giữa giao diện Hero 1 ảnh và lưới Gallery nhiều ảnh, kèm Lightbox phóng to toàn màn hình.
- **Tối ưu cho iPhone & Android**: Tích hợp nút **Chia sẻ / Lưu nhanh** (Web Share API) để khách lưu thẳng vào Thư viện ảnh hoặc gửi ngay lên Zalo, Facebook, TikTok chỉ với 1 chạm.
- **3 giao diện tích hợp sẵn**:
  - `editorial`: Nền kem ấm & vàng đồng sang trọng (phù hợp Tiệc Cưới, Du Lịch, Sự Kiện).
  - `dark`: Studio tối hiện đại (phù hợp Tiệc tối, Gala, Event).
  - `pastel`: Hồng phấn trẻ trung (phù hợp Photobooth).
- **Tự động hoá hoàn toàn trên Windows (`publish_session.py` + `run_publish.bat`)**:
  - Kéo thả 1 ảnh hoặc 1 thư mục ảnh vào `run_publish.bat` để tự tạo trang web + thẻ **Mã QR có tên Bình Nguyễn Media** và tự bật QR trên màn hình cho khách quét ngay.
  - Chế độ `--watch inbox` tự động theo dõi thư mục xuất ảnh từ **Adobe Photoshop / Lightroom**.
  - Tự động tạo ảnh xem trước nhẹ (tải cực nhanh trên 4G) nhưng vẫn giữ **ảnh gốc 100%** khi khách bấm tải.

---

## Cài đặt nhanh trên Windows (chỉ làm 1 lần)

### Bước 1: Cài thư viện Python
Mở Command Prompt / PowerShell trong thư mục dự án và chạy:
```bash
pip install -r requirements.txt
```

### Bước 2: Cập nhật thông tin cá nhân trong `config.json`
Mở `config.json` và điền:
- `base_url`: Đường dẫn GitHub Pages hoặc Cloudflare Pages của bạn (ví dụ: `https://binhnguyenmedia.pages.dev` hoặc `https://username.github.io/binh-nguyen-media-qr`).
- `contact`: Số Hotline, link Zalo (`https://zalo.me/09xxxxxxxx`), Facebook, Instagram.
- `git.auto_push`: Đổi thành `true` sau khi bạn đã kết nối GitHub repo để mỗi lần kéo thả ảnh là tự đẩy lên mạng luôn.

### Bước 3: Đưa lên GitHub Pages hoặc Cloudflare Pages (miễn phí)
- **GitHub Pages**: Tạo repo trên GitHub, đẩy thư mục này lên nhánh `main`, vào **Settings → Pages → Deploy from a branch (`main` / `root`)**. File `.nojekyll` đã có sẵn để web nhận link ngay.
- **Cloudflare Pages** (tốc độ tải tại Việt Nam rất nhanh): Kết nối trực tiếp repo GitHub này vào Cloudflare Pages (không cần lệnh build, Output directory để trống hoặc `.`).

---

## Cách dùng thực tế khi đi chụp

### Cách 1: Kéo thả nhanh (đơn giản nhất)
Kéo 1 ảnh hoặc 1 thư mục ảnh thả thẳng vào file **`run_publish.bat`** → nhập tên sự kiện (hoặc ấn Enter) → mã QR tự hiện lên màn hình cho khách quét.

### Cách 2: Chạy tự động cùng Photoshop / Lightroom
```bash
python publish_session.py --watch inbox --push
```
Mỗi khi bạn Export ảnh từ Photoshop/Lightroom vào thư mục `inbox`, hệ thống sẽ tự tạo album, đẩy lên web và bật thẻ QR cho khách quét ngay lập tức.

### Cách 3: Dùng dòng lệnh tuỳ biến giao diện
```bash
python publish_session.py "D:\AnhSuKien\Ban01" --title "Tiệc Cưới Minh & Lan" --slug minh-lan --theme editorial --push
```
