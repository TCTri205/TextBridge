# Repo Realignment Plan - 2026-03-10

## Tóm tắt

Repo `TextBridge` cần được điều chỉnh lại để phản ánh đúng vai trò của một monorepo hệ thống:

- `docs/` là đặc tả và governance.
- `scripts/`, `tests/`, `artifacts/` là tooling, harness, verification, evidence.
- `apps/`, `services/`, `packages/`, `infra/` là runtime substrate thật.
- beads phải phân biệt rõ `spec/harness` với `runtime implementation`.

Đợt điều chỉnh đã bắt đầu bằng ba nền tảng:

1. Thêm audit/gate để phát hiện implementation task không chạm runtime tree.
2. Cập nhật generator/policy để task mới có metadata runtime rõ ràng.
3. Bootstrap runtime skeleton tối thiểu cho monorepo.

Phần việc còn lại là correction backlog lịch sử, chuẩn hóa taxonomy beads, và re-baseline execution theo hướng runtime-first.

## Trạng thái hiện tại

### Snapshot handoff cập nhật ngày 2026-03-10

- Pha 1 về cơ bản đã xong ở mức tooling baseline:
  - `python scripts/run_checks.py --profile preflight` đang PASS.
  - local preflight không còn fail chỉ vì backlog lịch sử hoặc sprint-mix metadata cũ.
  - runtime alignment report đang được sinh ra ở cả JSON và markdown:
    - `artifacts/ci/runtime_task_alignment_report.json`
    - `artifacts/ci/runtime_task_alignment_report.md`
- Pha 2 đã có audit history dùng được:
  - `scripts/audit_runtime_task_alignment.py` hiện audit được full history hoặc Git range.
  - audit fallback sang evidence path trong comment issue nếu close commit không còn diff hữu ích.
  - correction master hiện tại xác nhận `3` implementation task lịch sử thuộc nhóm `harness_only`:
    - `E1-S1-T2`
    - `E1-S2-T2`
    - `E1-S3-T2`
- Pha 3 đã hoàn tất batch correction đầu tiên cho E1:
  - umbrella correction issue: `TextBridge-urf.2.6` (`open`)
  - runtime replacement follow-up: `TextBridge-urf.2.7` (`open`)
  - harness rescope follow-up: `TextBridge-urf.2.8` (`closed`)
  - correction comments/labels đã được gắn cho:
    - implementation tasks `E1-S1-T2`, `E1-S2-T2`, `E1-S3-T2`
    - verification tasks `E1-S2-T3`, `E1-S3-T3`
    - story-level correction notes cho `E1-S1`, `E1-S2`, `E1-S3`
- Bước thực thi gần nhất đã xác nhận:
  - `E1-S2` và `E1-S3` không còn nên được hiểu là runtime stories; chúng đã được rescope theo hướng harness/governance.
  - phần còn thiếu thực sự của E1 là runtime substrate work cho `E1-S1`, hiện được track ở `TextBridge-urf.2.7`.

### Sự thật đã xác nhận

- Repo hiện đã có runtime skeleton tối thiểu dưới `apps/`, `services/`, `packages/`, `infra/`.
- Tooling audit mới đã phát hiện task beads lịch sử bị đóng như implementation nhưng không có runtime diff.
- Các thay đổi trước đây trong `docs/`, `scripts/`, `tests/` vẫn hữu ích, nhưng phải được phân loại là `spec/harness/verification`, không còn được ngầm hiểu là code hệ thống.

### Vấn đề gốc

- Backlog và generator cũ cho phép task `Implementation/Core Implementation/Integration` được mô tả quá generic.
- Điều đó dẫn tới việc task runtime bị đóng bằng invariant scripts, tests, hoặc docs updates.
- CI trước đây không có gate để chặn việc close implementation task mà không chạm runtime paths.
- Lịch sử beads đã bị lệch giữa loại task ghi trên backlog và loại thay đổi thực tế trong Git.

## Mục tiêu cuối cùng

Khi hoàn tất đợt điều chỉnh, repo phải đạt các điều kiện sau:

1. Task beads loại implementation chỉ được coi là hoàn tất nếu diff chạm runtime-owned paths tương ứng.
2. Task chỉ sửa `docs/`, `scripts/`, `tests/`, `artifacts/` không còn được gọi là runtime implementation.
3. Mọi story runtime đều có runtime target, ownership path, close gate, và verification gắn với runtime change thực tế.
4. Backlog lịch sử được correction đầy đủ, không còn nhập nhằng giữa `spec`, `harness`, `runtime implementation`, và `verification`.
5. Repo có baseline runtime đủ để tiếp tục implementation thật ở các phiên sau.

