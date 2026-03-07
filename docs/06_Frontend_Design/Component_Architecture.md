# Frontend Component Architecture V2.1

---

## Purpose

**Mục đích**: Định nghĩa giao diện người dùng (UI) phiên bản V2.1 nhằm hỗ trợ đồng bộ hóa giữa văn bản markdown và khung vẽ (canvas), trải nghiệm người dùng ưu tiên kiểm tra (validator-first) và quy trình chỉnh sửa dựa trên bản ghi (snapshot-aware editing).

## Scope

**Phạm vi**: Gồm trình soạn thảo web, các lớp phủ trên khung vẽ (canvas overlays), các bề mặt hiển thị cảnh báo, các bộ điều khiển kết xuất và chế độ dành cho người vận hành nội bộ (internal operator mode).

## Technical Decisions

**Quyết định kỹ thuật**:

- Giao diện người dùng chỉ thực hiện kết xuất các điểm neo markdown chuẩn (canonical anchors).
- Quy trình kết xuất sẽ bị khóa nếu chốt chặn kiểm tra (validator gate) thất bại.
- Giao diện người dùng phải phân biệt rõ ràng giữa các thông báo cảnh báo (warning) và lỗi (error).
- Client phải dùng `baseSnapshotId` cho mọi patch layout để chống stale overwrite và hỗ trợ merge an toàn.
- UI chỉ theo dõi tối đa một active render job (`PENDING|RUNNING`) cho mỗi document.

## Open Questions

**Câu hỏi mở**: Các câu hỏi còn mở liên quan UX conflict flow, performance guardrails, hoặc rollout behavior được theo dõi tại [../09_Execution_Governance/Open_Questions_and_Decision_Log.md](../09_Execution_Governance/Open_Questions_and_Decision_Log.md).

## Dependencies

**Phụ thuộc**:

- [openapi.md](../04_API_Contracts/openapi.md)
- [Schemas.md](../04_API_Contracts/Schemas.md)
- [Enums_and_Error_Registry.md](../04_API_Contracts/Enums_and_Error_Registry.md)


---

## 1. User Flow (Luồng người dùng)

1. Tải lên tệp tin (Upload file).
2. Kiểm tra trạng thái bố cục cho đến khi đạt `LAYOUT_READY`.
3. Hiển thị trình soạn thảo markdown kết hợp cùng khung vẽ đa giác (polygon canvas).
4. Thực hiện xác thực điểm neo (validate anchors) ngay khi người dùng chỉnh sửa.
5. Nếu hợp lệ -> Cho phép kết xuất; nếu không hợp lệ -> Khóa chức năng kết xuất.
6. Hiển thị các cảnh báo/lỗi, trạng thái công việc và kết quả đã lưu trữ (archived result).

---

## 2. Main Components (Các thành phần chính)

- `<AppV2Container>`
- `<MainEditorSplit>`
- `<CanvasPanel>`
- `<CanonicalMarkdownEditor>`
- `<AnchorInspector>`
- `<WarningList>`
- `<RenderController>`
- `<SnapshotHistory>`

### 2.1 Responsibility Notes (Ghi chú trách nhiệm thành phần)

1. `<AppV2Container>` sở hữu document/session bootstrap, query cache boundaries, permission gates, và global async banners.
2. `<MainEditorSplit>` điều phối đồng bộ selection/focus/scroll giữa editor và canvas.
3. `<CanonicalMarkdownEditor>` chỉ cho phép edit trên canonical anchor text nodes; không tự ý mutate block identity.
4. `<CanvasPanel>` hiển thị polygon overlays, warning badges, hover/focus state, và selected block viewport.
5. `<RenderController>` là nơi duy nhất cho phép trigger render/retry và hiển thị active job semantics.
6. `<SnapshotHistory>` chỉ hiển thị snapshot chain hợp lệ; không cho phép user edit snapshot `LOCKED/ARCHIVED`.

---

## 3. UX Rules (Các quy tắc trải nghiệm người dùng)

