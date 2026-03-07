# Four-Stage Pipeline V2.1 (MVP)

---

## Purpose

**Mục đích**: Đặc tả quy trình xử lý (pipeline) 4 giai đoạn cho TextBridge V2.1 MVP với định hướng ưu tiên CPU (CPU-first), đảm bảo tính toàn vẹn của ánh xạ (mapping integrity) làm ưu tiên hàng đầu và sẵn sàng khả năng mở rộng sau giai đoạn MVP.

## Scope

**Phạm vi**: Áp dụng cho các khâu phân tích (parse), chuẩn hóa bố cục (layout normalization), xóa/phục hồi nền (erase/inpaint), kết xuất/hợp thành (render/composition) và các chốt chặn chất lượng (quality gates) liên quan.

## Technical Decisions

**Quyết định kỹ thuật**:

- Sử dụng đa giác (polygon) làm định dạng hình học chuẩn, không chỉ giới hạn ở khung bao (bounding-box).
- Quy trình xoay vòng Markdown (Markdown round-trip) sử dụng các điểm neo chuẩn (canonical anchor) theo định dạng `[Text]{#block_id}`.
- Cấu hình cơ sở (Baseline) sử dụng CPU 8GB, phục hồi nền bằng thuật toán Telea/NS và cơ chế dự phòng (fallback).
- Bổ sung `Policy Engine` tinh gọn để điều phối các cơ chế dự phòng và đảm bảo tính nhất quán trong ngữ nghĩa cảnh báo/lỗi.

## Open Questions

**Câu hỏi mở**: Các câu hỏi còn mở liên quan stage budget, policy threshold, hoặc deterministic manifest requirements được theo dõi tại [../09_Execution_Governance/Open_Questions_and_Decision_Log.md](../09_Execution_Governance/Open_Questions_and_Decision_Log.md).

## Dependencies

**Phụ thuộc**:

- [Schemas.md](../04_API_Contracts/Schemas.md)
- [MVP_Hardening_Decisions.md](../02_Architecture/MVP_Hardening_Decisions.md)
- [Enums_and_Error_Registry.md](../04_API_Contracts/Enums_and_Error_Registry.md)
- [Quality_Assurance.md](../08_Testing_QA/Quality_Assurance.md)


---

## 1. Pipeline Overview (Tổng quan quy trình)

1. **Extraction (Trích xuất)**: Trích xuất thông tin hình học, văn bản và độ tin cậy.
2. **Layout/Normalization (Chuẩn hóa bố cục)**: Chuyển đổi thành các khối chuẩn (canonical blocks) và các điểm neo markdown.
3. **Erase/Inpaint (Xóa và phục hồi nền)**: Xóa văn bản cũ và phục hồi vùng nền bên dưới.
4. **Render/Composition (Kết xuất và hợp thành)**: Vẽ văn bản mới theo vùng đa giác và quy tắc khớp văn bản (fit policy).

Bổ sung tầng **Policy Engine** để:

- Thực thi các chốt chặn kiểm tra (validator gate) trước khi xóa/kết xuất.
- Lựa chọn cơ chế dự phòng dựa trên độ phức tạp của nền.
- Chốt đầu ra cảnh báo/lỗi một cách nhất quán.

---

## 2. Stage 1: Extraction (Giai đoạn 1: Trích xuất)

**Đầu vào (Input)**:

- Ảnh gốc, hoặc kết quả OCR từ các nhà cung cấp bên thứ ba hoặc engine nội bộ.

**Đầu ra tối thiểu (Output)**:

- `polygon`, `boundingBox`, `confidence`, `angle`, `rawText`, `blockType`.

**Yêu cầu MVP (MVP requirements)**:

1. Sử dụng đa giác (polygon) làm định dạng hình học chính.
2. Nếu nguồn dữ liệu chỉ cung cấp khung bao chuẩn hóa (normalized box), hệ thống sẽ suy luận ra đa giác hình chữ nhật và phát cảnh báo `WARN_RECTANGULAR_POLYGON_INFERRED`.
3. Góc xoay (`angle`) cần được tính toán ổn định (khuyến nghị sử dụng thuật toán min-area rectangle để giảm nhiễu).