## Những gì đã triển khai

### Runtime alignment tooling

Đã thêm:

- `scripts/task_runtime_alignment.py`
- `scripts/audit_runtime_task_alignment.py`

Vai trò:

- phân loại runtime vs non-runtime paths,
- suy luận implementation class mặc định theo epic/task kind,
- audit lịch sử task đã close,
- audit theo Git range cho CI và PR gating.

### CI và local gate

Đã nối runtime alignment vào:

- `scripts/run_checks.py`
- `.github/workflows/ci-required-checks.yml`
- `.github/workflows/docs-consistency-gate.yml`

Ý nghĩa:

- fail check nếu implementation task không chạm runtime tree,
- sinh report để correction backlog dựa trên cùng một nguồn sự thật.

### Generator và policy

Đã cập nhật generator và policy để task mới có metadata bắt buộc:

- `Implementation Class`
- `Runtime Paths Required`
- `Allowed Paths`
- `Close Gate`

Đã cập nhật policy liên quan trong:

- `AGENTS.md`
- `docs/09_Execution_Governance/Task_Document_Source_Map_V21.md`

### Runtime skeleton tối thiểu

Đã bootstrap baseline monorepo:

- `apps/api`
- `apps/web`
- `services/worker-parse`
- `services/worker-render`
- `packages/contracts`
- `packages/config`
- `packages/ui`
- `infra/docker`

Đã thêm các file workspace/root:

- `package.json`
- `pnpm-workspace.yaml`
- `turbo.json`
- `tsconfig.base.json`

### Test coverage nền

Đã thêm test cho:

- audit/runtime classification,
- generator metadata,
- check runner integration.

## Kế hoạch thực hiện tiếp theo

## Pha 1: Chốt baseline và dọn trạng thái làm việc

### Mục tiêu

Đóng gói trạng thái hiện tại thành baseline ổn định để các phiên sau không phải audit lại từ đầu.

### Trạng thái hiện tại

- Đã hoàn thành:
  - verify lại worktree ở mức tooling liên quan realignment
  - giữ generated drift report trong baseline hiện tại
  - chạy lại audit/runtime checks và local preflight
- Chưa hoàn thành:
  - chưa có commit baseline riêng cho đợt realignment hiện tại
  - chưa push checkpoint

### Việc cần làm

1. Kiểm tra lại worktree hiện tại và xác nhận file nào là thay đổi chủ đích.
2. Quyết định giữ hay loại các cập nhật generated trong:
   - `docs/00_Documentation_Standards/Contract_Drift_Report.md`
   - `docs/00_Documentation_Standards/Contract_Drift_Report.json`
3. Chạy lại bộ verify tối thiểu:
   - unit tests Python,
   - `scripts/audit_runtime_task_alignment.py`,
   - `scripts/run_checks.py` ở profile phù hợp.
4. Commit baseline thành một commit riêng, chỉ phục vụ realignment baseline.
5. Đồng bộ beads nếu commit này được xem là checkpoint logic của governance tooling.

### Kết quả mong đợi

- Có một commit baseline sạch, reviewable.
- Mọi phiên sau chỉ cần bắt đầu từ baseline này.

## Pha 2: Audit toàn bộ backlog lịch sử đã đóng sai class

### Mục tiêu

Lập danh sách đầy đủ các task và story đã bị classify sai giữa runtime và harness/docs.

### Trạng thái hiện tại

- Đã hoàn thành:
  - có audit history report đầy đủ ở:
    - `artifacts/ci/runtime_task_alignment_report.json`
    - `artifacts/ci/runtime_task_alignment_report.md`
  - report hiện tại đã có:
    - `story`
    - `epic`
    - `actual_class`
    - `correction_action`
    - `follow_up_runtime_task_needed`
    - `priority_bucket`
- Kết quả hiện tại:
  - tổng số implementation task lịch sử bị phát hiện trong phạm vi đã audit: `3`
  - cả `3` hiện được classify là `harness_only`
  - chưa có mismatch nào thuộc nhóm epic runtime ưu tiên cao `E3/E4/E5/E6/E7`
- Chưa hoàn thành:
  - audit hiện mới có mismatch đã thấy ở `E1`; chưa mở correction wave cho các epic runtime nặng hơn

### Việc cần làm

1. Chạy audit full history và xuất report JSON cùng markdown summary.
2. Với mỗi issue đã close thuộc nhóm `Implementation`, `Core Implementation`, `Integration`, kiểm tra:
   - commit đóng task,
   - paths thực sự đã đổi,
   - có runtime path hay không,
   - story phụ thuộc gì,
   - verification đã dựa trên task đó chưa.
