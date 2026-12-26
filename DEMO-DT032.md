# Kịch bản trình bày và demo DT032

## Slide 1 — Vấn đề và khoảng trống
- Mở được HTTPS với chứng chỉ hợp lệ là phép kiểm tra ban đầu.
- Câu hỏi của đồ án là còn bao nhiêu lỗi redirect, HSTS, mixed content và TLS bị bỏ sót?
- Liên hệ WebPKI qua bài Grindal và cộng sự (2025). Đối chiếu Hình 12 cho thấy tập chứng chỉ Mozilla có cờ xác thực máy chủ giảm từ 153 xuống 146 ở hai mốc đã chọn.

## Slide 2 — Hai mục tiêu
- Xây dựng bộ kiểm thử cho bốn nhóm.
- So sánh với baseline và dùng mã thoát làm cổng kiểm tra CI.

## Slide 3 — Lab và dữ liệu
- Vẽ luồng client cục bộ → Caddy → OWASP WebGoat.
- 20 ca gồm 8 phát triển và 12 đánh giá. Trong 12 ca có 4 hợp lệ, 8 vi phạm.
- Bốn quan sát trực tiếp xác minh lab. Tập đánh giá dùng dữ liệu mô phỏng với nhãn chốt trước.

## Slide 4 — Cách so sánh
- Baseline kiểm tra HTTPS 200 và xác thực chứng chỉ.
- Bộ đầy đủ kiểm tra từng điều kiện chính sách. Hai phương án dùng cùng tập ca.
- Chạy ba lần, báo cáo bắt lỗi, bỏ sót, chặn nhầm và thời gian.

## Slide 5 — Kết quả và phân tích
- Baseline phát hiện 0/8, bộ đầy đủ phát hiện 8/8. Hai phương án đều không chặn nhầm bốn ca hợp lệ.
- Bỏ từng nhóm làm giảm kết quả xuống 6/8 và bỏ sót hai mã ca của nhóm đó.
- Lab đơn, mẫu nhỏ và mỗi ca chủ yếu thay đổi một thuộc tính. Trình bày số liệu theo phạm vi đó.

## Slide 6 — Demo và kết luận
1. Chạy python -B ci_gate.py --ca dt032-root.crt để hiển thị bốn phép kiểm tra trực tiếp và quyết định ALLOW.
2. Chạy python -B ci_gate.py --case H04, sau đó đọc $LASTEXITCODE trong PowerShell. JSON nêu quyết định BLOCK, mã 1 và bằng chứng HSTS bị thiếu trong ca mẫu.
3. Chốt bằng hai mục tiêu đã đạt trong phạm vi lab và tập ca. Mở tài liệu tham khảo của báo cáo nếu được hỏi về nguồn.

**Lời kết gợi ý:** “Trên bộ ca đã xây, kiểm tra kết nối cơ bản không quan sát bốn điều kiện chính sách. Khi bổ sung các quy tắc và bằng chứng cho từng nhóm, cổng kiểm tra phân loại đúng cả 12 ca đánh giá.”