---

## 3. Stage 2: Layout -> Markdown (Bridge Stage)

**Mục tiêu (Objectives)**:

- Chuyển đổi kết quả trích xuất thành mảng `BlockV2[]` chuẩn và tài liệu `LayoutDocumentV2`.

**Kỹ thuật trong MVP (MVP Techniques)**:

1. Nhóm dòng/đoạn văn bản bằng thuật toán heuristic nhẹ (dựa trên khoảng cách và căn lề).
2. Thứ tự đọc mặc định từ trái sang phải, từ trên xuống dưới cho domain UI; với Manga/Webtoon ưu tiên thứ tự từ engine trích xuất khi `readingOrderConfidence >= 0.70`, nếu không thì quay về heuristic mặc định theo domain.
3. Ràng buộc điểm neo bắt buộc theo định dạng `[Text]{#block_id}`.
4. Chốt chặn kiểm tra (Validator gate) bắt buộc trước khi kết xuất:
   - Kiểm tra thiếu điểm neo (missing anchors).
   - Kiểm tra trùng lặp điểm neo (duplicate anchors).
   - Kiểm tra điểm neo mồ côi (orphan anchors).
5. Nếu ánh xạ thất bại -> Trả về lỗi `ERROR_MAPPING_FAILED` và dừng quy trình kết xuất.

**Yêu cầu ổn định `block_id` cho MVP**:

- `block_id` phải ổn định với cùng một đầu vào đã chuẩn hóa và cùng `deterministic_manifest`.
- Không được sinh `block_id` chỉ dựa trên thứ tự runtime không ổn định của provider chunks.
- Nếu thuật toán sinh `block_id` thay đổi theo cách có thể làm đổi anchor identity, bắt buộc bump version canonical liên quan và chạy semantic regression suite.

**Đặc tả thuật toán bắt buộc (Deterministic algorithm spec for MVP)**:

1. **Tiền xử lý khối (`TEXT` only)**:
   - Chuẩn hóa hệ tọa độ về pixel tuyệt đối theo kích thước trang.
   - Tính `h_med` (median height của các khối `TEXT` hợp lệ) để làm thước đo chuẩn cho ngưỡng khoảng cách.
2. **Line clustering (gom dòng)**:
   - Hai khối `A`, `B` cùng dòng nếu thỏa đồng thời:
     - UI domain: `abs(centerY_A - centerY_B) <= 0.35 * h_med`
     - Manga/Webtoon domain: `abs(centerY_A - centerY_B) <= 0.40 * h_med`
     - `vertical_overlap_ratio(A, B) >= 0.45`
   - Với trường hợp góc nghiêng cao (`abs(angle) > 20`):
     - UI domain: tăng ngưỡng `centerY` lên `0.50 * h_med`.
     - Manga/Webtoon domain: tăng ngưỡng `centerY` lên `0.55 * h_med`.
3. **Paragraph grouping (gom đoạn)**:
   - Hai line kề nhau được gộp cùng đoạn nếu:
      - `line_gap <= 0.80 * h_med`
      - `left_edge_delta <= 0.60 * h_med` với UI domain.
   - Với Manga/Webtoon: ưu tiên thứ tự/nhóm từ extraction engine khi `readingOrder` có mặt và `readingOrderConfidence >= 0.70`; nếu thiếu hoặc thấp hơn ngưỡng thì dùng heuristic của domain MANGA.
4. **Reading order resolution (thứ tự đọc)**:
   - UI domain: sort theo `(top asc, left asc, block_id asc)`.
   - Manga/Webtoon domain: dùng thứ tự từ extraction khi `readingOrderConfidence >= 0.70`; nếu tie, thiếu hoặc thấp hơn ngưỡng thì fallback `(top asc, left desc, block_id asc)`.
