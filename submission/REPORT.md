# Day 25 — Site Reliability Engineering for AI

## Môi trường và phương pháp thực nghiệm

- **Máy kiểm chứng chính:** Windows, AMD Ryzen 5 5625U (6 lõi, 12 luồng), Python 3.13.17, seed 25.
- **Môi trường tham khảo:** Linux x86_64, AMD EPYC 9V74 (5 CPU logic được cấp), Python 3.13.5, seed 25.
- **Cấu hình:** Policy V3 (`05_timeout`), giữ nguyên SLO TTFT p95 ≤ 800 ms và availability ≥ 99% trong 30 ngày.

Kết quả kiểm chứng trên Windows được lưu trong `results/`. Các thí nghiệm tham khảo trên Linux được lưu trong `results/reference/v3/final_run/` (viết tắt V3 trong các phần phân tích dưới đây). Mốc starter Windows của phần B và D nằm tại `results/before/`; mốc phần C nằm tại `results/reference/windows-starter/fairness.json`. Không giả định hai môi trường có độ trễ tương đương. Không nới SLO, sửa harness hoặc chỉnh sửa thủ công số liệu benchmark.

## Kết quả kiểm chứng trên Windows

Lượt xác minh dùng Python 3.13.17, seed 25 và AMD Ryzen 5 5625U (6 lõi, 12 luồng). Harness chạy với đúng policy và alerts V3 đã nêu ở trên. Kết quả Windows dưới đây nằm trong `results/`. Các bảng Linux gốc và số liệu ablation được lưu nguyên byte từ ZIP trong `results/reference/`.

| Phần | Kết quả Windows | Tệp |
|---|---|---|
| A | 137/137 request thành công. TTFT p95 351.5 ms, tính lại tại chỉ số 130 trong JSONL. TPOT p95 16.29 ms. | `results/baseline.json`, `results/baseline.requests.jsonl` |
| B | Errors 100.00% / 243.3 ms / 1.29×. Outage 100.00% / 126.0 ms / 1.174×. Ratelimit 83.95% / 1180.0 ms / 1.062×, good rate 76.54%. | `results/chaos.json` |
| C | Shop good rate 94.44%, TTFT p95 577.5 ms. Noisy good rate 31.15%, TTFT p95 566.4 ms. | `results/fairness.json` |
| D | Knee 12 req/s. Ở 28 req/s, goodput 13.5 trên đỉnh 15.33 req/s (88.06%), TTFT p95 860.5 ms. | `results/ramp.csv`, `results/ramp_meta.json` |
| E | Page fast sau 34 phút, slow sau 273 phút. Ticket chronic sau 2200 phút, không page chronic hoặc blip, 0 page nhiễu. | `results/alerts.json` |

Ở lượt Windows thứ nhất, `shop.good_rate` là 83.33%. Lượt thứ hai là 94.44% với cùng policy. Toàn bộ lượt thứ nhất được lưu nguyên byte trong `results/reference/windows-run-01/`. Hai lượt cho thấy điểm fairness có thể dao động; bảng trên ghi lượt thứ hai.

Kiểm tra policy V3 đạt 4/4 nhóm hook. Smoke suite của repo với V3 đạt 3/5. Hai kiểm tra còn lại kỳ vọng hành vi starter: outage trả 503 khi thiếu fallback và luật ngây thơ page blip. V3 trả 200 qua fallback khi outage và lọc được blip. Rubric kiểm các ngưỡng A–E bằng harness gốc.

## Phần A — SLI, SLO và baseline

**A1.** Availability = số HTTP 200 / tổng request; TTFT p95 tính trên các request thành công. Good rate = tỷ lệ toàn bộ request vừa thành công vừa có TTFT ≤800 ms. TPOT đo thời gian giữa token, nên tách khỏi thời gian chờ token đầu; prefill/hàng đợi và decode có nút thắt khác nhau. Mục tiêu TTFT p95 ≤800 ms, availability ≥99% trong 30 ngày.

**A2.** Mốc Windows 137/137 thành công, p95 180,1 ms. V3 137/137, p95 166.8 ms, TPOT p95 8.24 ms. Đã tính lại từ `results/reference/v3/final_run/baseline.requests.jsonl`: lọc 200, sắp TTFT, lấy chỉ số 130 (0-based) theo harness. Kết quả khớp `baseline.json`. Lỗi 429 từ bucket V1 biến mất trong lượt này. Mẫu 15 giây không chứng minh SLO 30 ngày.

