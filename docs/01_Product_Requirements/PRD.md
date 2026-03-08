# Product Requirements Document (PRD) V2.1

---

## Purpose

**Mục đích**: Định vị TextBridge V2.1 MVP là nền tảng thay thế văn bản trực quan có cấu trúc (Structured Visual Text Replacement) với định hướng đảm bảo tính toàn vẹn của ánh xạ (mapping integrity) ở mức cao, ưu tiên vận hành trên CPU (CPU-first) và duy trì các giao ước dữ liệu (contracts) ổn định.

## Scope

**Phạm vi**: Giai đoạn MVP tập trung vào hai lĩnh vực chính: ảnh chụp màn hình giao diện (UI Screenshots) và Truyện tranh/Manga/Webtoon, hỗ trợ đầy đủ quy trình xoay vòng từ định dạng Markdown đến kết xuất hình ảnh (round-trip markdown-to-render).

## Technical Decisions

**Quyết định kỹ thuật**:

- Ưu tiên tính toàn vẹn của ánh xạ (mapping integrity) trước khi tối ưu hóa độ chân thực về mặt hình ảnh (visual fidelity) ở mức cao.
- Duy trì cấu hình cơ sở (baseline) sử dụng CPU 8GB để tối ưu chi phí và khả năng triển khai linh hoạt.
- Quy trình làm việc xoay quanh snapshot (snapshot-centric) với chuỗi kiểm thử (audit chain) lưu trữ trong 7 năm.
- Ranh giới dữ liệu từ các nhà cung cấp (provider payload boundary) được xử lý tách biệt trong tầng adapter nội bộ.
- `PATCH /layout` bắt buộc có `baseSnapshotId` để chặn stale overwrite giữa các session/tab.
- Mỗi document chỉ được có tối đa một active render job trong tập `PENDING|RUNNING`.

## Open Questions

**Câu hỏi mở**: Các câu hỏi còn mở liên quan scope, threshold, hoặc release fit được theo dõi tập trung tại [../09_Execution_Governance/Open_Questions_and_Decision_Log.md](../09_Execution_Governance/Open_Questions_and_Decision_Log.md).

## Dependencies

**Phụ thuộc**:

- [Four_Stage_Pipeline_V2.md](../05_AI_Engines/Four_Stage_Pipeline_V2.md)
- [MVP_Hardening_Decisions.md](../02_Architecture/MVP_Hardening_Decisions.md)
- [openapi.md](../04_API_Contracts/openapi.md)
- [Schemas.md](../04_API_Contracts/Schemas.md)
- [Quality_Assurance.md](../08_Testing_QA/Quality_Assurance.md)
- [Data_Flow_and_States.md](../02_Architecture/Data_Flow_and_States.md)
- [Database_Schema.md](../03_Database_Design/Database_Schema.md)


**Cross-reference implementation notes (MVP, bắt buộc theo dõi)**:

- Thuật toán Stage 2/3 và policy fallback/determinism: xem [Four_Stage_Pipeline_V2.md](../05_AI_Engines/Four_Stage_Pipeline_V2.md) (mục Stage 2, Stage 3, Performance/Cache/Telemetry).
- Quyết định hardening MVP theo nhóm Mandatory/Simplified/Deferred: xem [MVP_Hardening_Decisions.md](../02_Architecture/MVP_Hardening_Decisions.md).
- Ngân sách p95 theo stage và test gates chi tiết: xem [Quality_Assurance.md](../08_Testing_QA/Quality_Assurance.md) (mục Stage Test Matrix và Must-have Test Suites).
- Retry profile chuẩn hóa và consistency rules: xem [Data_Flow_and_States.md](../02_Architecture/Data_Flow_and_States.md) (mục Failure and Retry Semantics).
- Cache lifecycle/index/retention chi tiết: xem [Database_Schema.md](../03_Database_Design/Database_Schema.md) (mục processing cache và retention).
- Idempotency scope, lease ownership/reclaim và stale-completion guard: xem [openapi.md](../04_API_Contracts/openapi.md) (mục Idempotency/Lifecycle và Lease Ownership).
- Snapshot stale-write protection (`baseSnapshotId`) và active render conflict semantics: xem [openapi.md](../04_API_Contracts/openapi.md) và [Schemas.md](../04_API_Contracts/Schemas.md).