5. **Anchor generation and mapping**:
   - Mỗi block `TEXT` tạo đúng một anchor theo mẫu `[Text]{#block_id}`.
   - Bắt buộc kiểm tra 1-1 mapping giữa `anchors[]` và tập block `TEXT` trước khi cho phép render.
   - Khi phát hiện nhiều lỗi anchor cùng lúc, hệ thống phải tổng hợp và report theo `block_id` tăng dần trong từng nhóm `missingAnchors`, `duplicateAnchors`, `orphanAnchors`.
6. **Deterministic tie-break rule**:
   - Mọi sort phải có tie-break cuối cùng bằng `block_id` tăng dần để tránh sai khác giữa các môi trường runtime.
7. **Validator evaluation order**:
   - Anchor validator phải chạy theo thứ tự `block_id asc` trên tập block `TEXT` đã chuẩn hóa.
   - Nếu có nhiều điều kiện vi phạm trong cùng một snapshot, quyết định chặn render vẫn phải giữ thứ tự tổng hợp lỗi ổn định theo `block_id asc` để tránh drift ngữ nghĩa giữa các lần chạy.

**Các lỗi chuẩn hóa từ Adapter của nhà cung cấp**:

- `ERROR_PROVIDER_PAYLOAD_INVALID`
- `ERROR_PROVIDER_GROUNDING_INVALID`
- `ERROR_PROVIDER_PAGE_DIMENSIONS_MISSING`
- `ERROR_ANCHOR_NORMALIZATION_FAILED`

---

## 4. Stage 3: Erase/Inpaint (Giai đoạn 3: Xóa và phục hồi nền)

**Chiến lược MVP (MVP Strategy)**:

1. Tạo mặt nạ (mask) từ đa giác kết hợp với giãn nở (dilation) thích ứng (khoảng 3-6 px tùy thuộc vào kích thước văn bản).
2. Các chế độ ưu tiên:
   - `INPAINT_TELEA`
   - `INPAINT_NS`
3. Nếu nền quá phức tạp:
   - Phát cảnh báo `WARN_COMPLEX_BG`.
   - Áp dụng chuỗi dự phòng tất định theo thứ tự `INPAINT_TELEA -> INPAINT_NS -> SOLID_PATCH`.
   - Nếu đã dùng `SOLID_PATCH` và vẫn hoàn tất được render, giữ ở mức cảnh báo (không nâng cấp lỗi).
4. Chỉ trả về lỗi `ERROR_INPAINT_COMPLEXITY` khi toàn bộ chuỗi dự phòng đều không tạo được vùng nền tối thiểu để tiếp tục kết xuất.

**Đặc tả thuật toán bắt buộc (Deterministic inpaint policy for MVP)**:

1. **Adaptive mask dilation**:
   - Tính `s = sqrt(polygon_area_px)`.
   - Dilation cơ sở: `d = clamp(round(0.06 * s), 3, 8)`.
   - Nếu `confidence < 0.65` hoặc `strokeHint` không xác định: tăng `d` thêm `+1` (tối đa 8).
   - Kernel dilation bắt buộc cho MVP: `MORPH_ELLIPSE`.
2. **Background complexity score** (ước lượng nhanh, CPU-friendly):
   - `complexity = 0.5 * edge_density + 0.3 * local_variance + 0.2 * color_entropy`.
   - Chuẩn hóa score trong `[0,1]`.
   - Tất cả sub-metric phải được đo trên `measurement_ring`, không đo trực tiếp trong lõi polygon chứa text cũ.
   - Định nghĩa ROI đo bắt buộc:
     - `roi_outer_margin_px = max(d, 6)`
     - `measurement_ring = dilate(polygon_mask, roi_outer_margin_px) - dilate(polygon_mask, d)`
   - `edge_density`, `local_variance`, `color_entropy` phải dùng cùng một `measurement_ring` để tránh drift giữa các implementation.
