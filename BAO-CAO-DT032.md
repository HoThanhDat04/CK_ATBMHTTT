# DT032 — Phòng thủ hạ cấp giao thức và cấu hình sai HTTPS trong ứng dụng mẫu

**Môn học:** An toàn và Bảo mật hệ thống thông tin  
**Sinh viên:** [Điền họ tên, MSSV, lớp]  
**Giảng viên:** [Điền họ tên]

## Tóm tắt

Đề tài xây dựng bộ kiểm thử tự động cho chuyển hướng HTTP sang HTTPS, HTTP Strict Transport Security (HSTS), tài nguyên trộn HTTP/HTTPS và chính sách phiên bản TLS. Môi trường cục bộ gồm OWASP WebGoat và Caddy. Bốn ca kiểm tra trực tiếp trên lab đều đạt. Trên 12 ca đánh giá mô phỏng, bộ đầy đủ xác định đúng cả 8 ca vi phạm và 4 ca hợp lệ, trong khi baseline kiểm tra khả năng truy cập HTTPS và chứng chỉ bỏ sót cả 8 ca vi phạm. Ba lần chạy cho cùng kết quả phân loại. Khi bỏ từng nhóm kiểm tra, hệ thống bỏ sót hai ca tương ứng. Kết quả phản ánh tập ca và cấu hình lab của đề tài.

**Từ khóa:** HTTPS, WebPKI, HSTS, mixed content, TLS, kiểm thử tự động, CI.

## 1. Giới thiệu và công trình liên quan

WebPKI giúp trình duyệt xác thực mối liên hệ giữa tên máy chủ và khóa công khai. Một trang truy cập được qua HTTPS vẫn có thể chuyển hướng sai, thiếu HSTS, tham chiếu tài nguyên HTTP hoặc áp dụng chính sách TLS khác yêu cầu. Vì vậy, đề tài đo từng thuộc tính của cấu hình thay vì dùng khả năng mở trang làm chỉ báo duy nhất.

| Nguồn | Phương pháp hoặc đóng góp | Vai trò trong đề tài |
|---|---|---|
| Grindal, Mueller và Srivastava (2025) [1] | Phân tích cách CA, trình duyệt/hệ điều hành và CA/B Forum phối hợp xây dựng niềm tin. Dữ liệu gồm biên bản họp, phỏng vấn, biểu quyết, ước lượng thị phần và kho chứng chỉ gốc. | Nền tảng WebPKI và đối chiếu có chọn lọc Hình 12. |
| Clark và van Oorschot (2013) [2] | Tổng quan SSL/TLS trong trình duyệt và các cải tiến mô hình tin cậy chứng chỉ. | Giải thích xác thực kết nối và phạm vi của phép kiểm tra chứng chỉ. |
| Felt và cộng sự (2017) [3] | Đo mức áp dụng HTTPS từ góc nhìn người dùng và máy chủ. | Tách phép đo khả năng truy cập khỏi các phép đo cấu hình. |
| RFC 6797 và RFC 8996 [4, 5] | Đặc tả HSTS và loại bỏ TLS 1.0/1.1. | Căn cứ xây quy tắc. Ngưỡng HSTS 31.536.000 giây là lựa chọn của lab. |

Khoảng trống được kiểm tra trong đồ án là khả năng của một phép kiểm tra HTTPS cơ bản trong việc phát hiện bốn nhóm sai lệch cấu hình. Đây là khoảng trống trong thiết kế đánh giá của ứng dụng mẫu.

### 1.1. Tái lập chọn lọc bài gốc

Bài [1] tổng hợp biên bản họp CA/B Forum giai đoạn 2013–2022 với 564 người tham gia được ghi nhận, 10 cuộc phỏng vấn bán cấu trúc và các nguồn định lượng khác. Năm điểm cần lưu ý khi sử dụng kết quả gồm cách chọn người phỏng vấn ưu tiên người tham gia tích cực, phạm vi thời gian của biên bản, tính ước lượng của thị phần, việc gộp theo thương hiệu ở Hình 11 và việc dữ liệu kho tin cậy chỉ mô tả một lớp của hệ thống HTTPS.

Đề tài đối chiếu một lát cắt của Hình 12, trang 13. Từ tệp certdata.txt của hai tag Mozilla NSS [6], đếm bản ghi chứng chỉ riêng biệt, lọc bản ghi được gắn cờ tin cậy cho xác thực máy chủ, rồi đối chiếu dấu vân tay của các bản ghi tin cậy với chứng chỉ tương ứng.

| Bản dữ liệu | Bản ghi chứng chỉ riêng biệt | Tin cậy cho xác thực máy chủ |
|---|---:|---:|
| NSS 3.17, 2014 | 194 | 153 |
| NSS 3.95, 2023 | 166 | 146 |

Số chứng chỉ được lọc giảm 7, tương đương 4,6%, cùng chiều với Hình 12. Đây là mô tả hai bản phát hành của Mozilla. Quy tắc lọc và mốc phát hành có thể làm kết quả khác số đếm của bài gốc. Phần này đặt nền cho xác thực máy chủ. Thực nghiệm WebGoat bên dưới đo tuân thủ cấu hình ứng dụng.

