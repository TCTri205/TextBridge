# Future Expansion Verticals Backlog

> NOTE: Hiện tại chưa cần ưu tiên xem xét file này trong phạm vi MVP/Phase 1.

---

## Purpose

**Mục đích**: Lưu trữ danh mục các mảng ứng dụng mở rộng của TextBridge để ưu tiên phát triển theo giai đoạn sau MVP.

## Scope

**Phạm vi**: Các use case ngoài phạm vi launch Phase 1, đánh giá theo nhu cầu thị trường, tính khả thi kỹ thuật, và rủi ro vận hành.

## Technical Decisions

**Quyết định kỹ thuật**:

- Dùng mô hình đánh giá 3 trụ cột: `Market Demand`, `Reverse-Edit Feasibility`, `Compliance Risk`.
- Thêm cột `Laptop 8GB Feasibility` để ưu tiên những use case có thể chạy local hoặc edge-light.
- Quản trị theo danh mục `Now / Next / Later` để đồng bộ với roadmap sản phẩm.

## Open Questions

**Câu hỏi mở**:

- Mức độ ưu tiên giữa tăng trưởng người dùng nhanh (B2C viral) và doanh thu ổn định (B2B SMB/Enterprise) trong 12 tháng tới?
- Có cần tách 2 mode sản phẩm: `Creative Mode` và `Document Mode` ngay từ Phase 2?

## Dependencies

**Phụ thuộc**:

- `05_AI_Engines/Pipelines.md`
- `01_Product_Requirements/Use_Cases_and_Guardrails.md`
- `08_Testing_QA/Evaluation_Datasets.md`

---

## 1. Danh mục mảng ứng dụng mở rộng

| Vertical | Bài toán chính | Nhu cầu thị trường | Khả thi reverse-edit | Laptop 8GB | Mô hình doanh thu | Rủi ro |
| --- | --- | --- | --- | --- | --- | --- |
| Giáo dục và học tập | Việt hóa slide, tài liệu học tập ảnh chụp | Cao (VN), rất cao (global) | Dễ | Tốt | Freemium + school packs | Thấp-trung bình |
| Y tế và dược phẩm | Chỉnh sửa toa thuốc, nhãn thuốc, bệnh án đơn giản | Rất cao | Trung bình | Trung bình | Enterprise subscription | Cao (accuracy + compliance) |
| Pháp lý và bất động sản | Cập nhật hợp đồng scan, phụ lục, mẫu biểu | Cao | Dễ-trung bình | Tốt | SaaS SMB theo seat/workspace | Trung bình-cao |
| Marketing và social media | Thay slogan, localize creatives, banner, thumbnail | Rất cao | Rất dễ | Rất tốt | Viral freemium + credit export HD | Thấp |
| E-commerce và sản phẩm | Việt hóa nhãn hàng, catalog, listing images | Cao (VN), rất cao (global) | Dễ | Tốt | Plugin + usage-based API | Thấp-trung bình |

## 2. Ưu tiên chiến lược (Now / Next / Later)

### Now (6-9 tháng)

1. **Marketing và social media**
   - Time-to-value nhanh, rào cản policy thấp, phù hợp growth loop qua TikTok/Instagram.
   - KPI để xác nhận: activation rate, export rate, share rate, D7 retention.

2. **Giáo dục và học tập**
   - Nhu cầu ổn định, use case rõ ràng (slide và tài liệu dạy học).
   - KPI để xác nhận: số trang edit/session, tần suất sử dụng theo lớp học, tỉ lệ upgrade gói giáo viên.

### Next (9-15 tháng)

3. **E-commerce và sản phẩm**
   - Có động lực chi trả rõ.
   - Cần bộ template theo sàn (Shopee/Lazada/TikTok Shop) để tăng conversion.

4. **Pháp lý và bất động sản**
   - Giá trị giao dịch cao, willingness-to-pay tốt.
   - Cần tăng audit logs, versioning, và watermark provenance để dễ bán cho SMB.

### Later (15+ tháng)

5. **Y tế và dược phẩm**
   - Thị trường lớn nhưng đòi hỏi độ chính xác cao, governance chặt, và quy trình compliance nghiêm ngặt.
   - Chỉ nên mở rộng khi đã đạt baseline CER ổn định trên dữ liệu có cấu trúc cao.

## 3. Bộ tiêu chí đánh giá từng vertical

1. **Demand Score (1-5)**: Quy mô thị trường + tốc độ ra quyết định mua.
2. **Feasibility Score (1-5)**: Độ dễ OCR + layout + render lại tự nhiên.
3. **Risk Score (1-5)**: Policy/compliance/legal (điểm cao là rủi ro cao).
4. **Monetization Score (1-5)**: Khả năng đổi doanh thu trong 3-6 tháng.
5. **8GB Readiness (1-5)**: Khả năng chạy local/edge trên laptop cấu hình phổ thông.

Gợi ý công thức:

`Priority Index = (Demand + Feasibility + Monetization + 8GB Readiness) - Risk`

## 4. Đề xuất thí nghiệm validate (post-MVP)

1. **Marketing/Social pilot**: 50 creator nhỏ, track conversion free -> paid theo số lần export watermark-free.
2. **Education pilot**: 10 giáo viên/center ngoại ngữ, đo thời gian tạo 1 bộ slide đã localize.
3. **E-commerce pilot**: 30 seller, đo số listing mới mỗi tuần và uplift CTR ảnh sản phẩm.

## 5. Định hướng mở rộng 2026-2027

- Ưu tiên nhóm **low-risk, high-volume** để tạo data flywheel cho layout + font fitting.
- Đóng gói API theo profile ngành (`creative`, `education`, `commerce`) thay vì 1 API chung khó dùng.
- Tiếp tục giữ USP: `interactive reverse editing` + `auditable revisions` + `provenance`.