3. **Fallback selection thresholds**:
   - Các ngưỡng trong mục này là baseline cho domain UI; với domain MANGA phải áp dụng ngưỡng theo bảng Domain Profiles (mục 6.3).
   - `complexity < 0.35`: chạy `INPAINT_TELEA`.
   - `0.35 <= complexity < 0.65`: chạy `INPAINT_TELEA`; nếu seam artifacts vượt ngưỡng thì chạy `INPAINT_NS`; nếu vẫn vượt ngưỡng thì fallback `SOLID_PATCH`.
   - `complexity >= 0.65`: chạy `INPAINT_NS` trước; nếu seam artifacts vượt ngưỡng thì fallback `SOLID_PATCH`.
   - Nếu `complexity` nằm trong vùng biên `0.35 +/- 0.02` hoặc `0.65 +/- 0.02`, hệ thống phải chọn nhánh bảo thủ cao hơn và ghi telemetry nội bộ `threshold_boundary=true` để phục vụ regression analysis.
4. **Deterministic inpaint radius**:
   - `INPAINT_RADIUS` phải được suy ra tất định từ `d`, không nhận từ runtime heuristic động.
   - Ánh xạ bắt buộc cho `INPAINT_TELEA`:
     - `d in [3,4]` -> `radius = 2`
     - `d in [5,6]` -> `radius = 3`
     - `d in [7,8]` -> `radius = 4`
   - Ánh xạ bắt buộc cho `INPAINT_NS`:
     - `d in [3,5]` -> `radius = 2`
     - `d in [6,8]` -> `radius = 3`
   - Ràng buộc:
     - `TELEA radius` luôn nằm trong `[2,4]`
     - `NS radius` luôn nằm trong `[2,3]`
   - Không dùng công thức tuyến tính liên tục theo `d` trong MVP để tránh drift quyết định fallback ở vùng biên.
5. **Seam artifact check**:
   - Mỗi lần chạy `INPAINT_TELEA` hoặc `INPAINT_NS` phải được kiểm tra seam trước khi chốt output của block.
   - Định nghĩa ring kiểm tra bắt buộc:
     - `R_in = 3px` bên trong biên mask sau inpaint
     - `R_out = 3px` bên ngoài biên mask sau inpaint
   - Tính trên grayscale đã chuẩn hóa:
     - `delta_mu = abs(mean(R_in) - mean(R_out)) / 255`
     - `delta_sig = abs(std(R_in) - std(R_out)) / 128`
     - `delta_edge = abs(edge_density(R_in) - edge_density(R_out))`
     - `seam_score = 0.45 * delta_mu + 0.25 * delta_sig + 0.30 * delta_edge`
   - `seam_score > 0.22` được coi là seam fail.
   - Seam check phải được chạy lại sau mỗi bước fallback trong cùng block.
6. **Escalation rule**:
   - Giữ `WARN_COMPLEX_BG` nếu fallback hoàn tất và block vẫn render được.
   - Nâng cấp `ERROR_INPAINT_COMPLEXITY` khi một trong hai điều kiện xảy ra:
      - Không tạo được vùng nền tối thiểu sau khi chạy hết chuỗi fallback.
      - `SOLID_PATCH` phải áp dụng trên hơn `30%` số block `TEXT` của một trang.
7. **Stage budget guard**:
   - Nếu `elapsed_stage3_ms > 0.8 * stage3_budget_ms`, hệ thống được phép chuyển các block còn lại sang `SOLID_PATCH` để bảo vệ p95 latency.
   - Quyết định này phải được log trong telemetry nội bộ dưới dạng `budget_pressure=true`; không phát sinh warning công khai mới trong MVP.

**Lưu ý (Note)**:

- Đây là chiến lược ưu tiên CPU; các mô hình học sâu nặng sẽ được xem xét sau giai đoạn MVP.

---

## 4.1 MVP Input and Support Envelope (Biên đầu vào và hỗ trợ của MVP)

1. MVP chỉ hỗ trợ chính thức hai domain: `UI` và `MANGA`.
2. Script/layout ưu tiên: Latin, tiếng Việt có dấu, và CJK ngang cơ bản.
3. Các trường hợp full RTL, vertical text, curved text, hoặc phối cảnh chữ phức tạp được xem là ngoài product promise của MVP.
4. Với input vượt envelope, hệ thống được phép degrade có kiểm soát qua fallback/warning/error semantics chuẩn.

