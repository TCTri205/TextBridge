# Quality Assurance and Testing Strategy V2.1

---

## Purpose

**Mục đích**: Thiết lập các chốt chặn đảm bảo chất lượng (QA gates) cho phiên bản V2.1 MVP nhằm đảm bảo tính toàn vẹn của ánh xạ (mapping integrity), hiệu suất xử lý trên CPU và sự nhất quán trong ngữ nghĩa của các cảnh báo/lỗi.

## Scope

**Phạm vi**: Bao gồm các giai đoạn xử lý AI, các giao ước API, hành vi frontend, chuẩn hóa bộ chuyển đổi (adapter normalization) và các tiêu chí quyết định phát hành (go/no-go criteria).

## Technical Decisions

**Quyết định kỹ thuật**:

- Tính toàn vẹn của ánh xạ (Mapping integrity) là chốt chặn quan trọng số 1.
- Các chỉ số hiệu năng bắt buộc phải được đo lường trên cấu hình CPU cơ bản 8GB.
- Phân tách rõ ràng giữa các bài kiểm thử bắt buộc cho MVP và các bài kiểm thử sau giai đoạn MVP.
- Bắt buộc kiểm thử stale snapshot patch conflict (`baseSnapshotId`) cho frontend/backend integration.

## Open Questions

**Câu hỏi mở**: Các câu hỏi còn mở liên quan benchmark noise, gate threshold, sample sizing, hoặc release scoring được theo dõi tại [../09_Execution_Governance/Open_Questions_and_Decision_Log.md](../09_Execution_Governance/Open_Questions_and_Decision_Log.md).

## Dependencies

**Phụ thuộc**:

- [Evaluation_Datasets.md](Evaluation_Datasets.md)
- [MVP_Hardening_Decisions.md](../02_Architecture/MVP_Hardening_Decisions.md)
- [Enums_and_Error_Registry.md](../04_API_Contracts/Enums_and_Error_Registry.md)
- [Schemas.md](../04_API_Contracts/Schemas.md)


---

## 1. MVP Safety Gates (Chốt chặn an toàn bắt buộc cho MVP)

1. Tỷ lệ phân tích điểm neo (Anchor parse) thành công đạt 100% trên bộ dữ liệu kiểm thử chính thức.
2. Tỷ lệ ánh xạ (Mapping) thành công đạt 100% đối với các điểm neo hợp lệ.
3. Độ trễ E2E (p95) dưới 15 giây mỗi trang trên cấu hình CPU 8GB.
4. Tỷ lệ văn bản tràn không được xử lý (Overflow unresolved) dưới 5%.
5. Kết quả đầu ra phải mang tính tất định (Deterministic) trên cùng một dữ liệu đầu vào và cấu hình theo ngữ nghĩa nghiệp vụ (mapping/fallback/warning/error/metadata).
6. Ngữ nghĩa của cảnh báo/lỗi không được sai lệch so với danh sách đăng ký chuẩn (registry).
7. MVP Fit Scorecard: không có hạng mục nào dưới `3.5/5` và điểm trung bình tổng phải đạt `>= 4.2/5`.

---

## 1.1 MVP Test Tiers (Phân tầng bộ kiểm thử cho MVP)

### Tier 1 - Release blockers (Bắt buộc trước Go-Live)

1. Anchor/mapping integrity suites.
2. Stage budget và E2E p95 trên baseline CPU 8GB.
3. Determinism semantic suite + deterministic manifest completeness.
4. Race/lease/idempotency suite.
5. Memory pressure/OOM safety suite.

### Tier 2 - Recommended before scale (Khuyến nghị trước khi scale)

1. Mở rộng golden-set theo thêm biến thể ngôn ngữ/layout trong 2 domain MVP.
2. Failure injection sâu hơn cho queue/storage/network multi-fault.
3. Benchmark dài hạn theo P99 và noise patterns.

### Tier 3 - Post-MVP

1. Pixel-level visual regression diện rộng đa môi trường.
2. Advanced typography fidelity suites (full RTL/vertical/curved).
3. Deep inpaint quality suites production-wide.

