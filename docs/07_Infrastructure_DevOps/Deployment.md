# Environment and Deployment V2.1

---

## Purpose

**Mục đích**: Chốt cấu hình triển khai phiên bản V2.1 theo định hướng ưu tiên CPU cho MVP, đi kèm hệ thống đo lường (telemetry) đầy đủ và các rào chắn vận hành an toàn.

## Scope

**Phạm vi**: Gồm các hồ sơ Kubernetes, chính sách hàng đợi/thử lại (queue/retry policies), khả năng quan sát (observability), thời gian lưu trữ dữ liệu (storage retention) và các tài liệu hướng dẫn vận hành khi phát hành (release runbooks).

## Technical Decisions

**Quyết định kỹ thuật**:

- Cấu hình cơ sở cho worker: 2 vCPU, 8GB RAM.
- Phân tách lớp API (API tier) và lớp xử lý (worker tier).
- Bắt buộc phải có các chỉ số đo lường theo từng giai đoạn xử lý (stage-based metrics).

## Open Questions

**Câu hỏi mở**: Các câu hỏi còn mở liên quan runtime profile, rollout threshold, rollback authority, hoặc environment tuning được theo dõi tại [../09_Execution_Governance/Open_Questions_and_Decision_Log.md](../09_Execution_Governance/Open_Questions_and_Decision_Log.md).

## Dependencies

**Phụ thuộc**:

- [System_Overview.md](../02_Architecture/System_Overview.md)
- [Data_Flow_and_States.md](../02_Architecture/Data_Flow_and_States.md)
- [Quality_Assurance.md](../08_Testing_QA/Quality_Assurance.md)


---

## 1. Operating Profiles (Hồ sơ vận hành)

| Hồ sơ (Profile) | Tài nguyên (Resource) | Khối lượng công việc (Workloads) |
| :--- | :--- | :--- |
| Baseline CPU | 2 vCPU / 8GB RAM | Phân tích + Bố cục + Phục hồi + Kết xuất |
| Optional GPU | 4 vCPU / 16GB + GPU | Các tác vụ độ trung thực cao sau giai đoạn MVP |

---

## 2. Service Topology (Cấu trúc dịch vụ)

1. **Lớp API** (xử lý đồng bộ cho `/v2/`).
2. **Lớp Worker** (xử lý phân tích/bộ chuyển đổi/kết xuất).
3. **Lớp Dữ liệu** (PostgreSQL, Redis, bộ điều phối hàng đợi, lưu trữ đối tượng).

### 2.1 API vs Worker Operational Boundary

1. Lớp API chỉ xử lý contract validation, auth/workspace guard, idempotency scope checks và enqueue orchestration.
2. Lớp API không thực thi Stage 3-4 trong request thread.
3. Lớp worker sở hữu toàn bộ xử lý nặng (`parse/normalize/inpaint/render`) và telemetry theo stage.
4. Khi áp lực hàng đợi tăng, hệ thống giảm tải qua queue/backpressure policy thay vì chuyển xử lý nặng sang API thread.

---

## 3. Queue and Retry Policies (Chính sách hàng đợi và thử lại)

1. Lỗi xác thực (Validation errors) -> Không thử lại.
2. Lỗi hệ thống hoặc lỗi tạm thời (System/transient errors) -> Thử lại có giới hạn.
3. Chống trùng lặp (Idempotency) dựa trên `Idempotency-Key` kết hợp cùng mã băm của dữ liệu yêu cầu.
4. Chỉ cho phép duy nhất một công việc kết xuất đang chạy (`RUNNING`) cho mỗi tài liệu.
5. Worker reclaim phải dựa trên lease ownership hợp lệ; stale worker không được phép ghi terminal state.

### 3.1 Worker Resource Guardrails (Rào chắn tài nguyên worker)

1. Profile baseline 8GB bắt buộc pin:
   - `worker_concurrency = 1`
   - `queue_prefetch = 1`
   - Thread caps của thư viện CV/runtime theo release profile.
2. Worker phải có memory ceiling nội bộ và cảnh báo sớm trước OOM.
3. Khi vượt ngưỡng pressure, pipeline phải chuyển sang nhánh degrade bảo thủ theo spec AI pipeline; không tăng song song để bù trễ.
4. Chính sách restart/OOM phải đảm bảo không tạo retry loop vô hạn và không tạo duplicate completion.

### 3.2 Queue Pressure Operations (Vận hành khi áp lực hàng đợi tăng)

1. Theo dõi đồng thời `queue depth` và `queue age`; chỉ nhìn `depth` là chưa đủ để kết luận pressure.
2. Nếu `queue age` tăng liên tục, ưu tiên scale worker pool theo policy vận hành thay vì nới thread trong cùng profile 8GB.
3. Retry phải tuân thủ profile canonical, không cho phép burst retry tự do làm khuếch đại tải.
4. Dù pressure cao, vẫn phải giữ invariant single-active-render-job/document (`PENDING|RUNNING`) và lease ownership fencing.

### 3.3 Soft Circuit Breaker for Near-OOM (Ngắt mạch mềm khi gần OOM)

1. Khi `worker_peak_rss_mb` vượt ngưỡng cảnh báo nội bộ (khuyến nghị 85% memory budget profile), worker phải bật chế độ soft circuit breaker.
2. Trong soft circuit breaker, worker không nhận thêm job mới từ queue cho đến khi áp lực bộ nhớ về mức an toàn.
3. Worker phải ưu tiên hoàn tất job hiện tại theo degrade path bảo thủ; không được hủy ngang gây mất nhất quán lifecycle.
4. Sau khi hoàn tất job hiện tại, worker phải graceful shutdown/recycle theo runbook để giải phóng phân mảnh bộ nhớ và nhường chỗ instance mới.
5. Toàn bộ quyết định breaker phải ghi telemetry/audit: `memory_pressure`, `budget_pressure`, `job_id`, `claim_version`, `decision`.
6. Cơ chế này không thay đổi semantics retry/idempotency/lease; stale completion vẫn bị chặn bằng ownership fencing.