## 2. Mục tiêu và câu hỏi nghiên cứu

1. Xây dựng bộ kiểm thử tự động bao phủ redirect, HSTS, mixed content và phiên bản TLS cho ứng dụng mẫu.
2. So sánh bộ đầy đủ với baseline và tích hợp cổng kiểm tra có mã thoát và bằng chứng cho quyết định.

**Câu hỏi nghiên cứu.** Khi cùng đánh giá một tập ca cấu hình, bộ đầy đủ phát hiện thêm bao nhiêu lỗi so với baseline, với bao nhiêu ca chặn nhầm và chi phí thời gian nào?

**Giả thuyết.** Bộ đầy đủ phát hiện nhiều cấu hình sai hơn baseline trên cùng tập ca đánh giá.

## 3. Dữ liệu và phương pháp

### 3.1. Môi trường và dữ liệu

Luồng thử nghiệm là client cục bộ → Caddy → WebGoat. Caddy xử lý chuyển hướng ở cổng 18080 và HTTPS ở cổng 18443, cả hai chỉ ràng buộc vào loopback. WebGoat v2025.3 nhận lưu lượng từ proxy trong mạng Docker [7]. Chứng chỉ CA phát triển được truyền cho client kiểm thử. Manifest ghi phiên bản, giấy phép WebGoat, image digest và checksum của bảng ca. Môi trường dùng Docker 29.8.1, Compose 5.5.1 và Python 3.10.11.

Tập ca gồm 20 mã riêng biệt, trong đó 8 ca phát triển và 12 ca đánh giá. Mỗi nhóm có hai ca phát triển gồm một phép kiểm tra trực tiếp và một mẫu vi phạm. Mỗi nhóm có ba ca đánh giá mô phỏng gồm một ca đạt và hai ca vi phạm. Các ca lưu mã, nhóm, tập, đầu vào quan sát được, nhãn kỳ vọng và bằng chứng. Các biến thể và nhãn được chốt trước khi chạy so sánh. Tập ca được thiết kế thủ công nên không dùng seed hay huấn luyện mô hình.

### 3.2. Bộ kiểm thử và cổng ra quyết định

| Nhóm | Quy tắc trên tập ca | Bằng chứng |
|---|---|---|
| Redirect | Chấp nhận mã chuyển hướng đã định và đích HTTPS đúng origin, đường dẫn và query. | Mã HTTP, Location |
| HSTS | Có một giá trị max-age hợp lệ, đạt ngưỡng 31.536.000 giây của lab. | Header trên HTTPS |
| Mixed content | URL tài nguyên thuộc mẫu phân giải về HTTPS. Một URL HTTP trong dữ liệu nguồn là vi phạm chính sách. | URL trang, URL tài nguyên |
| TLS | Phiên bản tối thiểu trong dữ liệu chính sách là 1.2 hoặc 1.3. Kiểm tra trực tiếp đối chiếu cấu hình Caddy và phiên bắt tay HTTPS với CA của lab. | Chính sách Caddy, phiên bản thương lượng |

Script xuất PASS hoặc FAIL cùng nhãn kỳ vọng và bằng chứng. Nếu không thu được dữ liệu trực tiếp, script trả ERROR. Cổng kiểm tra cho phép khi tất cả ca được chọn đạt, chặn khi có vi phạm, và trả mã lỗi riêng khi quá trình xác minh gặp sự cố. Trong bước xác minh tích hợp, một kiểm tra trực tiếp bất thường có thể làm cả lần thu dữ liệu lab trả ERROR và cần đọc nguyên nhân trong log.

### 3.3. Thiết kế so sánh

Baseline là khả năng truy cập trang đăng nhập HTTPS với mã 200 và xác thực chứng chỉ thành công. Phép đo này được thu trên lab thật một lần, sau đó được dùng chung cho các ca đánh giá mô phỏng. Dữ liệu redirect, HSTS, mixed content hoặc TLS thay đổi theo từng ca, trong khi quan sát HTTPS của baseline giữ cố định. Bộ đầy đủ dùng đầu vào của từng nhóm để xác định tuân thủ. Ba lần chạy lặp dùng cùng tập ca và luân phiên thứ tự hai phương án. Thời gian đánh giá nội bộ được đo riêng với thời gian chạy lệnh cổng trên máy cục bộ.

## 4. Kết quả

### 4.1. Kết quả trực tiếp và kết quả so sánh

Bốn phép kiểm tra trực tiếp đều đạt. Redirect trả 308 và giữ query. WebGoat trả 200 tại /WebGoat/login với HSTS. Ảnh trên trang kiểm soát được tải qua HTTPS. Phiên kết nối thương lượng TLS 1.3, Caddy khai báo mức tối thiểu 1.2.