1. Chỉ các cú pháp `[Text]{#block_id}` mới được coi là các nút có thể chỉnh sửa (editable node).
2. Các khối văn bản `TEXT` có thể chỉnh sửa; các khối `FIGURE`, `TABLE`, `DECORATIVE` là chỉ đọc trong giai đoạn MVP.
3. Khi xảy ra lỗi `ERROR_MAPPING_FAILED` -> Làm nổi bật lỗi trong trình soạn thảo và khóa nút kích hoạt kết xuất (render CTA).
4. Các cảnh báo `WARN_COMPLEX_BG` và `WARN_OVERFLOW_UNRESOLVED` phải được hiển thị rõ ràng trên khung vẽ hoặc bảng điều khiển.
5. Khi bản ghi ở trạng thái `LOCKED` -> Vô hiệu hóa mọi tương tác chỉnh sửa.
6. Trạng thái domain profile (`UI`/`MANGA`) phải hiển thị nhất quán với cấu hình render hiện hành để tránh nhầm policy.

### 3.1 Client Runtime Rules (Quy tắc runtime phía client)

1. Polling `GET /v2/jobs/{jobId}` phải dùng cadence thích ứng theo `jobStatus`; không poll dày cố định cho mọi trạng thái.
2. Nếu response `GET /v2/jobs/{jobId}` trả header `Retry-After`, client phải ưu tiên giá trị server này cho lần poll kế tiếp (server-driven backpressure).
3. Khi tab không active hoặc app vào background, polling phải giảm tần suất để tránh tạo tải API không cần thiết.
4. Validate/persist markdown không được gửi theo từng phím gõ; bắt buộc debounce để giảm tần suất request không cần thiết.
5. Trạng thái editor tạm thời (local draft) và trạng thái snapshot đã lưu (server snapshot) phải tách biệt rõ để tránh ghi đè sai lifecycle.
6. Dù tối ưu client-side, UI vẫn phải hiển thị ngữ nghĩa warning/error đúng theo canonical registry và payload contracts.
7. Mọi request `PATCH /layout` bắt buộc gửi `baseSnapshotId` lấy từ server snapshot hiện tại mà local draft đang dựa vào.
8. Khi nhận `ERROR_SNAPSHOT_CONFLICT`, client phải dừng auto-persist, giữ local draft tạm thời, và yêu cầu người dùng refresh/merge thay vì retry mù.
9. Khi có active render job (`PENDING|RUNNING`), client phải khóa render CTA tạo job mới; nếu request trả `ERROR_RENDER_ALREADY_IN_PROGRESS`, UI chuyển sang chế độ follow active job hiện hữu.

### 3.2 Anchor Deletion Guardrails (Rào chắn UX khi xóa anchor)

1. Editor phải coi token anchor `[Text]{#block_id}` là atomic editable unit; thao tác xóa một phần token (`{#...}`) phải bị chặn hoặc auto-restore ngay trong client.
2. Khi user xóa toàn bộ một dòng anchor hợp lệ, UI phải hiển thị cảnh báo tức thì rằng hành động này sẽ tạo `ERROR_MAPPING_FAILED` nếu persist.
3. Trước khi gửi `PATCH /layout`, client phải chạy preflight validator local; nếu phát hiện missing/duplicate/orphan anchors thì chặn persist và hiển thị fix suggestion.
4. Với anchor markdown malformed (ví dụ thiếu `}` trong `[Text]{#block_001`), preflight phải báo lỗi cú pháp cục bộ `CLIENT_MARKDOWN_SYNTAX_INVALID` và chặn persist trước khi gọi API.
5. Mapping error surfaces phải chỉ rõ block bị ảnh hưởng (`missingAnchors`, `duplicateAnchors`, `orphanAnchors`) và cung cấp action nhanh: restore từ `serverMarkdown` hoặc undo local.
6. Render CTA phải giữ trạng thái blocked khi mapping chưa hợp lệ; không đợi đến khi backend reject mới cập nhật trạng thái UI.
7. Mục tiêu của guardrails là giảm lỗi có thể tránh được ở client, không thay thế validator canonical phía backend.

**Tham chiếu triển khai**:

- Quy ước `warnings[]` và terminal error xem `../04_API_Contracts/openapi.md` và `../04_API_Contracts/Schemas.md`.
- Flow trạng thái edit -> render xem `../02_Architecture/Data_Flow_and_States.md` mục `1.1`.

---

## 4. State Model (Mô hình trạng thái)

```typescript
interface EditorV21State {
  documentId: string;
  currentSnapshotId: string | null;
  baseSnapshotId: string | null;
  layoutMarkdown: string;
  serverMarkdown: string;
  selectedBlockId: string | null;
  hoveredBlockId: string | null;
  isMappingValid: boolean;
  hasUnsavedChanges: boolean;
  saveStatus: 'idle' | 'debouncing' | 'saving' | 'saved' | 'conflict' | 'error';
  mappingReport: {
    missingAnchors: string[];
    duplicateAnchors: string[];
    orphanAnchors: string[];
  };
  snapshotStatus: 'DRAFT' | 'LOCKED' | 'ARCHIVED' | null;
  documentStatus:
    | 'UPLOADED'
    | 'PARSING'
    | 'LAYOUT_READY'
    | 'HAS_ACTIVE_RENDER_JOB'
    | 'COMPLETED'
    | 'FAILED'
    | null;
  jobStatus: 'PENDING' | 'RUNNING' | 'COMPLETED' | 'FAILED' | null;
  activeJobId: string | null;
  renderActionState: 'enabled' | 'blocked_by_validator' | 'blocked_by_lock' | 'blocked_by_active_job';
  syncStatus: 'in_sync' | 'stale_local' | 'stale_server' | 'merging';
  domainProfile: 'UI' | 'MANGA' | null;
  userMode: 'EDITOR' | 'OPERATOR';
}
```

**Ghi chú triển khai state**:

1. `layoutMarkdown` nên phản ánh trạng thái chỉnh sửa cục bộ; chỉ cập nhật từ server snapshot khi có phiên bản hợp lệ mới.
2. `snapshotStatus` và `jobStatus` là nguồn chuẩn để bật/tắt action controls (`render`, `edit`, `retry`).
3. Khi `snapshotStatus = LOCKED`, UI phải khóa edit controls ngay cả khi local draft còn thay đổi chưa đồng bộ.
4. `baseSnapshotId` là snapshot server mà local draft hiện đang bám theo; field này phải đi cùng mọi patch request.
5. `serverMarkdown` dùng để diff/merge cục bộ khi gặp `ERROR_SNAPSHOT_CONFLICT`.
6. `renderActionState` phải được tính từ validator result + snapshot mutability + active job state, không suy luận riêng lẻ từ UI cục bộ.

### 4.1 Editing Session Model (Mô hình phiên chỉnh sửa)

1. Khi tải editor, client lấy `LayoutDocumentV2` hiện tại và khởi tạo:
   - `currentSnapshotId = snapshotId`
   - `baseSnapshotId = snapshotId`
   - `serverMarkdown = markdown`
   - `layoutMarkdown = markdown`
2. Khi người dùng gõ:
   - cập nhật `layoutMarkdown`
   - đặt `hasUnsavedChanges = true`
   - chuyển `saveStatus = debouncing`
3. Khi debounce hết hạn:
   - gửi `PATCH /layout` với `baseSnapshotId`
   - nếu pass -> cập nhật `currentSnapshotId`, `baseSnapshotId`, `serverMarkdown`, `saveStatus = saved`
   - nếu `ERROR_MAPPING_FAILED` -> giữ local draft, hiển thị mapping errors, `saveStatus = error`
   - nếu `ERROR_SNAPSHOT_CONFLICT` -> giữ local draft, đặt `saveStatus = conflict`, `syncStatus = stale_local`
4. UI không được xóa local draft chưa lưu chỉ vì polling thấy server snapshot mới hơn; phải yêu cầu refresh/merge có chủ đích.

### 4.2 Async UI State Machine (Máy trạng thái async phía UI)

1. Parse phase:
   - `UPLOADED/PARSING` -> loading shell + polling nhẹ
   - `LAYOUT_READY` -> mở editor đầy đủ