3. Phân loại từng issue vào một trong các nhóm:
   - `runtime_valid`
   - `harness_only`
   - `docs_only`
   - `verification_only`
   - `orphan_verification`
   - `backlog_misaligned`
4. Tạo bảng correction master cho tất cả mismatch, gồm:
   - issue id,
   - story,
   - title hiện tại,
   - class hiện tại,
   - class thực tế,
   - action correction,
   - follow-up runtime task cần tạo.
5. Ưu tiên rà trước các epic runtime nặng như E3, E4, E5, E6, E7.

### Kết quả mong đợi

- Có một nguồn sự thật duy nhất cho backlog drift.
- Không phải đánh giá thủ công từng issue trong các phiên sau.

## Pha 3: Correction beads backlog mà không phá lịch sử

### Mục tiêu

Sửa cách hiểu và dependency của backlog mà không rewrite lịch sử Git hoặc beads.

### Trạng thái hiện tại

- Batch correction đầu tiên đã được thực hiện cho E1:
  - `TextBridge-urf.2.6`: umbrella correction batch (`open`)
  - `TextBridge-urf.2.7`: runtime replacement cho `E1-S1` (`open`)
  - `TextBridge-urf.2.8`: harness rescope cho `E1-S2/E1-S3` (`closed`)
- Đã hoàn thành:
  - comment correction chuẩn cho `E1-S1-T2`, `E1-S2-T2`, `E1-S3-T2`
  - label correction/harness tương ứng cho các implementation task trên
  - comment verification correction cho `E1-S2-T3`, `E1-S3-T3`
  - story-level correction note cho `E1-S1`, `E1-S2`, `E1-S3`
- Ý nghĩa thực tế:
  - `E1-S2` và `E1-S3` hiện nên được coi là harness/governance backlog đã rescope
  - `E1-S1` vẫn còn runtime gap thật và phải được lấp bởi `TextBridge-urf.2.7`

### Quy tắc correction

- Không mass reopen nếu không cần.
- Không xóa lịch sử close cũ.
- Dùng comment correction, label, metadata, và follow-up task.

### Việc cần làm

1. Với mỗi task implementation đã close nhưng thực tế là harness/docs:
   - thêm comment correction chuẩn,
   - gắn label hoặc metadata kiểu `implemented:harness-only` hoặc tương đương,
   - tạo follow-up runtime task thay thế.
2. Với mỗi verification task dựa trên implementation sai class:
   - comment rõ verification đó chỉ xác nhận spec hoặc harness,
   - nếu story là runtime-critical thì tạo verification replacement sau runtime implementation mới.
3. Với mỗi story bị "đóng ngầm" dù runtime chưa có:
   - tạo task correction cấp story cho `re-scope implementation`, `runtime replacement`, và `verification replacement`.
4. Tạo một umbrella issue để theo dõi toàn bộ correction wave.
5. Nếu `.beads/issues.jsonl` cần cập nhật hàng loạt, thực hiện theo batch nhỏ và verify sau mỗi batch.

### Kết quả mong đợi

- Backlog phản ánh đúng thực tế.
- Không còn hiểu nhầm rằng harness/docs work đã hoàn tất code hệ thống.

## Pha 4: Chuẩn hóa taxonomy và generator của beads

### Mục tiêu

Chặn drift tái diễn trong backlog mới.

### Taxonomy mục tiêu

- `T1`: Scope / Spec / Boundary
- `T2`: Runtime Implementation
- `T2H`: Harness / Invariant / Contract Tooling
- `T3`: Runtime Verification / Evidence
- `T3H`: Harness Verification nếu cần tách riêng

Nếu không đổi mã task, vẫn phải đổi semantics trong metadata và policy.

### Việc cần làm

1. Cập nhật generator để mọi task mới luôn khai báo:
   - `implementation_class`
   - `runtime_paths_required`
   - `allowed_paths`
   - `close_gate`
   - `evidence expectation`
2. Bổ sung rule:
   - task runtime mà chưa có runtime target hợp lệ thì không được generate trực tiếp thành implementation; phải generate blocker/bootstrap trước.
3. Cập nhật source-map để mỗi story có:
   - runtime target mặc định,
   - verification target,
   - implementation class mặc định.
4. Cập nhật docs execution governance để người làm beads hiểu:
   - khi nào là harness,
   - khi nào là runtime,
   - khi nào evidence không đủ để close story runtime.

### Kết quả mong đợi