| Chỉ số trên 12 ca đánh giá | Baseline | Bộ đầy đủ |
|---|---:|---:|
| Phát hiện vi phạm | 0/8 | 8/8 |
| Bỏ sót | 8/8 | 0/8 |
| Chặn nhầm | 0/4 | 0/4 |
| Lỗi xử lý | 0 | 0 |
| Nhóm quy tắc cấu hình được kiểm tra trực tiếp trong phép so sánh | 0/4 | 4/4 |
| Trung vị thời gian đánh giá nội bộ | 0,024 ms | 0,182 ms |
| Khoảng min–max | 0,004–0,171 ms | 0,108–0,367 ms |

Cả ba lần chạy cho cùng kết quả phân loại. Thời gian nội bộ chỉ đo hàm đánh giá đã có dữ liệu. Lệnh cổng đầy đủ trên lab mất khoảng 13 giây trong lần đo, gồm khởi động Python, truy cập lab và đọc cấu hình Caddy. Cổng trả mã 0 cho cấu hình đạt và mã 1 cho ca mô phỏng thiếu HSTS. Chưa có phép đo trên CI hosted.

### 4.2. Phân tích khi bỏ từng nhóm kiểm tra

| Nhóm bị tắt | Phát hiện còn lại | Ca bỏ sót mới |
|---|---:|---|
| Redirect | 6/8 | R04 sai scheme, R05 mất query |
| HSTS | 6/8 | H04 thiếu header, H05 max-age sai định dạng |
| Mixed content | 6/8 | M04 stylesheet HTTP, M05 script HTTP |
| TLS | 6/8 | T04 chính sách cho phép TLS 1.1, T05 giá trị phiên bản không hợp lệ |

Mỗi nhóm đóng góp hai phát hiện trong ma trận hiện tại. Hai ca vi phạm cho mỗi nhóm là quyết định thiết kế, nên mức giảm bằng nhau chưa cho thấy các nhóm phổ biến hoặc nghiêm trọng như nhau trong thực tế. H04 minh họa vì sao trang vẫn có thể phản hồi qua HTTPS và vượt baseline dù thiếu HSTS. R05 minh họa vì sao chỉ kiểm tra scheme đích sẽ bỏ qua lỗi mất query.

## 5. Thảo luận và kết luận

Bộ đầy đủ đạt mục tiêu bao phủ bốn nhóm chính sách và phát hiện thêm tám ca vi phạm so với baseline trên ma trận đã chốt. Việc ghép quyết định với header, URL hoặc giá trị cấu hình giúp người vận hành tìm được nguyên nhân chặn. Chi phí tính toán cho dữ liệu đã nạp rất nhỏ trong phép đo này. Chi phí của cổng thật còn gồm truy cập dịch vụ và đọc cấu hình.

Ba lần chạy cùng tập chỉ cho biết độ ổn định trên môi trường đang xét. Các ca vi phạm là quan sát mô phỏng một điều kiện tại một thời điểm. Ca mixed content chạy trực tiếp dùng một trang kiểm soát. Ca TLS trực tiếp xác nhận chính sách khai báo và một phiên kết nối hiện đại. Đề tài chưa đo tổ hợp nhiều sai lệch, hành vi của nhiều trình duyệt, khả năng tương thích ở quy mô thực tế hoặc thời gian trên CI hosted. Do đó, kết luận giới hạn ở các chính sách và dữ liệu được mô tả.

## Tài liệu tham khảo

1. Grindal, K., Mueller, M., & Srivastava, V. (2025). *Non-governmental governance of trust on the internet: WebPKI as public good*. Journal of Cybersecurity, 11(1), tyaf018. [Bài báo](https://academic.oup.com/cybersecurity/article/11/1/tyaf018/8225340).
2. Clark, J., & van Oorschot, P. C. (2013). *SoK: SSL and HTTPS: Revisiting Past Challenges and Evaluating Certificate Trust Model Enhancements*. [Bài báo](https://css.csail.mit.edu/6.5660/2024/readings/sok-ssl-https.pdf).
3. Felt, A. P., Barnes, R., King, A., Palmer, C., Bentzel, C., & Tabriz, P. (2017). *Measuring HTTPS Adoption on the Web*. USENIX Security. [Bài báo](https://www.usenix.org/conference/usenixsecurity17/technical-sessions/presentation/felt).
4. Hodges, J., Jackson, C., & Barth, A. (2012). *HTTP Strict Transport Security (HSTS)*. [RFC 6797](https://www.rfc-editor.org/info/rfc6797/).
5. Moriarty, K., & Farrell, S. (2021). *Deprecating TLS 1.0 and TLS 1.1*. [RFC 8996](https://www.rfc-editor.org/rfc/rfc8996.html).
6. Mozilla NSS. [Tài liệu kho chứng chỉ](https://firefox-source-docs.mozilla.org/security/nss/runbooks/rootstore.html) · [NSS 3.17](https://github.com/mozilla/nss/blob/NSS_3_17_RTM/lib/ckfw/builtins/certdata.txt) · [NSS 3.95](https://github.com/mozilla/nss/blob/NSS_3_95_RTM/lib/ckfw/builtins/certdata.txt).
7. OWASP. [WebGoat](https://owasp.org/projects/webgoat) · [Bản phát hành v2025.3](https://github.com/WebGoat/WebGoat/releases/tag/v2025.3).
