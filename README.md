# Chạy lại DT032 trên Windows

Mở PowerShell tại thư mục chứa compose.yaml. Cần Docker Desktop ở chế độ Linux containers, Docker Compose và Python 3.10 trở lên. Các lệnh dùng thư viện chuẩn Python. Image được ghim bằng digest trong compose.yaml. Cổng cục bộ là 18080 và 18443.

## Dựng lab và kiểm tra trực tiếp

```powershell
docker compose config --quiet
docker compose up -d --wait --wait-timeout 90
docker compose cp proxy:/data/caddy/pki/authorities/local/root.crt dt032-root.crt
python -B verify_lab.py dt032-root.crt
```

Tệp dt032-root.crt là chứng chỉ công khai của CA nội bộ dùng trong lần chạy. Script truyền đường dẫn chứng chỉ cho client. Link ứng dụng trong lab là https://localhost:18443/WebGoat/. Trình duyệt dùng kho tin cậy riêng và có thể hiển thị cảnh báo với chứng chỉ lab.

## Chạy ma trận và so sánh

```powershell
python -B run_cases.py --ca dt032-root.crt --out rerun-t3.json
python -B compare_cases.py --ca dt032-root.crt --out rerun-t4.json
python -B ablation.py rerun-ablation.json
```

Kỳ vọng T3 có 8 PASS, 12 FAIL và danh sách mismatches rỗng. FAIL ở đây là verdict đúng của ca có cấu hình vi phạm. T4 dùng 12 ca mô phỏng, với 8 vi phạm đã gán nhãn, và chạy lần lượt ba lượt so sánh. Thời gian thay đổi theo tải máy.

## Demo cổng CI

```powershell
python -B ci_gate.py --ca dt032-root.crt
$LASTEXITCODE
python -B ci_gate.py --case R03
$LASTEXITCODE
python -B ci_gate.py --case H04
$LASTEXITCODE
```

Lệnh đầu đánh giá bốn kiểm tra trực tiếp. R03 là mẫu redirect hợp lệ. H04 là dữ liệu mô phỏng thiếu HSTS. Mã 0 cho qua, mã 1 chặn do vi phạm và mã 2 báo lỗi xác minh. Mã 1 của H04 là kết quả đúng của demo. Để gắn vào CI có quyền chạy Docker, dùng lệnh đầu làm bước bắt buộc và giữ đầu ra JSON trong log của job.

## Đối chiếu lại WebPKI

```powershell
curl.exe -fsSL https://raw.githubusercontent.com/mozilla/nss/NSS_3_17_RTM/lib/ckfw/builtins/certdata.txt -o nss-3_17.txt
curl.exe -fsSL https://raw.githubusercontent.com/mozilla/nss/NSS_3_95_RTM/lib/ckfw/builtins/certdata.txt -o nss-3_95.txt
python -B count_nss.py nss-3_17.txt nss-3_95.txt
```

Kết quả kỳ vọng theo thứ tự là 194 bản ghi chứng chỉ với 153 chứng chỉ cho xác thực máy chủ, và 166 với 146. Script in thêm SHA-256 từng tệp và kiểm tra mỗi bản ghi tin cậy đều có chứng chỉ tương ứng.

## Tra cứu kết quả đã chạy

- verification.json là bốn quan sát trực tiếp.
- t3-results.json là toàn bộ ma trận.
- t4-comparison.json là kết quả theo ca và thời gian đánh giá nội bộ.
- t4-ci-evidence.json và t4-live-gate.json là mã thoát và thời gian chạy lệnh cục bộ.
- t5-ablation.json là kết quả bỏ lần lượt từng nhóm.
- BAO-CAO-DT032.md là dự thảo báo cáo và DEMO-DT032.md là nội dung trình bày ngắn.

Có thể dừng lab khi dùng xong bằng docker compose stop.