---

## 4. SLO and Metrics (Chỉ số cam kết dịch vụ và đo lường)

### Hiệu suất (Performance)

- Nguồn chuẩn duy nhất cho stage budgets: [Four_Stage_Pipeline_V2.md](../05_AI_Engines/Four_Stage_Pipeline_V2.md) (mục 6).
- Stage 1 - Extraction p95 `<= 3000 ms`.
- Stage 2 - Layout/Mapping + Validator p95 `<= 2000 ms`.
- Stage 3 - Erase/Inpaint p95 `<= 5000 ms`.
- Stage 4 - Render/Composition p95 `<= 4000 ms`.
- Queue/I-O/Orchestration overhead p95 `<= 1000 ms`.
- E2E p95 `<= 15000 ms`.

### Chất lượng và Độ tin cậy (Quality/Reliability)

- Tỷ lệ ánh xạ thành công (`mapping_success_rate`) = 100% (đối với điểm neo hợp lệ).
- Tỷ lệ tràn văn bản chưa xử lý (`overflow_unresolved_rate`) < 5%.
- Theo dõi tỷ lệ chuẩn hóa bộ chuyển đổi thất bại (`adapter_normalization_fail_rate`).
- Số lượng lỗi hồi quy về tính tất định (`determinism_regression_count`) = 0 cho bản phát hành (đánh giá theo quyết định mapping/fallback, mã cảnh báo-lỗi và metadata công việc).
- Theo dõi `worker_peak_rss_mb`, `artifact_bytes_inflight`, `oom_near_miss_count`, `idempotency_conflict_rate`, `job_reclaim_count`.

---

## 5. Storage and Compliance (Lưu trữ và Tuân thủ)

1. Các tạo tác kiểm thử (bản ghi/phiên bản chỉnh sửa/siêu dữ liệu công việc) được lưu trữ trong 7 năm.
2. Các tạo tác vận hành có thời gian sống (TTL) từ 30-90 ngày.
3. Không ghi nhật ký nội dung thô đầy đủ từ nhà cung cấp vào các tệp nhật ký văn bản thuần (plain logs).

### 5.2 Orphan and Failed Upload Cleanup Policy

1. Đối tượng upload mồ côi hoặc thất bại trước khi vào snapshot chain phải có TTL dọn dẹp mặc định 24 giờ.
2. Cleanup job phải ghi audit tối thiểu: `workspace_id`, `actor_id`, `object_key`, `reason`, `deleted_at`.
3. Compliance override có thể kéo dài TTL nhưng phải có owner + policy reference rõ ràng.

### 5.1 Database and Cache Operations Notes

1. Pool kết nối DB phải được giới hạn theo từng replica API để tránh bão hòa tài nguyên PostgreSQL.
2. Đường polling trạng thái job nóng nên ưu tiên cache ngắn hạn ở Redis theo policy nhất quán với lifecycle DB.
3. Các luồng claim/reclaim/heartbeat phải tối ưu transaction ngắn để giảm lock contention.

---

## 6. Release Checklist (Ops) (Danh mục kiểm tra vận hành khi phát hành)

- [ ] Thiết lập cảnh báo cho các trường hợp: lỗi ánh xạ, lỗi kết xuất, hàng đợi bị dồn ứ quá mức.
- [ ] Kích hoạt các quy tắc vòng đời (lifecycle rules) cho hệ thống lưu trữ đối tượng.
- [ ] Hoàn thiện tài liệu hướng dẫn (Runbook) cho các kịch bản lỗi `ERROR_MAPPING_FAILED`, `ERROR_INPAINT_COMPLEXITY`.
- [ ] Hoàn tất kiểm thử năng lực (Capacity test) trên hồ sơ CPU cơ sở.
- [ ] Bật cơ chế lease + heartbeat + timeout reaper để tránh job `RUNNING` bị treo vô thời hạn.
- [ ] Cấu hình webhook verification bằng chữ ký HMAC + cửa sổ thời gian chống replay.
- [ ] Pin `worker_concurrency`, `queue_prefetch`, thread caps cho profile CPU 8GB.
- [ ] Bật cảnh báo cho peak memory, reclaim conflicts và idempotency conflicts.
- [ ] Cấu hình và diễn tập soft circuit breaker near-OOM (pause consume + graceful recycle).
- [ ] Bật cleanup rule 24h cho orphan/failed uploads và kiểm tra audit trail.

---

## 7. Determinism and Runtime Drift Controls

1. Mỗi job phải ghi `deterministic_manifest` và chuyển tiếp vào audit log.
2. Khi đổi provider/model/algo/policy version, bắt buộc chạy semantic regression suite trước phát hành.
3. Chỉ số `determinism_regression_count` phải bằng 0 cho release Go.
4. Khi đổi `layoutPolicyVersion`, bắt buộc chạy regression cho `readingOrderConfidence` gate và deterministic validator ordering.
5. Khi đổi `inpaintPolicyVersion`, bắt buộc chạy regression cho ROI/ring definition, seam formula, radius map theo `d`, complexity boundary handling và fallback chain.
6. Runtime release candidate phải pin OpenCV/runtime fingerprint trong CI để giảm semantic drift giữa các môi trường.