---

## 5. Stage 4: Render/Composition (Giai đoạn 4: Kết xuất và hợp thành)

**Quy tắc khớp văn bản MVP (Text fit policy)**:

1. Duy trì cỡ chữ gốc nếu điều kiện cho phép.
2. Tự động xuống dòng (wrap) theo biên của đa giác.
3. Thu nhỏ cỡ chữ trong ngưỡng cho phép.
4. Nếu vẫn không khớp:
   - Phát cảnh báo `WARN_OVERFLOW_UNRESOLVED` nếu tiến trình vẫn hoàn tất được.
   - Trả về lỗi `ERROR_RENDER_OVERFLOW` nếu không thể tiếp tục kết xuất.

**Ràng buộc kết xuất (Render constraints)**:

- Chỉ các khối loại `TEXT` mới được phép thay thế.
- Căn lề affine dựa trên thông số góc xoay `angle`.
- Lấy mẫu màu sắc từ vùng văn bản nội bộ để tránh lấy nhầm màu của đường viền.

---

## 6. Performance and Incremental Processing (Hiệu năng và xử lý lũy tiến)

**Nguồn chuẩn duy nhất cho ngân sách hiệu năng (Single Source of Truth - bắt buộc)**:

- Bảng ngân sách p95 trong mục này là nguồn chuẩn duy nhất cho V2.1 MVP.
- Mọi tài liệu khác (Architecture/QA/Deployment) phải tham chiếu cùng các ngưỡng tại đây, không tự định nghĩa ngưỡng mới.
- Nếu có thay đổi ngân sách, bắt buộc cập nhật đồng bộ toàn bộ docs phụ thuộc trong cùng một PR.

**Chỉ số KPI cơ sở (Baseline KPI)**:

- Chỉ số p95 cho luồng E2E dưới 15 giây mỗi trang trên cấu hình CPU 8GB.
- Ngân sách p95 theo stage phải được giữ trong tổng <= 14 giây để chừa biên cho hàng đợi/I-O và điều phối.

**Ngân sách p95 theo giai đoạn (Stage budget - bắt buộc theo dõi)**:

| Stage | p95 Budget (ms) | Ghi chú |
| :--- | :--- | :--- |
| Stage 1 - Extraction | <= 3000 | Bao gồm chuẩn hóa polygon/angle |
| Stage 2 - Layout/Mapping | <= 2000 | Bao gồm validator gate |
| Stage 3 - Erase/Inpaint | <= 5000 | Bao gồm fallback chain |
| Stage 4 - Render/Composition | <= 4000 | Bao gồm fit policy |

Tổng ngân sách stage: `<= 14000 ms`, phần còn lại dành cho queue/I-O/orchestration.

**Quy tắc ngân sách E2E chuẩn hóa**:

- Queue/I-O/orchestration overhead p95: `<= 1000 ms`.
- E2E p95 tổng: `<= 15000 ms` (14s stage + 1s overhead).

**Tối ưu hóa MVP bắt buộc (MVP optimization)**:

1. Tính toán lại lũy tiến (Incremental recompute) theo từng khối khi người dùng chỉnh sửa.
2. Lưu trữ đệm (cache) cho mặt nạ/kết quả phục hồi trung gian theo `snapshot_id` và `block_id`.
3. Tách biệt chế độ xem trước `preview mode` (tốc độ nhanh) và chế độ xuất bản `export mode` (chất lượng cao).

**Quy tắc cache/invalidation tối thiểu cho MVP**:

1. Cache key chuẩn: `snapshot_id:block_id:render_mode:quality_mode:artifact_type:algo_version`.
2. Invalidate block-level khi `newText` hoặc `styleOverrides` đổi trên chính block đó.
3. Invalidate neighborhood (khối lân cận) theo công thức tất định:
   - Xét tập neighbor `N` là các block `TEXT` khác block đang sửa, cùng trang.
   - Với mỗi `n in N`, tính `overlap_ratio_n = area(polygon_new_edited_block intersect polygon_n) / area(polygon_n)`.
   - Nếu `overlap_ratio_n > 0.15` thì `n` bị invalidate.
   - Nếu một block thỏa nhiều điều kiện invalidate, lý do được ghi theo thứ tự ưu tiên ổn định: `SELF_EDIT` -> `NEIGHBOR_OVERLAP` -> `POLICY_VERSION_MISMATCH`.
   - Danh sách block invalidated phải được sắp theo `block_id asc` trước khi đưa vào pipeline để tránh drift giữa runtime.
