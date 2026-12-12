# Báo cáo cá nhân · Day26 Release gate — PhamTuanCuong-2A202603584

> Các mục ghi **[BỔ SUNG]** cần bạn tự điền (ảnh chụp, link PR) sau khi push GitHub.

## 1. Thông tin

- Họ tên: Phạm Tuấn Cường
- MSSV (trùng `student.yaml`): 2A202603584
- Link repository: https://github.com/Ptuancuong/K5-Track2-DAY26-PhamTuanCuong-2A202603584-LLMOps-AgentOps-Release-Observability
- Dataset version: `ds-948bc60738` (n = 20 ticket)
- Hệ điều hành / Python: Windows 11 / Python 3.12.10

## 2. CP1 — Trace agent ADK

- Script `python src/part1_adk_tracing.py` chạy hết cả 4 example; trace id điểm số (Example 4, `adk-request`): `e3a29a1e43b3e441bff9f085832e9fa8`.
- Example 1 (span tool), Example 2 (`hello-agent-request`, tag `google-adk`/`cookbook`, metadata `example=named-trace`), Example 3 (`research-pipeline`): **[BỔ SUNG trace id + ảnh từ Langfuse, lọc user = 2A202603584]**.
- Vì sao Example 2 phải dùng `run_async()`: `propagate_attributes` đặt trace name/tag/metadata vào OTel context của luồng hiện tại. `runner.run()` đồng bộ chạy agent ở thread/event loop khác nên context không được kế thừa, các attribute không gắn vào span. `run_async()` chạy trong cùng context async nên span nhận được attribute.

## 3. CP2 — Release unit và baseline

- Digest v1: `sha256:417e8368e80dc27a`.
- Digest gồm `model`, `params`, `prompt`, `tools` (các trường quyết định hành vi). `name`, `description`, `commit_message` không nằm trong digest vì đổi mô tả không đổi hành vi, và không nên tạo version mới. Digest dùng JSON chuẩn hóa (sort key) nên không phụ thuộc thứ tự key.
- Baseline v1 (`submission/reports/eval-v1-417e8368.json`): score 76.7% (category 80.0%, priority 75.0%, escalate 75.0%), json_valid 95.0%, tool_error 0%, p95 1084 ms, cost/item $0.000065.
- Field yếu nhất: priority và escalate (cùng 75%), prompt v1 không có luật priority/escalate. Trace minh họa priority sai (v1 trả P3):
  - T005, trace `bfc868da39794316e9d4dafaaf7c83ea`: đơn tủ lạnh mini trễ 5 ngày bị gán P3, escalate=false.
  - T021, trace `d9bfbf2ecfbeb04db11b5642bb4f1214`: hang_hong bị gán P3.
  - (thêm T033, trace `34076701dca67aeac74eae1b2eccaae7`)
- Sửa `v1.yaml` sau khi đăng ký: digest tính lại sẽ khác digest trong registry nên `eval --label production` và `release` từ chối chạy. Đúng, vì version là bất biến để rollback khôi phục đúng thứ đã chạy. **[Chưa thử trực tiếp; nếu muốn có bằng chứng, hãy sửa tạm 1 ký tự trong `v1.yaml`, chạy `eval --label production`, chụp lỗi rồi hoàn tác.]**

## 4. CP3 — Eval gate

- INCONCLUSIVE: `gate --baseline eval-v1-417e8368.json --candidate eval-v1-limit10.json` → `candidate n=10 < min_samples=15`. Log: `submission/evidence/cp3-gate-inconclusive.txt`.
- Bundle `scratch/v1-temp.yaml` (v1 với temperature 0.9): score 66.7% (từ 76.7%) → **FAIL**, check `score_drop` = 0.1000 > 0.02; 4 check còn lại đạt (json_valid 0.95, p95 ratio 1.0, cost ratio 1.0). Log: `submission/evidence/cp3-gate-scratch.txt`.
- INCONCLUSIVE ≠ FAIL: FAIL là có đủ bằng chứng và bản mới tệ hơn; INCONCLUSIVE là chưa đủ bằng chứng để kết luận (mẫu ít, judge chấm chưa đủ). Không được coi là PASS vì nếu thiếu dữ liệu mà cho qua thì gate vô nghĩa.
- `score_drop` so baseline vì chất lượng "đủ tốt" phụ thuộc mức hiện tại: với v2 baseline 86.7%, tụt xuống 80% vẫn có thể trên ngưỡng tuyệt đối nhưng là regression 6.7 điểm.

## 5. CP4 — Candidate và phát hành

- `v2.yaml`: thêm luật P1/P2/P3, luật `escalate`, một ví dụ vào prompt và hạ temperature 0.2 → 0.1, nhắm vào priority/escalate yếu ở CP2.

| Metric | v1 | v2 |
|---|---|---|
| score | 76.7% | 86.7% |
| category / priority / escalate | 80 / 75 / 75 | 80 / 95 / 85 |
| p95 latency | 1084 ms | 1151 ms |
| cost / item | $0.000065 | $0.000090 |