### 1.2 Canonical Gate Traceability (Ánh xạ gate về nguồn chuẩn)

1. Lifecycle/idempotency/lease semantics -> [Data_Flow_and_States.md](../02_Architecture/Data_Flow_and_States.md), [openapi.md](../04_API_Contracts/openapi.md).
2. Stage policy, budget, và deterministic manifest requirements -> [Four_Stage_Pipeline_V2.md](../05_AI_Engines/Four_Stage_Pipeline_V2.md).
3. Public warning/error/state taxonomy -> [Enums_and_Error_Registry.md](../04_API_Contracts/Enums_and_Error_Registry.md), [Schemas.md](../04_API_Contracts/Schemas.md).
4. Runtime vận hành và release checklist -> [Deployment.md](../07_Infrastructure_DevOps/Deployment.md).
5. Risk posture và hard blockers theo release -> [Stack_Risk_Register_MVP.md](../07_Infrastructure_DevOps/Stack_Risk_Register_MVP.md).

---

## 2. Stage Test Matrix (Ma trận kiểm thử theo giai đoạn)

| Giai đoạn (Stage) | Chỉ số (Metric) | Ngưỡng đạt (Threshold) |
| :--- | :--- | :--- |
| Trích xuất (Extraction) | Chất lượng đa giác | IoU > 0.85 |
| Bố cục/Ánh xạ (Layout/Mapping) | Toàn vẹn điểm neo | 100% ánh xạ điểm neo hợp lệ |
| Xóa/Phục hồi (Erase/Inpaint) | Tỷ lệ lỗi hình ảnh | < 5% lỗi đường nối (seam artifacts) nhìn thấy được |
| Kết xuất (Render) | Thành công khớp văn bản | > 98% các khối có thể kết xuất |

**Ngân sách hiệu năng bắt buộc theo stage (Mandatory stage budgets)**:

- Stage 1 - Extraction: p95 `<= 3000 ms`
- Stage 2 - Layout/Mapping + Validator: p95 `<= 2000 ms`
- Stage 3 - Erase/Inpaint: p95 `<= 5000 ms`
- Stage 4 - Render/Composition: p95 `<= 4000 ms`
- Queue/I-O/Orchestration overhead: p95 `<= 1000 ms`
- E2E tổng: p95 `<= 15000 ms`

Nguồn chuẩn ngân sách: [Four_Stage_Pipeline_V2.md](../05_AI_Engines/Four_Stage_Pipeline_V2.md) (Single Source of Truth).

Nếu bất kỳ stage nào vượt ngân sách trong 2 lần benchmark liên tiếp trên cấu hình CPU 8GB, build phải bị chặn ở mức No-Go.

---

## 3. Must-have Test Suites (Các bộ kiểm thử bắt buộc)

### A. Anchor Validator Suite (Kiểm tra bộ xác thực điểm neo)

- Điểm neo bị thiếu (Missing anchors) -> Trả lỗi `ERROR_MAPPING_FAILED`
- Điểm neo trùng lặp (Duplicate anchors) -> Trả lỗi `ERROR_MAPPING_FAILED`
- Điểm neo mồ côi (Orphan anchors) -> Trả lỗi `ERROR_MAPPING_FAILED`
- Kiểm tra deterministic sort -> cùng input phải cho cùng `readingOrder` và cùng `block_id` ordering ở mọi lần chạy.
- Kiểm tra line clustering -> pass nếu sai lệch gom dòng <= 1% trên fixture chuẩn của từng domain.
- Kiểm tra Manga/Webtoon reading order gate -> chỉ dùng `readingOrder` từ extraction khi `readingOrderConfidence >= 0.70`; thấp hơn ngưỡng phải fallback heuristic ổn định.
- Kiểm tra deterministic validator report ordering -> `missingAnchors`, `duplicateAnchors`, `orphanAnchors` phải được report theo `block_id asc` trên cùng input.

### B. Adapter Fidelity Suite (Kiểm tra độ trung thực của bộ chuyển đổi)

