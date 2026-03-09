# V2.1 Migration Guide (MVP)

---

## Purpose

**Mục đích**: Hướng dẫn quy trình chuyển đổi từ phiên bản V1 sang V2.1 MVP dựa trên các giao ước chuẩn (canonical contracts), tính toàn vẹn của điểm neo markdown và quy trình làm việc tập trung vào bản ghi (snapshot-centric).

## Scope

**Phạm vi**: Bao gồm các API backend, hành vi của trình soạn thảo frontend, bộ công cụ kiểm thử QA và kế hoạch triển khai vận hành cho phiên bản `/v2/`.

## Technical Decisions

**Quyết định kỹ thuật**:

- Duy trì hỗ trợ cho phiên bản `/v1/` trong một khoảng thời gian chuyển đổi giới hạn.
- Chuyển đổi mô hình từ CRUD từng khối dữ liệu sang quy trình làm việc dựa trên bản ghi và nội dung markdown.
- Dữ liệu thô từ nhà cung cấp (provider payload) tiếp tục được xử lý như một thành phần nội bộ của bộ chuyển đổi.

## Open Questions

**Câu hỏi mở**: Các câu hỏi còn mở liên quan migration rollout, compatibility, hoặc deprecation timing được theo dõi tại [../09_Execution_Governance/Open_Questions_and_Decision_Log.md](../09_Execution_Governance/Open_Questions_and_Decision_Log.md).

## Dependencies

**Phụ thuộc**:

- [openapi.md](openapi.md)
- [Schemas.md](Schemas.md)
- [Enums_and_Error_Registry.md](Enums_and_Error_Registry.md)
- [MVP_Hardening_Decisions.md](../02_Architecture/MVP_Hardening_Decisions.md)


---

## 1. Breaking Changes Summary (Tóm tắt các thay đổi mang tính phá vỡ)

1. Chuyển đổi từ định dạng chỉ có khung bao (`boundingBox`) sang định dạng đa giác chuẩn (`polygon`) cho hình học.
2. Thay thế việc cập nhật khối của V1 bằng lộ trình `PATCH /v2/documents/{documentId}/layout` (ưu tiên markdown).
3. Yêu cầu bắt buộc phải cung cấp `snapshotId` khi thực hiện kết xuất (render).
4. Chuẩn hóa ngữ nghĩa của lỗi và cảnh báo (phân biệt `ERROR_*` và `WARN_*`).
5. Chốt giao ước về điểm neo: `[Text]{#block_id}`.

---

## 2. Endpoint Mapping (Ánh xạ các điểm cuối)

| Hành động (Action) | Phiên bản V1 | Phiên bản V2.1 |
| :--- | :--- | :--- |
| Phân tích tài liệu | `POST /v1/documents/parse` | `POST /v2/documents/parse` |
| Cập nhật bố cục | `PATCH /v1/documents/{documentId}/blocks` | `PATCH /v2/documents/{documentId}/layout` |
| Kích hoạt kết xuất | `POST /v1/documents/{documentId}/render` | `POST /v2/render` |
| Trạng thái công việc | `GET /v1/jobs/{jobId}` | `GET /v2/jobs/{jobId}` |

---

## 3. Data Mapping (Ánh xạ dữ liệu)

### Khối dữ liệu V1 (Cũ)

```json
{
  "boundingBox": { "x": 10, "y": 10, "w": 90, "h": 40 },
  "originalText": "Hello"
}
```

### Khối dữ liệu V2.1 (Chuẩn)

```json
{
  "id": "block_001",
  "page": 0,
  "blockType": "TEXT",
  "polygon": [[10, 10], [100, 10], [100, 50], [10, 50]],
  "boundingBox": { "x": 10, "y": 10, "w": 90, "h": 40 },
  "originalText": "Hello",
  "angle": 0.0
}
```

### Nội dung Markdown chuẩn

```text
[Hello]{#block_001}
```

---

## 4. Migration Checklist (Danh mục công việc chuyển đổi)

### Backend (Hệ thống máy chủ)

- [ ] Chuyển đổi luồng xử lý sang trình quản lý bản ghi (`DRAFT -> LOCKED -> ARCHIVED`).
- [ ] Triển khai chốt chặn kiểm tra (validator gate) cho các điểm neo markdown.
- [ ] Đồng bộ hóa toàn bộ các mã lỗi `ERROR_*` và cảnh báo `WARN_*` theo danh sách đăng ký.
- [ ] Đảm bảo dữ liệu từ nhà cung cấp chỉ nằm trong lộ trình adapter nội bộ.
- [ ] Áp dụng scope idempotency chuẩn cho render: `workspace + endpoint + actor + request_hash`.
- [ ] Triển khai xử lý conflict: cùng `Idempotency-Key` + khác `request_hash` => `ERROR_IDEMPOTENCY_CONFLICT`.
- [ ] Triển khai lease ownership/fencing với `worker_lease_token` + `claim_version` để chặn stale completion.
- [ ] Áp dụng `readingOrderConfidence >= 0.70` cho Manga/Webtoon trước khi chấp nhận `readingOrder` từ extraction engine.
- [ ] Cố định deterministic ordering của validator report theo `block_id asc`.
- [ ] Áp dụng deterministic inpaint policy mới: `measurement_ring`, `MORPH_ELLIPSE`, seam check formal, radius map theo `d`.
- [ ] Bump `layoutPolicyVersion` và `inpaintPolicyVersion` khi rollout policy mới.
- [ ] Áp dụng worker profile lock cho baseline 8GB: `worker_concurrency=1`, `queue_prefetch=1`, thread caps.
- [ ] Bật guardrails memory pressure/OOM và log telemetry `memory_pressure`/`budget_pressure` (nội bộ).