- Đánh đổi: p95 ×1.06 (giới hạn 1.3), cost ×1.38 (giới hạn 2.0) do prompt dài hơn. Cả hai trong policy.
- Release `paused` (`--judge-timeout 0.3`, judge_coverage 55% < 90%): `rel-a643d3e619`. Release `promoted`: `rel-ba9f363869`. Evidence: `submission/reports/rel-*.json`.
- So sánh trace v1 vs v2 cùng ticket: T005 v1 `bfc868da39794316e9d4dafaaf7c83ea` (priority sai) vs v2 `9648c781e4b4678f3e02f3329089622f` (đúng); T021 v1 `d9bfbf2ecfbeb04db11b5642bb4f1214` vs v2 `8d54c567c478e3ce134161fe11aa4056`.
- Link PR check xanh: **[BỔ SUNG]**

## 6. CP5 — Báo cáo sự cố hotfix

- **Timeline** (UTC, 2026-12-12): 16:32:38 gate chặn hotfix (`rel-d47e5bafc2`, BLOCKED) → 16:32:48 override do Sales ép (`rel-aa2b1605a9`, OVERRIDE-PROMOTED, ticket INC-2603) → eval production thấy regression → 16:32:54 rollback về v2 (`rel-3506e57c6f`, ticket INC-2604).
- **Thay đổi hotfix** (`diff` với v2): chỉ `params.temperature` 0.1 → 1.3 (commit message: "Tăng độ sáng tạo cho phần summary gửi khách").
- **Nguyên nhân gốc:** temperature 1.3 làm mô hình sai nhiều và hỏng JSON. Metric v3: score 66.7% (−20 điểm), category 60%, priority 70%, escalate 70%, json_valid 85%. Trace JSON hỏng: T008 `46e715ef3fac006f138c383492725b01`, T011 `6fa418854d8550f1d58b3d2edddee6ae`, T049 `253d50321efdecb2ebb6e37533cbd149` (output thiếu dấu ngoặc kép ở `"priority": P2"`). Trace sai category: T015 `49febcfdbf64ed3b4d662af0e7ab2add`, T018 `960c2637c96f441456819a84b579c11e`. Check gate hỏng: `json_valid_rate` 0.85 < 0.95 và `score_drop` 0.20 > 0.02.
- **Nếu policy chỉ có ngưỡng tuyệt đối:** với bundle này vẫn bị bắt, vì json_valid 0.85 < 0.95. Nhưng `score_drop` là check duy nhất bắt được tụt chất lượng khi JSON còn hợp lệ: ví dụ với temperature thấp hơn (như scratch 0.9: json_valid 0.95 đạt, score tụt 10 điểm) thì chỉ `score_drop` chặn. Không có ngưỡng tuyệt đối nào cho score, nên không thể bắt.
- **Override:** reason "Sales yêu cầu lên ngay…", ticket INC-2603. Kiểm soát: tên override nằm trong `allowed_overrides`, bắt buộc reason + ticket, ghi audit, nên có người phê duyệt thứ hai, giới hạn thời gian và tự động tạo ticket rollback/kiểm tra sau.
- **Rollback:** `python src/run.py rollback --to-version 2 --reason ... --ticket INC-2604`; chỉ dời nhãn `production` (vài giây, audit 16:32:54), không build/deploy lại và không chạy eval, nên nhanh hơn rollback code.
- **Phòng ngừa:** bắt buộc review hai người cho thay đổi `params`; thêm canary + analyzer; cảnh báo khi production dùng bundle có gate không PASS.
- Link PR check đỏ: **[BỔ SUNG]**

## 7. Bonus

- B1 — Canary: `tests/test_my_canary.py` kiểm tra session giữ cohort khi tăng % và `abort` drain session canary, session mới về stable. Hash theo session_id ổn định chưa đủ vì nếu mỗi lượt đánh giá lại theo tỉ lệ hiện tại, session có bucket nằm giữa tỉ lệ cũ và mới sẽ đổi bundle giữa chừng; phải gán một lần.
- B2 — Drift: PSI = 1.8419 → `drift` (> 0.2). Cao điểm nhiều hoan_tien/khac (10% mỗi loại, trong khi dữ liệu thường 0%) và hang_hong giảm 30% → 5%. Production v2 trên dữ liệu peak (`eval-v2-peak.json`, dataset `ds-2aa39b2021`): score 90.0% (cat 85, pri 90, esc 95) so với 86.7% trên dữ liệu thường; tức drift đầu vào làm metric đổi dù bundle không đổi. Ngưỡng cảnh báo đề xuất: PSI > 0.2 kéo dài nhiều cửa sổ liên tiếp rồi mới báo động, để tránh báo giả do một ngày bất thường; kết hợp theo dõi score theo cohort.

## 8. Khó khăn và cách xử lý

- Key đầu tiên điền nhầm vào `.env.example` (file được git theo dõi): đã chép sang `.env` và khôi phục `.env.example` về bản gốc để không lộ key.

## 9. Tự đánh giá

- **[BỔ SUNG theo RUBRIC.md]**

## 10. Tài liệu tham khảo

- Slide Day26, Langfuse Cookbook "Observability for Google ADK".
- Công cụ AI: Claude Code, hỗ trợ viết code TODO CP1–CP4, bonus, thiết kế v2 và soạn báo cáo; số liệu lấy từ lần chạy của chính tôi.