- Cấu trúc dữ liệu không hợp lệ -> Trả lỗi `ERROR_PROVIDER_PAYLOAD_INVALID`
- Thông tin định vị không hợp lệ -> Trả lỗi `ERROR_PROVIDER_GROUNDING_INVALID`
- Thiếu kích thước trang -> Trả lỗi `ERROR_PROVIDER_PAGE_DIMENSIONS_MISSING`
- Chuẩn hóa điểm neo thất bại -> Trả lỗi `ERROR_ANCHOR_NORMALIZATION_FAILED`

### C. Render Safety Suite (Kiểm tra an toàn kết xuất)

- Tràn văn bản chưa xử lý -> Phát cảnh báo `WARN_OVERFLOW_UNRESOLVED`
- Tràn văn bản nghiêm trọng -> Trả lỗi `ERROR_RENDER_OVERFLOW`
- Cơ chế dự phòng cho nền phức tạp -> Phát cảnh báo `WARN_COMPLEX_BG`
- Cơ chế dự phòng thất bại -> Trả lỗi `ERROR_INPAINT_COMPLEXITY`
- Kiểm tra adaptive dilation -> giá trị mask dilation phải nằm trong khoảng `[3,8]` px theo policy MVP.
- Kiểm tra dilation kernel -> implementation phải dùng `MORPH_ELLIPSE` theo spec MVP.
- Kiểm tra measurement ring -> `edge_density`, `local_variance`, `color_entropy` phải dùng cùng `measurement_ring` theo policy MVP.
- Kiểm tra deterministic radius map -> với `d=3..8`, `INPAINT_TELEA` và `INPAINT_NS` phải cho đúng bucket radius theo policy MVP.
- Kiểm tra seam check -> `R_in=3px`, `R_out=3px`, `seam_score > 0.22` phải kích hoạt fallback tiếp theo nếu có.
- Kiểm tra fallback chain dải giữa -> `0.35 <= complexity < 0.65` phải có thể đi tới `TELEA -> NS -> SOLID_PATCH` khi seam fail liên tiếp.
- Kiểm tra boundary threshold -> các fixture gần ngưỡng `0.35` và `0.65` phải chọn nhánh bảo thủ cao hơn một cách ổn định theo telemetry nội bộ.
- Kiểm tra Manga high-density rule -> khi `text_block_count_on_page >= 12`, policy dilation sensitivity phải tăng `+1` theo domain profile.
- Kiểm tra escalation -> nếu `SOLID_PATCH` áp dụng trên hơn `30%` số block `TEXT` của trang thì phải nâng thành `ERROR_INPAINT_COMPLEXITY`.

**Tham chiếu chuẩn**:

- Flow API/state cho overflow: `../04_API_Contracts/openapi.md` mục `Edit-to-Render Overflow Sequence` và `../02_Architecture/Data_Flow_and_States.md` mục `1.1`.
- Ví dụ payload warning/error: `../04_API_Contracts/Schemas.md` mục `Overflow Response Examples`.

### D. Determinism Suite (Kiểm tra tính tất định)

- Đảm bảo cùng một đầu vào/cấu hình sẽ cho ra quyết định mapping nhất quán, quyết định fallback nhất quán, mã cảnh báo/lỗi nhất quán và metadata công việc nhất quán.
- Không yêu cầu ảnh đầu ra phải đồng nhất tuyệt đối từng pixel giữa các môi trường runtime khác nhau nếu vẫn đạt cùng ngữ nghĩa nghiệp vụ.
- Bắt buộc kiểm tra stability của telemetry semantics: `fallback_applied`, `fallback_reason`, `solid_patch_block_ratio` không được drift giữa các lần chạy cùng cấu hình.
- Bắt buộc kiểm tra `deterministic_manifest` đầy đủ trường version/fingerprint cho mọi run thuộc release candidate.
- Nếu manifest đổi (`provider/model/policy/algo/runtime`), phải có baseline mới và đối chiếu semantic parity có kiểm soát.
- Bắt buộc kiểm tra `layoutPolicyVersion` khi đổi `readingOrderConfidence` gate hoặc validator ordering.
- Bắt buộc kiểm tra `inpaintPolicyVersion` khi đổi ROI/ring definition, seam formula, radius map hoặc threshold boundary handling.
- Semantic pass criterion: cùng input + cùng manifest -> phải giữ nguyên mapping/fallback/warning/error/job terminal semantics; sai khác pixel nhỏ không tự động fail nếu semantic parity còn nguyên.