### Frontend (Giao diện người dùng)

- [ ] Trình soạn thảo chỉ hiển thị các nút có thể chỉnh sửa theo cú pháp `[Text]{#block_id}`.
- [ ] Nếu ánh xạ không hợp lệ, khóa chức năng kết xuất và hiển thị lỗi `ERROR_MAPPING_FAILED`.
- [ ] Hiển thị các cảnh báo `WARN_*` ở các cấp độ: khối, bản ghi và công việc.
- [ ] Tuân thủ khả năng chỉnh sửa của khối (`TEXT` có thể sửa, các loại khác thì không).

### QA (Đảm bảo chất lượng)

- [ ] Kiểm thử hồi quy đảm bảo tính toàn vẹn của ánh xạ 100% cho các điểm neo hợp lệ.
- [ ] Kiểm thử quy tắc tràn văn bản (`WARN_OVERFLOW_UNRESOLVED` -> `ERROR_RENDER_OVERFLOW` nếu thất bại).
- [ ] Đối chiếu flow/payload overflow với `openapi.md`, `Schemas.md` và `Data_Flow_and_States.md` để bảo đảm migration không lệch ngữ nghĩa `warnings[]` và terminal error.
- [ ] Kiểm thử cơ chế dự phòng cho nền phức tạp (`WARN_COMPLEX_BG`).
- [ ] Kiểm thử tính tất định theo ngữ nghĩa nghiệp vụ trên cùng dữ liệu đầu vào và cấu hình (mapping/fallback/warning/error/metadata).
- [ ] Bổ sung regression cases quanh ngưỡng `readingOrderConfidence = 0.70` cho domain MANGA.
- [ ] Bổ sung regression cases cho `d=3..8`, seam threshold `0.22`, và complexity boundary quanh `0.35` / `0.65`.
- [ ] Bổ sung suite race/lease/idempotency cho luồng submit-claim-reclaim-complete.
- [ ] Bổ sung suite memory pressure/OOM safety trên baseline CPU 8GB.

---

## 5. Rollout Timeline (Kế hoạch triển khai khuyến nghị)

- **T0**: Chốt các giao ước (contracts) và danh sách đăng ký (registry).
- **T+30 ngày**: Ra mắt phiên bản Beta cho `/v2/`.
- **T+60 ngày**: Bắt đầu phát cảnh báo ngừng hỗ trợ (deprecation warning) cho `/v1/`; các response bị deprecate phải phát `Deprecation`, `Sunset`, và `Link` tới migration guidance.
- **T+90 ngày**: Chính thức đóng phiên bản `/v1/` theo chính sách phát hành.

---

## 6. Guardrails During Migration (Các rào chắn an toàn khi chuyển đổi)

1. Tuyệt đối không để lộ các trường dữ liệu thô từ nhà cung cấp trong SDK hoặc tài liệu công khai.
2. Không thực hiện trộn mã (merge) nếu có sự sai lệch giữa `Enums`, `Schemas`, `openapi` và bộ kiểm thử `QA`.
3. Không đưa các tính năng nâng cao nằm ngoài phạm vi MVP (nhận diện phông chữ, phục hồi ảnh sâu) vào các giao ước cơ sở.
4. Đồng bộ ngưỡng release scorecard: không mục nào < `3.5/5`, điểm trung bình `>= 4.2/5`.
5. Bắt buộc triển khai deterministic manifest và webhook security rules trước khi đóng `/v1/`.
6. Bắt buộc pass race/lease/idempotency suite và memory pressure/OOM safety suite trước khi đóng `/v1/`.
7. Trong suốt migration, mọi diễn giải về hạng mục `Mandatory / Simplified / Deferred` phải bám theo [MVP_Hardening_Decisions.md](../02_Architecture/MVP_Hardening_Decisions.md).
8. Trong suốt warning window, các response `/v2/` vẫn phải giữ `X-TextBridge-Compatibility: backward-safe`; deprecation headers chỉ bổ sung tín hiệu vòng đời, không được đổi semantics hiện hữu của payload.