---

## 1. Product Goals (MVP) (Mục tiêu sản phẩm)

1. **Mapping Integrity (Tính toàn vẹn ánh xạ)**: Đảm bảo 100% các điểm neo (anchors) hợp lệ được ánh xạ chính xác về đúng các khối văn bản (blocks).
2. **Fast Interactive Editing (Chỉnh sửa tương tác nhanh)**: Cho phép xem trước kết quả nhanh chóng trên cấu hình CPU cơ sở.
3. **Visual Coherence (Tính nhất quán trực quan)**: Xóa văn bản cũ và kết xuất văn bản mới mà không làm phá vỡ bố cục (layout) chính của hình ảnh.
4. **Auditability (Khả năng kiểm thử)**: Lưu trữ đầy đủ lịch sử thay đổi của snapshot, các phiên bản (revision) và trạng thái chuyển đổi công việc (job transitions).
5. **Contract Stability (Giao ước ổn định)**: Duy trì cấu trúc dữ liệu public (public schema) ổn định ngay cả khi các nhà cung cấp dịch vụ bên ngoài có sự thay đổi.

---

## 1.1 MVP Decision Principles (Nguyên tắc ra quyết định cho MVP)

1. Ưu tiên tính đúng đắn của mapping/validator và tính nhất quán nghiệp vụ cao hơn độ chân thực hình ảnh tuyệt đối.
2. Determinism cho MVP được hiểu là **semantic determinism**: cùng input + config phải cho cùng mapping, fallback decision, warning/error semantics, và metadata cốt lõi.
3. MVP chỉ cam kết trong phạm vi đầu vào đã được khóa (bounded input envelope), không hứa xử lý hoàn hảo mọi layout/script phức tạp.
4. Reliability hardening ở mức tối thiểu là một phần của MVP, không phải hạng mục phụ sau cùng.

---

## 2. KPI Targets (Chỉ số KPI mục tiêu)

| Chỉ số (Metric) | Mục tiêu MVP (Target) | Ghi chú (Note) |
| :--- | :--- | :--- |
| Tỷ lệ ánh xạ thành công | 100% (điểm neo hợp lệ) | Chốt chặn an toàn bắt buộc |
| Tỷ lệ trích xuất điểm neo | 100% | Không bị hỏng/thiếu/trùng lặp/mồ côi |
| Tỷ lệ tràn văn bản chưa xử lý | < 5% | Dựa trên bộ dữ liệu Eval-V2 |
| Độ trễ E2E (p95) | < 15 giây/trang | Trên cấu hình CPU 8GB cơ sở |
| Tính tất định đầu ra | 100% theo ngữ nghĩa nghiệp vụ | So khớp mapping/fallback/warning/error/metadata |
| Tỷ lệ người dùng chấp nhận | > 85% | Áp dụng cho các lĩnh vực UI và Manga |

**Ngưỡng release scorecard bắt buộc (MVP)**:

- Không có hạng mục nào dưới `3.5/5`.
- Điểm trung bình toàn scorecard phải đạt `>= 4.2/5`.
- Quy ước chấm điểm: cho phép bước `0.5` trên thang `1..5` để scorecard phản ánh mức độ readiness trung gian.

---

## 2.1 MVP Operating Envelope (Biên vận hành cam kết cho MVP)