**A3.** 0,01 × 30 × 24 × 60 = 432 phút tương đương; ở 300 req/phút, budget = 129.600 request lỗi trên 12.960.000 request. Giả định tải đều; thực tế budget theo request, không đồng nhất với downtime.

## Phần B — Resilience

**B1.** Bảng ablation tích lũy, mỗi ô success / p95 TTFT (ms) / amplification. Các kết quả được sinh bằng harness gốc trên Linux cùng loại máy/Python/seed; các lượt V2 cũ và V3 mới diễn ra ở các phiên khác nhau, không phải thí nghiệm lặp nhiều lần trên cùng một phiên. N/A là không có request thành công. Các file nguồn kèm hash policy; không suy ra quan hệ nhân quả mạnh từ dao động timing một lần đo.

| Bước | errors | outage | ratelimit | Nguồn |
|---|---|---|---|---|
| 0. Starter | 76.81% / 152.8 / 1.0 | 0.00% / N/A / 1.0 | 85.19% / 169.6 / 1.0 | `results/reference/ablation/00_starter/chaos.json` |
| 1. is_retryable (attempts=1) | 76.81% / 152.7 / 1.0 | 0.00% / N/A / 1.0 | 85.19% / 170.4 / 1.0 | `results/reference/v3/hooks/01_classification/chaos.json` |
| 2. max_attempts=2, delay=0 (đối chứng) | 92.75% / 172.9 / 1.217 | 0.00% / N/A / 2.0 | 85.19% / 168.9 / 1.148 | `results/reference/v3/hooks/02_max_attempts/chaos.json` |
| 3. backoff_delay | 94.20% / 191.9 / 1.232 | 0.00% / N/A / 2.0 | 88.89% / 1090.2 / 1.173 | `results/reference/ablation/01_retry/chaos.json` |
| 4. CircuitBreaker, ngưỡng mặc định | 94.20% / 190.7 / 1.232 | 0.00% / N/A / 0.203 | 88.89% / 1089.6 / 1.173 | `results/reference/v3/hooks/04_breaker_default_threshold/chaos.json` |
| 5. Ngưỡng breaker | 89.86% / 190.8 / 1.174 | 0.00% / N/A / 0.174 | 79.01% / 226.2 / 0.901 | `results/reference/ablation/02_breaker/chaos.json` |
| 6. Fallback | 100.00% / 156.0 / 1.29 | 100.00% / 85.9 / 1.174 | 81.48% / 326.6 / 0.975 | `results/reference/ablation/03_fallback/chaos.json` |
| 7. Admission | 100.00% / 155.9 / 1.29 | 100.00% / 85.3 / 1.174 | 81.48% / 327.8 / 0.975 | `results/reference/ablation/04_admission/chaos.json` |
| 8. Timeout (V3) | 100.00% / 155.8 / 1.29 | 100.00% / 85.7 / 1.174 | 81.48% / 327.3 / 0.975 | `results/reference/v3/final_run/chaos.json` |
| Đối chứng: bỏ retry 429 | 100.00% / 155.8 / 1.29 | 100.00% / 84.7 / 1.174 | 80.25% / 169.8 / 0.963 | `results/reference/ablation/06_no_retry_429/chaos.json` |

`is_retryable` một mình không kích hoạt retry khi max_attempts=1. Bước 2 chỉ là đối chứng trong mock cục bộ, delay=0 không phù hợp production và không tôn trọng Retry-After. Bước 3 thêm full jitter và Retry-After. Bước 4 tách implementation breaker khỏi việc chỉnh ngưỡng, bước 5 đổi ngưỡng; bước 6 bật fallback. Gateway gọi allow trước vòng retry mỗi model, nên các lần retry đã được chấp nhận vẫn có thể diễn ra khi breaker mở. Fallback được tính vào amplification. Admission gồm bucket + shedding, không phải ablation riêng từng cơ chế C. Đã có đủ ba lượt đối chứng bổ sung; từng hook B1 có bước đo riêng.

**B2.** Policy V3 phân loại 408/429/500/502/503/504 là retryable, không retry 400/401/403/404 (request, xác thực/quyền, endpoint cần sửa). Retry cần giới hạn, jitter và idempotency. Backoff tôn trọng Retry-After thay vì cắt dưới mức provider yêu cầu. Hook is_retryable chỉ nhận status; backoff_delay không nhận deadline, nên không đảm bảo TTFT khi Retry-After dài. Breaker.record chỉ nhận bool, không biết nguyên nhân hoặc generation của probe. Admission check và tăng in-flight là hai critical section của gateway frozen, nên cap không phải semaphore nguyên tử; không sửa harness.

