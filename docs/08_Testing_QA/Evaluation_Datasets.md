# Evaluation Datasets V2.1

---

## Purpose

**Mục đích**: Định nghĩa bộ dữ liệu đánh giá (evaluation datasets) phiên bản V2.1 nhằm kiểm thử khả năng trích xuất, tính toàn vẹn của ánh xạ, chất lượng phục hồi/kết xuất và hành vi của các chính sách dự phòng.

## Scope

**Phạm vi**: Bao gồm các bộ dữ liệu cho hai lĩnh vực chính của MVP, các tạo tác kiểm thử của bộ chuyển đổi (adapter fixtures) và các quy trình đo lường chuẩn (benchmark protocols).

## Technical Decisions

**Quyết định kỹ thuật**:

- Phân tách dữ liệu theo lĩnh vực: Giao diện người dùng (UI) và Truyện tranh (Manga).
- Các bản chú thích (annotations) phải bao gồm đa giác, điểm neo markdown cùng các kỳ vọng về cảnh báo/lỗi.
- Thiết lập phân tầng đối kháng (adversarial tier) để kiểm thử bộ xác thực và cơ chế dự phòng.

## Open Questions

**Câu hỏi mở**: Các câu hỏi còn mở liên quan dataset coverage, fixture expansion, hoặc benchmark representativeness được theo dõi tại [../09_Execution_Governance/Open_Questions_and_Decision_Log.md](../09_Execution_Governance/Open_Questions_and_Decision_Log.md).

## Dependencies

**Phụ thuộc**:

- [Quality_Assurance.md](Quality_Assurance.md)
- [Schemas.md](../04_API_Contracts/Schemas.md)
- [Enums_and_Error_Registry.md](../04_API_Contracts/Enums_and_Error_Registry.md)


---

## 1. Dataset Structure (Cấu trúc bộ dữ liệu)

### A. Domains (Các lĩnh vực)

- `ui-screenshot-v21`
- `manga-bubble-v21`

### B. Required Annotation Fields (Các trường chú thích bắt buộc)

- `polygonsGT`
- `readingOrderGT`
- `markdownGT` (Cú pháp chuẩn `[Text]{#block_id}`)
- `domainProfileGT` (`UI` hoặc `MANGA`)
- `warningExpectations` (Kỳ vọng về mã `WARN_*`)
- `errorExpectations` (Kỳ vọng về mã `ERROR_*`, có thể để trống)

### C. Adapter Fixtures (Tạo tác kiểm thử bộ chuyển đổi)

- `providerPayloadRaw`
- `normalizedExpectedBlocks`
- `canonicalLayoutExpected`

---

## 2. Evaluation Tiers (Các phân tầng đánh giá)

| Phân tầng (Tier) | Mô tả (Description) | Các trường hợp điển hình (Typical Cases) |
| :--- | :--- | :--- |
| Tier-1 Clean | Dữ liệu đầu vào ổn định | Văn bản rõ ràng, định vị đầy đủ |
| Tier-2 Noisy | Dữ liệu đầu vào nhiều nhiễu | Độ tin cậy thấp, các khối dữ liệu hỗn hợp |
| Tier-3 Adversarial | Các trường hợp biên/sai định dạng | Điểm neo bị hỏng, thiếu kích thước trang, nền phức tạp |

---

## 3. Benchmark Protocols (Quy trình đo lường chuẩn)

1. Đánh giá tính trích xuất (Chất lượng đa giác).
2. Đánh giá tính ánh xạ (Toàn vẹn điểm neo).
3. Đánh giá tính phục hồi (Kiểm tra các lỗi hình ảnh).
4. Đánh giá tính kết xuất (Thành công khớp văn bản, hành vi khi tràn văn bản).
5. Đánh giá tính tất định (Khả năng lặp lại kết quả).
   - So khớp theo ngữ nghĩa nghiệp vụ (mapping/fallback/warning/error/metadata), không dùng so sánh đồng nhất tuyệt đối từng pixel làm tiêu chí chặn phát hành cho MVP.
   - Bắt buộc lưu và đối chiếu `deterministic_manifest` cho mỗi run benchmark release.

---

## 4. Pass Thresholds (Ngưỡng đạt yêu cầu)

| Chỉ số (Metric) | Ngưỡng đạt (Threshold) |
| :--- | :--- |
| Thành công ánh xạ (Mapping success) | 100% (Cho điểm neo hợp lệ) |
| Thành công phân tích điểm neo | 100% |
| Văn bản tràn chưa xử lý | < 5% |
| Tỷ lệ lỗi phục hồi ảnh | < 5% |
| Độ trễ E2E p95 | < 15 giây |

---

## 5. Minimal Fixture Example (Ví dụ về tạo tác kiểm thử tối thiểu)

```json
{
  "providerPayloadRaw": {
    "chunks": [
      {
        "id": "chunk-1",
        "type": "text",
        "markdown": "Name: A",
        "grounding": {
          "page": 0,
          "box": { "left": 0.1, "top": 0.2, "right": 0.2, "bottom": 0.25 }
        }
      }
    ]
  },
  "canonicalLayoutExpected": {
    "markdown": "[Name: A]{#block_001}"
  },
  "warningExpectations": ["WARN_RECTANGULAR_POLYGON_INFERRED"],
  "errorExpectations": null
}
```