1. Domain hỗ trợ chính thức: `UI` và `MANGA`.
2. Script/layout ưu tiên: Latin, tiếng Việt có dấu, và CJK ngang cơ bản.
3. Các trường hợp full RTL, vertical text, curved text, hoặc perspective warp phức tạp không nằm trong product promise của MVP.
4. Với đầu vào vượt envelope, hệ thống được phép degrade có kiểm soát bằng warning/failure semantics chuẩn thay vì cố đảm bảo chất lượng tuyệt đối.

---

## 3. MVP In-Scope (Phạm vi MVP)

1. Quy trình xử lý (pipeline) 4 giai đoạn ưu tiên CPU.
2. Trình soạn thảo Markdown sử dụng các điểm neo chuẩn (canonical anchors).
3. Vòng đời Snapshot: `DRAFT -> LOCKED -> ARCHIVED`.
4. Chốt chặn kiểm tra (Validator gate) bắt buộc trước khi kết xuất.
5. Danh mục các cảnh báo/lỗi (taxonomy) được chuẩn hóa.
6. Render idempotency hardening theo scope chuẩn (`workspace + endpoint + actor + request_hash`).
7. Lease ownership/reclaim safety với `worker_lease_token` + `claim_version`.
8. Worker memory safety guardrails cho baseline CPU 8GB (`worker_concurrency=1`, `queue_prefetch=1`, thread caps, OOM-safe retry semantics).
9. Snapshot stale-write protection qua `baseSnapshotId` + conflict contract `ERROR_SNAPSHOT_CONFLICT`.
10. Single-active-render-job semantics (`PENDING|RUNNING`) + conflict contract `ERROR_RENDER_ALREADY_IN_PROGRESS`.

Mọi hạng mục hardening trong phạm vi MVP phải được diễn giải nhất quán theo [MVP_Hardening_Decisions.md](../02_Architecture/MVP_Hardening_Decisions.md).

---

## 4. Explicitly Deferred (Các hạng mục tạm hoãn)

1. Tự động nhận diện bộ phông chữ (Font family classification).
2. Suy luận đầy đủ về nét chữ (stroke) và bóng đổ (shadow).
3. Các kỹ thuật uốn cong văn bản nâng cao (Advanced curved text warping).
4. Sử dụng mô hình Deep Inpaint làm cấu hình mặc định.

---

## 4.1 MVP Non-Goals (Các mục tiêu không thuộc MVP)

1. Không tối ưu để đạt pixel-perfect consistency giữa mọi môi trường runtime.
2. Không tối ưu để bao phủ mọi hệ chữ/phương thức dàn chữ nâng cao trong release đầu tiên.
3. Không biến hạ tầng MVP thành một nền tảng enterprise compliance đầy đủ nếu chưa phải yêu cầu phát hành hiện tại.

---

## 5. Release Guardrails (Rào chắn phát hành)

1. Không phát hành nếu tỷ lệ ánh xạ thành công < 100% trên các điểm neo hợp lệ.
2. Không phát hành nếu có sự sai lệch (drift) về trạng thái/lỗi/cảnh báo giữa các tài liệu.
3. Không phát hành nếu chỉ số p95 > 15 giây trên cấu hình CPU 8GB.
4. Không phát hành nếu các bài kiểm tra tính tất định (deterministic checks) thất bại.
5. Không phát hành nếu tài liệu canonical bị lệch nhau về KPI/SLO/state/warning/error contracts.
6. Không phát hành nếu thiếu `deterministic_manifest` cho release workloads.
7. Không phát hành nếu race/lease/idempotency suite thất bại.
8. Không phát hành nếu memory pressure/OOM safety suite thất bại trên baseline CPU 8GB.
9. Không phát hành nếu stale snapshot patch không bị chặn theo contract `ERROR_SNAPSHOT_CONFLICT`.
10. Không phát hành nếu vi phạm invariant single-active-render-job (`PENDING|RUNNING`) hoặc sai semantics `ERROR_RENDER_ALREADY_IN_PROGRESS`.