**B3.** Starter Linux 85,19% success, p95 169,6 ms; chỉ retry có backoff 88,89% success, p95 1090,2 ms (good rate 82,72%). V3 81.48%, p95 327.3 ms, good rate 77.78%. Đối chứng V2 bỏ retry 429: 80,25% success, 169,8 ms, 80,25% good rate. Retry có thể cứu availability nhưng làm TTFT vượt SLO; fallback dùng chung quota API key và retry giữ in-flight. Cấu hình V3 không giải quyết triệt để rate limit; giữ cấu hình đã kiểm chứng để so các ngưỡng chính, không khẳng định là tối ưu. Rubric B3 yêu cầu phân tích trade-off, không đặt ngưỡng success riêng cho ratelimit. Production nên dùng quota-aware admission, deadline, phân biệt health với 429, đo nhiều lần trước khi chọn.

## Phần C — Fairness và shedding

**C1.** V3 token bucket refill 9 req/s, burst 18, in-flight 12; đây là cấu hình tham khảo được thử, không phải thông số tối ưu được đảm bảo. 6 slot primary, thời gian phục vụ danh nghĩa 0,12+31×0,008=0,368 s (chưa tính overhead), xấp xỉ 16,30 req/s. Giới hạn từng tenant và giới hạn chung phải cân bằng tải bình thường/đột biến với queue. Burst V1=10 làm mất 4 request baseline; tăng burst khôi phục baseline nhưng fairness giảm nhẹ so với V1.

**C2.** Shop good rate 11.11% → 94.44%, p95 9904.2 → 349.2 ms; noisy good rate 5.57% → 32.13%, p95 9892.7 → 439.6 ms. Shop V3 status {'200': 34, '503': 2}; noisy V3 status {'200': 98, '503': 9, '429': 198}. Nguồn `results/reference/windows-starter/fairness.json` và `results/reference/v3/final_run/fairness.json`. 429 gateway giới hạn tenant, 503 shed ngăn hàng đợi quá tải, không tính các lỗi là success. So sánh starter Windows với V3 Linux chỉ định hướng.

**C3.** 3 replica với bucket riêng có thể cho cùng tenant 3× rate/burst; Redis Lua thực hiện cập nhật refill/trừ nguyên tử, TTL và time source nhất quán. LLM production cần quota token đầu vào/ra, giới hạn concurrency, cân nhắc fail-open/closed khi Redis hỏng.

## Phần D — Capacity

**D1.** Knee theo harness = bậc đầu good_rate <99%, starter 16 req/s, V3 16 req/s. Peak 17.17 → 17.33 req/s. Tại 28 req/s, retention starter 17.47%, V3 100.00% (ngưỡng ≥80%).

| Offered req/s | Starter goodput | V3 goodput | V3 TTFT p95 ms | V3 good rate |
|---:|---:|---:|---:|---:|
| 4 | 3.5 | 3.5 | 152.1 | 100.00% |
| 8 | 6.33 | 6.33 | 185.7 | 100.00% |
| 12 | 11.83 | 11.83 | 375.3 | 100.00% |
| 16 | 17.17 | 17.0 | 434.8 | 97.14% |
| 20 | 7.0 | 16.67 | 518.1 | 86.21% |
| 24 | 7.33 | 17.0 | 498.1 | 70.34% |
| 28 | 3.0 | 17.33 | 495.7 | 58.76% |

Nguồn `results/before/ramp.csv`, `results/before/ramp_meta.json` và `results/reference/v3/final_run/ramp.csv`, `ramp_meta.json`. V3 giới hạn queue, không đạt 99% success ở tải quá mức. Không đồng nhất retention với availability.

**D2.** Với Little L=λW, W phải là thời gian chiếm slot (không tính queue nếu L chỉ đếm slot). Mock primary có 6 slot, TTFT trung bình theo cấu hình 120 ms, 31 khoảng decode 8 ms, W danh nghĩa 0,368 s, λ≈6/0,368=16,30 req/s. Trung bình total_ms V3 baseline=379.33 ms từ JSONL, dùng làm xấp xỉ có overhead và queue, λ≈15.82 req/s. Peak ramp 17.33 req/s khác dự báo vì cửa sổ tải 6 giây hữu hạn, variance, timing và số hoàn thành có thể vượt ngoài cửa sổ. Không đo trực tiếp service time tại slot; không khẳng định Little đã được kiểm chính xác bằng total latency.