2. Edit phase:
   - `saveStatus=debouncing|saving` -> hiển thị saving indicator không chặn gõ
   - `saveStatus=conflict` -> chặn auto-save tiếp theo cho đến khi user refresh/merge
3. Render phase:
   - `jobStatus=PENDING|RUNNING` -> chuyển UI sang read-only theo snapshot/job policy, theo dõi active job
   - `jobStatus=COMPLETED` -> hiển thị archived output + clear active job banner
   - `jobStatus=FAILED` -> mở retry path nếu policy cho phép

### 4.3 Editor-Canvas Sync Contract (Hợp đồng đồng bộ editor-canvas)

1. Chọn anchor trong editor -> highlight polygon tương ứng trên canvas và scroll canvas vào viewport nếu cần.
2. Click polygon trên canvas -> focus token anchor tương ứng trong editor; không tạo selection cho block non-editable.
3. `hoveredBlockId` và `selectedBlockId` phải tách biệt để tránh mất context khi rê chuột.
4. Warning theo block phải hiển thị nhất quán ở cả editor gutter, canvas overlay, và warning panel nếu cùng block đang được focus.
5. Sync không được dựa trên text content; phải dựa trên `block_id` canonical.

### 4.4 Permission and Mode Matrix (Ma trận quyền và chế độ)

1. `EDITOR` mode:
   - xem layout/canvas/warnings/job status
   - chỉnh sửa `TEXT` blocks qua markdown anchors
   - không xem provider debug payload nội bộ
2. `OPERATOR` mode:
   - có toàn bộ quyền của `EDITOR`
   - được xem thêm telemetry-safe diagnostics, validator report, deterministic manifest summary
   - vẫn không được chỉnh sửa raw provider payload hoặc bypass canonical validator gate

### 4.5 Data Fetching and Cache Strategy (Chiến lược fetch và cache)

1. Tách query cache theo `documentId`, `snapshotId`, `jobId` để tránh invalidation quá rộng.
2. `GET /layout` là nguồn chuẩn để hydrate editor; local draft không ghi ngược vào shared cache cho tab khác nếu chưa persist thành công.
3. Polling job dùng cadence thích ứng:
   - `PENDING`: 2-3 giây
   - `RUNNING`: 1-2 giây
   - background tab: giảm ít nhất 3x
4. Khi job vào terminal state, invalidate lại `layout`, `snapshot history`, `job detail` theo document hiện tại.
5. Editor/canvas libraries nặng nên được lazy-load theo route editor để giảm rủi ro bundle phình trên máy 8GB.

### 4.6 Large Document Strategy (Chiến lược cho tài liệu lớn)

1. Client không render toàn bộ block overlays cho mọi trang cùng lúc; canvas phải dùng page-windowing theo viewport (current page `N`, prefetch `N-1`, `N+1`).
2. Editor phải virtualize danh sách node markdown theo block/page để tránh giữ toàn bộ DOM tree của tài liệu lớn trong một frame.
3. Query theo block/page phải hỗ trợ fetch theo cửa sổ (`pageStart`, `pageEnd`) thay vì hydrate full payload cho mọi tài liệu lớn.
4. Khi tổng số block vượt ngưỡng vận hành (ví dụ >= 3000 `TEXT` blocks), UI chuyển sang degraded mode: giảm frequency sync, tắt hiệu ứng nặng, ưu tiên thao tác edit/persist.
5. Background tab phải tạm dừng các tác vụ nặng (polygon hit-test, eager prefetch); chỉ giữ polling trạng thái với cadence giảm tải.
6. Conflict/merge vẫn giữ semantics theo `baseSnapshotId`; tối ưu large-document không được thay đổi contract stale-write protection.

---

## 5. MVP Non-goals (Các mục tiêu ngoài phạm vi MVP)

- Không xây dựng trình chỉnh sửa phong cách (style editor) nâng cao.
- Không cho phép người dùng cuối chỉnh sửa dữ liệu gỡ lỗi từ nhà cung cấp (provider debug payload).