### E. Race, Lease, and Idempotency Suite (Kiểm thử race/lease/idempotency)

- Double-submit cùng `Idempotency-Key` + cùng payload trong cùng scope nghiệp vụ phải trả cùng `job_id`.
- Double-submit cùng `Idempotency-Key` + khác payload phải trả `ERROR_IDEMPOTENCY_CONFLICT`.
- Đồng thời nhiều request render cho cùng document: DB/API phải chặn tạo hơn một active job `PENDING|RUNNING`.
- Khi document đã có active job và request mới không thuộc idempotent replay hợp lệ -> trả `ERROR_RENDER_ALREADY_IN_PROGRESS`.
- Lease timeout + reaper reclaim: worker cũ không được phép ghi đè trạng thái/kết quả sau khi mất quyền sở hữu.
- Heartbeat sai `worker_lease_token` hoặc `claim_version` phải bị từ chối.

### E1. Snapshot Conflict and Multi-Tab Safety Suite (Kiểm thử conflict snapshot và multi-tab)

- `PATCH /layout` với `baseSnapshotId` stale phải trả `ERROR_SNAPSHOT_CONFLICT`.
- `ERROR_SNAPSHOT_CONFLICT` response phải chứa `expectedSnapshotId`, `providedBaseSnapshotId`, `latestSnapshotId`.
- Multi-tab scenario: tab A lưu trước, tab B gửi patch từ snapshot cũ -> tab B bị reject conflict, không được overwrite silent.
- Khi snapshot chuyển `LOCKED` do render vừa bắt đầu, patch từ draft cũ phải bị reject theo semantics conflict/read-only.
- Sau conflict, luồng refresh + merge cục bộ phải tạo snapshot mới hợp lệ và không làm mất audit chain.

### E2. Polling Backpressure and Server Hints Suite

- `GET /v2/jobs/{jobId}` khi trả `Retry-After` thì client phải dùng giá trị header làm lần poll kế tiếp.
- Khi không có `Retry-After`, client được fallback về cadence local theo policy frontend.
- Khi backend tăng `Retry-After` dưới queue pressure, client không được tăng dồn request trái với server hint.
- Dù có backpressure hint, UI vẫn phải phản ánh đúng terminal transition của job (`COMPLETED`/`FAILED`) trong giới hạn UX cho phép.

### F. Memory Pressure and OOM Safety Suite (Kiểm thử áp lực bộ nhớ)

- Fixture số block cao: hệ thống phải giữ đúng ngữ nghĩa mapping/validator và degrade theo policy bảo thủ.
- Khi `memory_pressure=true` hoặc `budget_pressure=true`, fallback path phải ổn định giữa các lần chạy cùng cấu hình.
- Không được retry vô hạn khi near-OOM/OOM; phải dừng đúng ngưỡng retry profile.
- Kiểm tra `worker_peak_rss_mb`, `artifact_bytes_inflight`, `oom_near_miss_count` được ghi đầy đủ cho run benchmark.
- Kiểm tra lifecycle artifact: không tăng bộ nhớ không giới hạn theo số block trên cùng một trang.
- Khi vượt ngưỡng near-OOM, worker phải bật soft circuit breaker, ngừng nhận job mới và graceful recycle sau khi hoàn tất job hiện tại.

### G. Security and Callback Integrity Suite (Kiểm thử bảo mật và callback)

- Webhook signature invalid -> request bị từ chối.
- Webhook timestamp ngoài cửa sổ cho phép -> request bị từ chối (anti-replay).
- Idempotency cùng key nhưng khác payload -> `ERROR_IDEMPOTENCY_CONFLICT`.
- Verify không rò rỉ raw provider payload trong plain logs.

### G1. Role-Based Projection Safety Suite