**D3.** Với giả định mỗi provider replica độc lập 6 slot và tài nguyên/quota không chia sẻ, λ danh nghĩa 16,30 req/s: ceil(60/16,30)=4 replica tối thiểu lý thuyết; 80% utilization cần ceil(60/(0,8×16,30))=5 replica. V3 bậc 12 offered có good rate 100%, goodput 11,83 req/s, dùng làm capacity bảo thủ thì ceil(60/11,83)=6 provider replica. Gateway không benchmark độc lập, nếu giả định 1 gateway/replica và cùng giới hạn 11,83 req/s thì 6 gateway; cần đo lại tải 60 req/s, cân bằng tải, quota và HA. Không coi số replica gateway là kết quả đo độc lập.

## Phần E — Burn-rate, runbook, postmortem

**E1.** 14,4×60/43.200=2%; 6×360/43.200=5%; 1×4320/43.200=10%. Cả hai cửa sổ phải vượt ngưỡng. Quy đổi theo tải đều; replay dùng lượng request thực tế. Nguồn `results/reference/v3/final_run/alerts.json`: page fast 34 phút, slow 273 phút; ticket chronic 2200 phút; không page chronic/blip, noise_pages=0.

**E2. Runbook page-fast (đề xuất):** xác minh cảnh báo, SLO và phạm vi ảnh hưởng theo tenant/model. Xem availability, good_rate, TTFT/TPOT, in-flight, 429/503/504, reason, attempts, fallback, correlation_id trong log/span. Nếu provider down, kiểm fallback và capacity/quality; nếu quota, giảm tải tenant noisy và tôn trọng Retry-After; nếu queue quá tải, shed request vượt ngưỡng. Escalate SRE lead/provider owner khi SLI chưa phục hồi hoặc budget tiếp tục tiêu nhanh. Ghi thời điểm/hành động, đóng khi cửa sổ ngắn trở dưới ngưỡng và SLI phục hồi bền vững, backlog đã giải quyết; mở follow-up nếu còn rủi ro.

**E3. Postmortem mô phỏng:** fast_burn bắt đầu phút 7800, kéo dài 60 phút, tỷ lệ lỗi mô phỏng 25%, tiêu 4.66% budget thực tế, page sau 34 phút, kết thúc phút 7860. Không có chứng cứ nguyên nhân production; giả thuyết provider suy giảm hoặc capacity thiếu cần xác minh. Điểm tốt: page đúng, không page spike blip; cải thiện detection delay và diễn tập fallback/quota. Action item đề xuất: SRE owner review độ trễ phát hiện trong 7 ngày; platform owner test fallback với quota chung trong 14 ngày; observability owner xây dashboard model/tenant/error budget trong 14 ngày. Chủ sở hữu và hạn là đề xuất, không phải sự kiện thật.

## Kiểm chứng và giới hạn thực nghiệm

- 5/5 smoke test starter PASS; 4 nhóm unit check bổ sung cho policy tham khảo PASS (log `reference/v3/hook_unit_checks.log` trong ZIP V3). Không chứng minh mọi interleaving breaker hay race admission.
- 8/8 frozen hashes và tất cả submission/results gốc byte-identical so với ZIP V2. 5/5 JSON V3 fingerprint policy đúng; fingerprint alerts đúng. Policy SHA256 `3baf0b68c006089d1d4f3c284373cb285d03f53421d7fd750ae3c9faaa6fb70d`; alerts SHA256 `8d55b5b8f946a154197e114f7d32d1babc9a396869ca7714e39752919ea281af`.
- Các ngưỡng đo chính R2–R5 và baseline mẫu PASS trong lượt V3; không cam kết điểm giảng viên hay production SLO. Rate limit vẫn chưa cải thiện success so với starter. Các phép đo V2/V3 là một lần mỗi cấu hình.
- Lượt kiểm tra `labkit` của bản gốc trước khi nhập cấu hình V3 còn 25 placeholder trong REPORT.md. Chưa có bằng chứng về lượt kiểm tra `labkit` cuối cùng sau khi cập nhật báo cáo. Việc đạt các ngưỡng benchmark không đồng nghĩa với việc đáp ứng toàn bộ quy định nộp bài.

## Ghi chú dùng AI

ChatGPT hỗ trợ xây dựng policy, luật cảnh báo, các thí nghiệm tham khảo và bản báo cáo V3 trên Linux. Codex hỗ trợ tích hợp cấu hình, kiểm tra checksum, chạy lại harness trên Windows và ghi nhận kết quả. Các số liệu Windows được sinh từ harness trong các lượt chạy thực tế và có thể đối chiếu với các tệp trong `results/`. Phần phân tích phân biệt kết quả Windows với số liệu tham khảo Linux. Việc sử dụng AI cần được đối chiếu với quy định `RULES.md` của bài lab.