4. TTL khuyến nghị:
   - Preview artifacts: 24 giờ.
   - Export artifacts: 72 giờ.
5. Khi đổi `algo_version`, bắt buộc bỏ qua cache cũ để tránh drift kết quả.
6. Khi đổi `layoutPolicyVersion` hoặc `inpaintPolicyVersion`, artifact phụ thuộc policy phải bị bỏ qua tương đương đổi `algo_version`.

**MVP-friendly simplifications (Rút gọn phù hợp MVP)**:

1. Determinism đánh giá theo semantic parity, không dùng pixel-perfect output làm release blocker.
2. Domain differences chỉ được đóng gói qua `domain profile` phiên bản hóa, không mở rộng thành nhiều engine chuyên biệt trong MVP.
3. Inpaint tiếp tục ưu tiên Telea/NS/SOLID_PATCH theo chuỗi fallback tất định; deep inpaint không phải nhánh mặc định của MVP.

**Telemetry bắt buộc cho tối ưu hiệu năng**:

- `stage_latency_ms{stage}`
- `fallback_applied_rate`
- `solid_patch_block_ratio`
- `cache_hit_rate{artifact_type}`
- `anchor_validator_fail_rate`
- `threshold_boundary_rate`
- `budget_pressure_rate`
- `worker_peak_rss_mb`
- `artifact_bytes_inflight`
- `cache_eviction_count`
- `oom_near_miss_count`

### 6.2 Worker Memory Safety Guardrails (Bảo vệ bộ nhớ worker cho MVP)

MVP bắt buộc có guardrails tài nguyên để ngăn tràn bộ nhớ và giữ p95 ổn định trên cấu hình CPU 8GB.

1. **Worker profile lock (bắt buộc trên baseline 8GB)**:
   - `worker_concurrency = 1`
   - `queue_prefetch = 1`
   - Thread caps của thư viện CV phải được pin theo profile phát hành.
2. **Memory budget theo job**:
   - Mỗi job có `memory_budget_mb` cố định theo profile.
   - Nếu `artifact_bytes_inflight` hoặc `worker_peak_rss_mb` vượt ngưỡng cảnh báo nội bộ, pipeline phải chuyển sang nhánh bảo thủ trước khi OOM.
3. **Deterministic degrade path dưới áp lực bộ nhớ/budget**:
   - Không đổi ngữ nghĩa validator/mapping.
   - Stage 3 được phép tăng mức fallback bảo thủ cho các block còn lại theo thứ tự `block_id asc`.
   - Mọi quyết định degrade phải ghi telemetry `budget_pressure=true` hoặc `memory_pressure=true`.
4. **Artifact lifecycle trong RAM**:
   - Không giữ đồng thời nhiều bản full-resolution không cần thiết của cùng trang.
   - Mask/intermediate buffer phải giải phóng ngay sau khi block hoàn tất, trừ artifact được phép cache.
   - Cache write phải tôn trọng byte quota theo workspace để tránh noisy-neighbor.
5. **OOM-safe retry semantics**:
   - Nếu có dấu hiệu near-OOM, lần retry tiếp theo phải dùng profile bảo thủ hơn.
   - Nếu vẫn OOM sau số lần retry tối đa theo policy, job chuyển `FAILED`; không retry vô hạn.

---

## 6.3 Domain Profiles for Deterministic Tuning (Hồ sơ domain cho hiệu chỉnh tất định)

MVP giữ cùng thuật toán Stage 2/3, chỉ cho phép khác biệt ở cấu hình theo domain để giảm drift:

| Config Group | UI Screenshot | Manga/Webtoon |
| :--- | :--- | :--- |
| Stage 2 reading order priority | Heuristic `(top asc, left asc, block_id asc)` | Ưu tiên `readingOrder` từ extraction khi `readingOrderConfidence >= 0.70`, fallback heuristic |
| Stage 2 line clustering centerY factor | 0.35 (0.50 khi nghiêng cao) | 0.40 (0.55 khi nghiêng cao) |
| Stage 3 complexity thresholds | `<0.35`, `<0.65`, `>=0.65` | `<0.30`, `<0.60`, `>=0.60` |
| Stage 3 mask dilation sensitivity | Chuẩn | Tăng +1 khi `text_block_count_on_page >= 12` |

**Quy tắc MVP**:

1. Domain profile phải được đóng gói thành cấu hình phiên bản hóa, không hardcode rải rác.
2. Cùng `domain_profile + algo_version + policy_versions` phải cho cùng quyết định ngữ nghĩa nghiệp vụ.
3. Không mở rộng thêm domain mới ngoài `UI` và `MANGA` trong MVP.
4. Mọi thay đổi liên quan tới `readingOrderConfidence` gate hoặc validator ordering phải bump `layoutPolicyVersion`.
5. Mọi thay đổi liên quan tới ROI/ring definition, seam check, radius map, threshold boundary hoặc stage budget guard phải bump `inpaintPolicyVersion`.

---

## 7. Acceptance Criteria (MVP) (Tiêu chí nghiệm thu)

1. Tỷ lệ ánh xạ thành công đạt 100% đối với các điểm neo hợp lệ.
2. Kiểm tra bộ phân tích điểm neo (Anchor parse validator) đạt 100% trên bộ dữ liệu kiểm thử chính thức.
3. Tỷ lệ tràn văn bản không giải quyết được (Overflow unresolved) dưới 5% trên bộ dữ liệu Eval-V2.
4. Kết quả đầu ra có tính tất định (deterministic) về ánh xạ, quyết định fallback, mã cảnh báo/lỗi và siêu dữ liệu công việc với cùng đầu vào/cấu hình; không yêu cầu đồng nhất tuyệt đối từng pixel giữa các môi trường runtime khác nhau.
5. Ngữ nghĩa của Cảnh báo/Lỗi tuân thủ đúng danh mục chuẩn (canonical registry).
6. Tất cả hạng mục trong MVP Fit Scorecard phải đạt tối thiểu `3.5/5`, và điểm trung bình tổng phải đạt `>= 4.2/5` trước khi Go-Live.

---

## 7.1 Deterministic Manifest Contract (Hợp đồng manifest tất định)

Mỗi parse/render job bắt buộc phải ghi `deterministic_manifest` để chống drift:

```json
{
  "deterministicManifest": {
    "provider": "external-ocr|internal",
    "providerModelVersion": "string",
    "providerPayloadVersion": "string",
    "adapterVersion": "string",
    "layoutPolicyVersion": "string",
    "inpaintPolicyVersion": "string",
    "renderPolicyVersion": "string",
    "algoVersion": "string",
    "domainProfile": "UI|MANGA",
    "runtimeFingerprint": "os/cpu/lib-hash"
  }
}
```

**Quy tắc bắt buộc**:

1. Thiếu manifest -> build No-Go cho release candidate.
2. Thay đổi bất kỳ trường version quan trọng nào phải kích hoạt semantic regression tests.
3. Determinism được đánh giá theo ngữ nghĩa nghiệp vụ, không dùng pixel-perfect làm release blocker cho MVP.

---

## 8. Explicitly Deferred (Post-MVP) (Các hạng mục tạm hoãn sau MVP)

- Tự động nhận diện bộ phông chữ (Font family classifier).
- Suy luận đầy đủ về nét chữ (stroke) và bóng đổ (shadow).
- Các kỹ thuật uốn cong văn bản (curved text warping) và phối cảnh phức tạp.
- Phục hồi nền bằng Deep Inpainting cho tất cả các trường hợp.