- Caller role thường không nhận `operatorMetadata` trong `RenderJobV2`.
- Caller role `OPERATOR` nhận được `operatorMetadata` dạng telemetry-safe summary.
- `operatorMetadata` không được chứa raw provider payload, lease token hoặc thông tin bí mật vận hành.

---

## 4. E2E Scenarios (Các kịch bản kiểm thử đầu cuối)

1. Quy trình chuẩn: Phân tích -> Chỉnh sửa -> Kết xuất thành công.
2. Người dùng vô tình xóa điểm neo và hệ thống ngăn chặn quy trình kết xuất.
3. Quản lý bản ghi đa phiên bản và đảm bảo kết xuất đúng phiên bản được chọn.
4. Đảm bảo khối hình ảnh từ nhà cung cấp vẫn không thể chỉnh sửa.
5. Kích hoạt cơ chế dự phòng khi gặp nền phức tạp.
6. Người dùng sửa một block nhỏ -> hệ thống chỉ recompute block bị ảnh hưởng và vùng lân cận, không rerun full page.
7. Hai lần chạy cùng snapshot + cùng cấu hình -> cho ra cùng `warnings`, `errors`, `fallbackReason` và `validator_report`.
8. Hai worker tranh chấp reclaim cùng một job -> chỉ owner hợp lệ cuối cùng được phép ghi kết quả terminal.
9. Trang mật độ block cao trên profile 8GB -> không OOM vô hạn, không phát sinh duplicate completion.
10. Multi-tab editing cùng document -> stale tab không ghi đè được snapshot mới hơn; UX hiển thị conflict rõ ràng.
11. Document đang có active render job -> request render mới cùng payload/idempotency scope trả cùng `job_id`; request khác payload trả `ERROR_RENDER_ALREADY_IN_PROGRESS`.

---

## 4.1 Golden-Set Minimum for MVP (Tối thiểu bộ dữ liệu chuẩn cho MVP)

1. Domain `UI`: tối thiểu 20 trang đại diện.
2. Domain `MANGA`: tối thiểu 20 trang đại diện.
3. Tối thiểu 10 fixtures biên ngưỡng cho Stage 3 (`0.35 +/- 0.02`, `0.65 +/- 0.02`) và overflow fit policy.
4. Mỗi release candidate phải chạy full Tier 1 trên toàn bộ golden-set tối thiểu.

Lưu ý: Golden-set tối thiểu phuc vu validation semantic va regression; khong thay the workload mo rong cho gate capacity `G-09`.

## 4.2 RC Capacity Workload Expansion Protocol (Mo rong workload cho gate capacity)

1. Gate `G-09` bat buoc workload tong `>= 200 pages` tren 2 domain (`UI`, `MANGA`), bao gom golden-set + bo mo rong.
2. Bo mo rong co the tao tu fixture variants co kiem soat (noise/size/layout classes) hoac sampled production-like dataset da redaction.
3. Ty le domain khuyen nghi cho run RC: `UI 40-60%`, `MANGA 40-60%`; khong domain nao duoi `30%` tong trang.
4. Moi run capacity phai cong bo seed/version cua bo mo rong de dam bao reproducibility.
5. Ket qua capacity khong hop le neu chi chay tren golden-set toi thieu 40 trang ma khong dat workload `>= 200 pages`.

---

## 5. Go / No-Go Checklist (Danh mục điều kiện phát hành)

- [ ] Tất cả các chốt chặn bắt buộc (mandatory gates) đều đạt.
- [ ] Không còn sự sai lệch về trạng thái/mã lỗi/cảnh báo giữa các tài liệu.
- [ ] Không còn lỗi nghiêm trọng (blocker bug) trong quy trình xác thực và kết xuất.
- [ ] Hiệu suất và độ tin cậy đạt mức cơ sở quy định cho bản phát hành.
- [ ] `determinism_regression_count = 0` trên bộ Eval-V2.
- [ ] MVP Fit Scorecard đạt ngưỡng `min >= 3.5`, `avg >= 4.2`.
- [ ] Race/lease/idempotency suite pass cho luồng submit-claim-reclaim-complete.
- [ ] Memory pressure/OOM safety suite pass trên profile CPU 8GB.