- Task mới sinh ra đã decision-complete về runtime ownership.
- Người thực hiện không còn phải đoán implementation phải nằm ở đâu.

## Pha 5: Nâng runtime skeleton thành substrate có thể dùng

### Mục tiêu

Biến skeleton hiện có thành substrate đủ mạnh để các story sau thật sự cắm code vào được.

### Việc cần làm cho `apps/api`

- Chốt bootstrap framework và entrypoint.
- Tạo module boundary tối thiểu cho:
  - health/status,
  - orchestration shell,
  - config loading,
  - contract wiring.
- Chốt cách consume `packages/contracts` và `packages/config`.

### Việc cần làm cho `apps/web`

- Chốt app shell tối thiểu.
- Xác định route/page baseline.
- Kết nối shared config/contracts ở mức tối thiểu.

### Việc cần làm cho worker services

- Chốt entrypoint thực thi job cho:
  - parse worker,
  - render worker.
- Chốt interface nhận job/config tối thiểu.
- Định nghĩa boundary với orchestration/api.

### Việc cần làm cho shared packages

- `packages/contracts`: canonical types/contracts dùng chung.
- `packages/config`: runtime profiles, environment parsing, profile pinning.
- `packages/ui`: chỉ giữ nếu web thật sự cần shared UI primitives; nếu chưa cần thì giữ tối giản.

### Việc cần làm cho `infra`

- Chốt local compose/profile 8GB.
- Chỉ giữ các service tối thiểu để developer có thể chạy local substrate.

### Kết quả mong đợi

- Mỗi epic runtime có chỗ bám thật.
- Các task implementation tiếp theo có thể sửa code runtime thay vì chỉ tạo harness.

## Pha 6: Re-baseline execution của các epic đang bị lệch

### Mục tiêu

Khởi động lại flow implementation thật trên backlog ưu tiên.

### Cách làm

1. Chọn một cụm epic ưu tiên cao đã bị drift nặng, ví dụ E5, E6, E7.
2. Với từng story:
   - giữ `T1` nếu scope note còn đúng,
   - đánh giá lại `T2` đã đóng có phải harness-only không,
   - tạo `T2-runtime` replacement nếu cần,
   - tạo `T3-runtime` replacement nếu verification cũ không đủ.
3. Chỉ cho phép close story runtime khi:
   - có runtime diff thật,
   - có test/verify liên quan,
   - audit gate pass.

### Kết quả mong đợi

- Backlog thực thi lại theo đường đúng.
- Không tiếp tục "điền chỗ trống bằng docs/scripts".

## Pha 7: Thiết lập quy trình làm việc chuẩn cho các phiên sau

### Mục tiêu

Để mỗi phiên làm việc sau đều có quy trình ổn định, không drift lại.

### Quy trình đề xuất cho mỗi session runtime

1. `bd --no-daemon ready`
2. Chọn task có `implementation_class=runtime`
3. Đọc `runtime_paths_required`
4. Claim task
5. Chỉ sửa trong owned/runtime paths và allowed support paths
6. Chạy verify phù hợp
7. Chạy runtime alignment audit cho diff/range
8. Update beads
9. Commit tách biệt, không trộn backlog churn không cần thiết
10. Chỉ checkpoint/push khi đạt session boundary phù hợp

### Quy trình cho correction session

1. Lấy batch mismatch từ audit report
2. Correction beads metadata/comments
3. Verify `.beads/issues.jsonl`
4. Sync beads
5. Commit correction theo batch nhỏ

## Public interfaces và quy ước cần chốt

### Metadata beads bắt buộc

Mọi implementation task mới cần có:

- `Implementation Class`
- `Runtime Paths Required`
- `Allowed Paths`
- `Close Gate`

### Runtime path policy

Các đường dẫn được coi là runtime:

- `apps/`
- `services/`
- `packages/`
- `infra/`

Các đường dẫn chỉ là support/harness/docs:

- `docs/`
- `scripts/`
- `tests/`
- `artifacts/`

### Close gate policy

- `Implementation/Core Implementation/Integration` chỉ pass nếu có runtime diff.
- Support path changes có thể đi kèm nhưng không đủ để close task runtime.
- Verification của harness không được dùng thay cho runtime verification.

## Test plan cần duy trì

### Test cho governance/tooling

- audit runtime alignment pass với case hợp lệ,
- audit fail với implementation chỉ sửa docs/scripts/tests,
- generator sinh đủ metadata mới,
- `run_checks` tích hợp được runtime alignment gate.

### Test cho correction backlog

- sample issue/history được classify đúng,
- issue misaligned sinh đúng correction action,
- orphan verification được phát hiện đúng.

### Test cho runtime substrate

- workspace install/graph hợp lệ ở mức cấu trúc,
- entrypoint mỗi app/service khởi động tối thiểu,
- shared contracts/config import được từ runtime modules.

### Test cho story runtime thật

- thay đổi runtime code có test tương ứng,
- story không thể close nếu chỉ có support-path diff,
- verification report phản ánh đúng runtime artifact hoặc behavior.

## Thứ tự ưu tiên ở các phiên sau

### Ưu tiên 1

Thực hiện runtime replacement thật cho `E1-S1`:

- claim/triển khai `TextBridge-urf.2.7`
- chạm runtime-owned paths thực sự dưới `apps/`, `services/`, `packages/`, hoặc `infra/`
- chạy focused verification + runtime alignment audit
- chỉ đóng task này khi report classify là `runtime_valid`

### Ưu tiên 2

Chốt baseline hiện tại thành commit riêng:

- kiểm tra worktree,
- quyết định giữ generated drift report,
- verify lại,
- commit baseline realignment riêng.

### Ưu tiên 3

Đóng/tiếp tục umbrella correction issue `TextBridge-urf.2.6`:

- đóng khi xác nhận batch E1 đã đủ correction record,
- hoặc giữ mở nếu session tiếp theo mở thêm correction wave trong E1.

### Ưu tiên 4

Correction backlog theo batch nhỏ cho các epic runtime quan trọng:

- bắt đầu từ E3, E4, E5, E6, E7,
- dùng cùng workflow đã áp cho batch E1.

### Ưu tiên 5

Nâng runtime skeleton thành substrate có thể gắn implementation thật.

## Điểm bắt đầu khuyến nghị cho session sau

1. Đọc nhanh:
   - `artifacts/ci/runtime_task_alignment_report.md`
   - issue `TextBridge-urf.2.7`
   - `git status --short`
2. Nếu mục tiêu là correction backlog:
   - tiếp tục từ `TextBridge-urf.2.6`
   - lấy batch mismatch tiếp theo từ audit report
3. Nếu mục tiêu là runtime execution thật:
   - bắt đầu luôn từ `TextBridge-urf.2.7`
   - ưu tiên `packages/`, `infra/`, và runtime root needed for E1-S1

## Rủi ro chính và cách xử lý

### Rủi ro 1: Correction backlog làm nhiễu lịch sử

Cách xử lý:

- không rewrite lịch sử,
- dùng comment/label/follow-up task,
- commit correction theo batch nhỏ.

### Rủi ro 2: Runtime skeleton quá rộng, vượt phạm vi

Cách xử lý:

- chỉ bootstrap mức tối thiểu có ích,
- tránh xây framework đầy đủ khi chưa cần,
- bám vào epic ưu tiên.

### Rủi ro 3: Người làm sau vẫn tiếp tục đóng nhầm task

Cách xử lý:

- giữ gate trong CI,
- giữ metadata bắt buộc trong generator,
- cập nhật docs/policy rõ ràng.

### Rủi ro 4: Có story thực chất chỉ cần harness/spec

Cách xử lý:

- phân loại đúng `implementation_class=harness`,
- không ép mọi story thành runtime,
- không để harness masquerade thành runtime.

## Tiêu chí hoàn tất đợt điều chỉnh

Đợt điều chỉnh được xem là hoàn tất khi đồng thời thỏa tất cả điều kiện sau:

1. Repo có runtime substrate tối thiểu đúng vai trò monorepo hệ thống.
2. Generator và policy mới đã áp dụng cho task beads mới.
3. CI chặn được implementation task không có runtime diff.
4. Toàn bộ lịch sử implementation task bị misaligned đã có correction record rõ ràng.
5. Các epic runtime ưu tiên đã có replacement tasks đúng class.
6. Các phiên làm việc mới có thể tiếp tục implementation thật mà không cần giải thích lại sự khác biệt giữa docs/harness/runtime.

## Giả định và mặc định đã chốt

- Không rewrite Git history.
- Không mass reopen beads trừ khi có lý do rất cụ thể.
- `docs/09_Execution_Governance/...` tiếp tục là canonical governance source.
- Runtime skeleton hiện tại là baseline tối thiểu, chưa phải production architecture hoàn chỉnh.
- Support tooling hiện có vẫn được giữ vì hữu ích, nhưng phải được dán nhãn đúng vai trò.
- Ưu tiên tiếp theo là correction backlog và runtime substrate hardening, không phải viết thêm scope notes mới.
