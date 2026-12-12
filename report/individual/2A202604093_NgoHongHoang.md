# Báo cáo cá nhân Day26 — Ngô Hồng Hoàng — 2A202604093

## 1. Thông tin và trạng thái bằng chứng

- Họ tên: Ngô Hồng Hoàng. MSSV: `2A202604093`, trùng `student.yaml`.
- Email: chưa cung cấp; không suy đoán.
- Repository: https://github.com/HoangHongNgo/K5-Track2-DAY26-NgoHongHoang-2A202604093-LLMOps-AgentOps-Release-Observability
- Dataset cá nhân: `ds-d89d5d33ec`, 20 ticket. Peak: `ds-e424a9e6b1`, 20 ticket.
- Môi trường: Windows PowerShell, Python 3.13.17, virtualenv `.venv`; CI Python 3.11 trên Ubuntu.
- **CP1 đã chạy hết; CP2–CP5 và bonus đã chạy với tracing thật.** Project `lab-day26` ở vùng JP, ID `cmxkmirb402acad0jmpebbl1k`. Sau khi người dùng thay credential hợp lệ, auth thành công. Giữ các report offline ban đầu để lưu lịch sử; dùng các report traced và chuỗi audit cuối làm bằng chứng chính. Không sửa tay JSON.
- CLI sinh toàn bộ JSON, registry, audit; không sửa tay. `submission/evidence/report-replay.txt` xác nhận chạy lại toàn bộ report, metric và output từng ticket khớp hoàn toàn. `.env` được gitignore, không commit key.

MSSV chọn tập ticket và loại lỗi ổn định: cùng MSSV và bundle cho cùng output, giúp người chấm tái lập kết quả, đồng thời các học viên có tình huống khác nhau.

## 2. CP1 — ADK tracing

Đã cài TODO 2–7: `GoogleADKInstrumentor().instrument()`, đăng ký `say_hello`, instruction luôn gọi tool, trace `hello-agent-request` với tags `google-adk`, `cookbook`, metadata `example=named-trace`. Researcher ghi `research_findings`; writer đọc `{research_findings}`; Workflow nối `START -> researcher -> writer`. `Langfuse.create_trace_id()` tạo ID trước khi chạy `adk-request`; score `user-feedback=1`, NUMERIC, comment `The answer was helpful.` gắn cùng ID.

[Log CP1 thành công](../../submission/evidence/cp1-run.txt), Gemini model thực chạy là `gemini-3.6-flash` theo output của provider. Bốn trace đã truy hồi từ server:

| Example | Trace ID | Ảnh |
|---|---|---|
| 1: say_hello tool | `03b0490051f9c1e0943863b02beadf8e` | [tool](../../submission/evidence/cp1-example1-tool.png) |
| 2: hello-agent-request | `57aadb2e674e555e2d77090784ffb18c` | [tags và metadata](../../submission/evidence/cp1-example2-metadata.png) |
| 3: research-pipeline | `ffc8e1f0327131fe7fa5f142beff3642` | [researcher/writer](../../submission/evidence/cp1-example3-pipeline.png) |
| 4: adk-request | `e6fceaaad43e0e67ac03f0b2a4309589` | [score 1.00](../../submission/evidence/cp1-example4-score.png) |

Pipeline có hai AGENT riêng, hai GENERATION với input/output token và output researcher được truyền sang writer. CLI xác nhận user-feedback NUMERIC=1, comment chính xác và subject ID trùng trace Example 4; [score tải từ server](../../submission/evidence/langfuse-feedback-score.json).

`run_async()` giữ thực thi trong async context đang có attributes. `run()` là synchronous adapter có thể chạy công việc trong luồng/context khác; context OTel đang hoạt động ở ngoài không tự đảm bảo đi vào spans đó. Vì vậy Example 2 đặt `propagate_attributes` quanh vòng `async for run_async`. Đối chiếu trace Example 2 ở trên: named-trace, google-adk và cookbook đi vào spans; screenshot metadata và dữ liệu API chứng minh attributes được giữ.

## 3. CP2 — Release unit và baseline

v1: `sha256:417e8368e80dc27a`; v2: `sha256:eb89094a67c214c9`; hotfix: `sha256:7eb3af7675a47a1c`.

Digest chỉ dùng các trường có mặt trong `model`, `params`, `prompt`, `tools`. JSON được sort key đệ quy, UTF-8, separators cố định, SHA-256 lấy 16 ký tự hex. Các trường `name`, `description`, `commit_message` không quyết định hành vi nên không làm đổi digest. Phân biệt trường vắng mặt với trường có giá trị null.

Baseline [report v1](../../submission/reports/eval-v1-417e8368.json) có score 0.683333, category 0.85, priority 0.70, escalate 0.50. Field yếu nhất là escalate. Hai ví dụ trong report: `T001`, `T006` đều có gold escalate=false nhưng output=true. Bằng chứng riêng [traced-v1.json](../../submission/reports/traced-v1.json): T001 trace `04fa37dab45961c60c56d87421431d9b`, [ảnh](../../submission/evidence/cp2-v1-T001.png); T006 trace `560b8146f78f3b215d1b380fe0b1501c`, [ảnh](../../submission/evidence/cp2-v1-T006.png). [Ảnh lọc version v1-417e8368](../../submission/evidence/cp2-filter-v1.png). Các ID này thuộc report traced-v1, không phải lần chạy baseline khác.

Thử đổi temperature v1 từ 0.2 sang 0.3 sau đăng ký: CLI từ chối do digest khác registry. File đã hoàn nguyên đúng byte ban đầu; [log](../../submission/evidence/cp2-immutability.txt). Version bất biến cần thiết để biết chính xác cấu hình đã chạy và rollback được. Nhãn production có thể dời, nội dung version không đổi.

## 4. CP3 — Eval gate

- `eval --bundle release/bundles/v1.yaml --limit 10 --out submission/reports/cp3-v1-limit10.json`, sau đó `gate` với baseline đầy đủ: **INCONCLUSIVE**, n=10 < min_samples=15. [Log](../../submission/evidence/cp3-gate-limit10.txt).
- `eval --bundle scratch/v1-temp.yaml`, temperature=0.9, sau đó `gate`: **FAIL**, score 0.566667, drop 0.116666 > 0.02; bốn check còn lại đạt. [Log](../../submission/evidence/cp3-gate-temperature.txt).

INCONCLUSIVE nghĩa là thiếu bằng chứng, chưa được kết luận an toàn; FAIL nghĩa là đã đủ bằng chứng và vi phạm policy. Cả hai phải chặn promote thông thường. Gate kiểm tra cả baseline lẫn candidate, cả mẫu và coverage; mẫu số latency/cost baseline phải dương. Đủ bằng chứng mới tính đủ năm check. So với baseline giúp bắt regression dù điểm candidate vẫn cao theo một ngưỡng tuyệt đối tùy ý.

## 5. CP4 — Candidate và phát hành

v2 nhắm escalate yếu nhất bằng điều kiện nguy cơ an toàn, khiếu nại lặp lại hoặc cần quản lý. Đồng thời định nghĩa P1/P2/P3 và ví dụ hàng rò hóa chất. Giữ model logix-mini, temperature 0.2, max_tokens 256, tool contract order_id.

| Metric | v1 | v2 | hotfix | v2 peak |
|---|---|---|---|---|
| score | 0.683333 | 0.9 | 0.8 | 0.866667 |
| category_acc | 0.85 | 0.9 | 0.9 | 0.75 |
| priority_acc | 0.7 | 0.95 | 0.65 | 0.9 |
| escalate_acc | 0.5 | 0.85 | 0.85 | 0.95 |
| json_valid_rate | 1.0 | 1.0 | 1.0 | 0.95 |
| tool_error_rate | 0.0 | 0.0 | 1.0 | 0.0 |
| p95_latency_ms | 1082.3 | 1132.5 | 2152.5 | 1109.8 |
| cost_per_item_usd | 6.5e-05 | 8.3e-05 | 8.3e-05 | 8.2e-05 |

v2 tăng score 21.6667 điểm phần trăm, escalate 50% -> 85%, priority 70% -> 95%. p95 tăng 50.2 ms (1082.3 -> 1132.5), ratio 1.0464 < 1.3; cost/item theo metric đã làm tròn tăng $0.000018 (65 -> 83 micro USD), ratio 1.2769 < 2.0. Prompt dài hơn làm tăng input token, cost và latency; không cần đổi sang model đắt hơn.

Release có trace với timeout=0.3 chỉ chấm 12/20 (60% < 90%) nên `rel-d9580a423a` **paused**. Chạy đủ: `rel-4a1a982c22` **promoted**. Xem log cp4-paused-traced.txt và cp4-promoted-traced.txt. Hai dòng audit offline trước đó vẫn giữ nguyên để bảo toàn append-only. [Audit](../../release/audit_log.jsonl) trỏ tới các report baseline/candidate/gate tương ứng.

[PR v2 #1](https://github.com/HoangHongNgo/K5-Track2-DAY26-NgoHongHoang-2A202604093-LLMOps-AgentOps-Release-Observability/pull/1) đã merge sau khi gate xanh. [Actions v2](https://github.com/HoangHongNgo/K5-Track2-DAY26-NgoHongHoang-2A202604093-LLMOps-AgentOps-Release-Observability/actions/runs/48997087529), [ảnh](../../submission/evidence/cp4-actions-v2.png), [log](../../submission/evidence/cp4-actions-v2.txt).

**Giới hạn CI:** GitHub không tạo run pull_request tự động trong các lần mở/push PR đã thử; `gh pr checks` không báo check. Dùng workflow_dispatch có sẵn trên đúng nhánh với input candidate để có kết quả Actions thực tế. Đây là ảnh Actions, chưa phải ảnh check tự động gắn PR; không sửa workflow gốc vì RULES cấm. Lần dispatch sau cùng cho head v2 cũng xanh: run `48997236756`.

T001 ở v1 escalate=true sai, v2 escalate=false đúng. v1 trace `04fa37dab45961c60c56d87421431d9b`; v2 trace `0bbca5b3e0504a201e205afd398706f1`. Đối chiếu [traced-v2.json](../../submission/reports/traced-v2.json), [ảnh v1](../../submission/evidence/cp2-v1-T001.png) và [ảnh v2](../../submission/evidence/cp4-v2-T001.png). Token T001 tăng từ 247 lên 366 khi prompt có luật và ví dụ.

## 6. CP5 — Báo cáo sự cố hotfix

Đây là diễn tập với mock LLM, không phải sự cố hệ thống thật. Thời gian audit ở UTC; giờ Việt Nam = UTC+7.

| UTC | Release | Hành động | Production sau xử lý |
|---|---|---|---|
| 2026-12-12T16:23:25+00:00 | rel-2b8d623f8a | paused | v1 |
| 2026-12-12T16:23:25+00:00 | rel-2b62b07cda | promoted | v2 |
| 2026-12-12T16:23:39+00:00 | rel-a511a8062e | blocked | v2 |
| 2026-12-12T16:23:51+00:00 | rel-f3fad49de6 | override-promoted | v3 |
| 2026-12-12T16:23:52+00:00 | rel-042997080a | rolled-back | v2 |
| 2026-12-12T16:34:53+00:00 | rel-57289f635b | rolled-back | v1 |
| 2026-12-12T16:35:00+00:00 | rel-d9580a423a | paused | v1 |
| 2026-12-12T16:35:07+00:00 | rel-4a1a982c22 | promoted | v2 |
| 2026-12-12T16:35:13+00:00 | rel-4f6f957a7d | blocked | v2 |
| 2026-12-12T16:35:20+00:00 | rel-cbbfa41a47 | override-promoted | v3 |
| 2026-12-12T16:35:28+00:00 | rel-453ea16aba | rolled-back | v2 |

`make-fault` sinh đúng hotfix theo MSSV từ v2. [Diff](../../submission/evidence/cp5-bundle-diff.txt): trường pinned `tools` đổi `parameters.order_id` thành `parameters.orderId`; model/params/prompt giữ nguyên. Backend yêu cầu `order_id`, nên gọi tool gây 400 missing required parameter. Không sửa hotfix do CLI sinh.

Gate hỏng ba check: tool_error_rate=1.0 > 0.05; score_drop=0.10 > 0.02; p95_latency_ratio=1.900662 > 1.3. JSON vẫn 1.0 và cost ratio 1.0. Priority giảm 95% -> 65%, p95 tăng 1132.5 -> 2152.5 ms. Hai ticket `T001`, `T002` đều cần lookup và có `tool_error=true`; gold priority=P2 nhưng hotfix trả P3. [Report candidate](../../submission/reports/rel-a511a8062e-candidate.json), [quan sát production sau override](../../submission/reports/cp5-production-hotfix.json). Hai trace trong [traced-hotfix.json](../../submission/reports/traced-hotfix.json): T001 `bd4908f3aed9f87a63bcd0bfb9de61e8`, T002 `3f91605773ff118d18973eaacbe67f9b`. [Ảnh lỗi tool T001](../../submission/evidence/cp5-hotfix-T001-tool.png), [ảnh lỗi tool T002](../../submission/evidence/cp5-hotfix-T002-tool.png) đều hiện 400 missing required parameter order_id. Chuỗi phát hành có trace cuối: blocked `rel-4f6f957a7d`, override `rel-cbbfa41a47`, rollback `rel-453ea16aba`; các evidence path nằm trong audit. [Quan sát production có trace](../../submission/reports/cp5-production-hotfix-traced.json).

Nếu chỉ giữ hai ngưỡng tuyệt đối trong policy gốc thì **vẫn bắt được lỗi này**, vì tool_error 100% vượt 5%; JSON 100% không vi phạm. Không thể kết luận phải có relative mới bắt hotfix này. Tuy nhiên relative chỉ rõ thêm drop score 10 điểm và latency tăng 90.1%; ví dụ temperature CP3 là trường hợp tuyệt đối đều đạt mà relative score_drop bắt regression.

Override dùng tên `emergency-promotion-v1`, ticket `INC-202604093`, reason `Lab incident drill: temporary emergency promotion to observe schema regression, rollback ready`. Audit giữ decision FAIL, action override-promoted. Thực tế nên giới hạn người có quyền, yêu cầu incident ticket, reviewer, thời hạn override, theo dõi ngay và chuẩn bị rollback. Override không được xóa/đổi kết quả gate.

Rollback: `python src/run.py rollback --to-version 2 --reason "Tool contract regression orderId vs order_id; restore validated v2" --ticket INC-202604093`. CLI có tracing/mirror client mất **2.663 giây** đo bằng Stopwatch; [log](../../submission/evidence/cp5-rollback-traced.txt). Lần offline trước đó mất 0.514 giây, được giữ trong log cũ. Chỉ dời nhãn registry tới bundle đã biết digest, không rebuild, không deploy code lại và không đợi eval. Đây là thời gian local, không đại diện SLA production.

[PR hotfix #2](https://github.com/HoangHongNgo/K5-Track2-DAY26-NgoHongHoang-2A202604093-LLMOps-AgentOps-Release-Observability/pull/2) không merge. [Actions đỏ](https://github.com/HoangHongNgo/K5-Track2-DAY26-NgoHongHoang-2A202604093-LLMOps-AgentOps-Release-Observability/actions/runs/48997358015), [ảnh](../../submission/evidence/cp5-actions-hotfix.png), [log](../../submission/evidence/cp5-actions-hotfix.txt). Workflow dispatch dùng registry production v2, test pass rồi eval gate exit 1 đúng ba check trên. File v3 vẫn nộp ở main như artifact bài lab; production label là v2.

Phòng ngừa: kiểm tra tool schema với backend trước khi phát hành, review mọi pinned field, luôn chạy gate so cùng tập ticket, cảnh báo tool error ngay và giữ override có audit. Không thay policy gốc để làm hotfix pass.

## 7. Bonus

B1: [tests/test_my_canary.py](../../tests/test_my_canary.py) kiểm tra session cũ giữ cohort khi ramp 5 -> 25 -> 50 -> 100 -> 0%, và abort trả danh sách canary đã sort để drain, session cũ giữ canary tới end_session, session mới stable kể cả set_percent lại sau abort. Hash ổn định chưa đủ: bucket=10 thuộc stable ở 5% nhưng canary ở 25% nếu tính lại mỗi lượt; cần lưu assignment.

B2: PSI **0.4013**, mức **drift**. Phân phối main -> peak: giao_tre 35% -> 57.5%, hang_hong 20% -> 5%, sai_dia_chi 25% -> 17.5%, hoan_tien 15% -> 10%, khac 5% -> 10%. [Log](../../submission/evidence/bonus-drift.txt). Bundle v2 không đổi nhưng score 90% -> 86.6667%, category 90% -> 75%, priority 95% -> 90%, escalate 85% -> 95%, JSON 100% -> 95%. Drift thay đổi tổ hợp ticket nên metric đổi dù output trên mỗi ticket vẫn deterministic; không suy ra model tự thay đổi.

Đề xuất theo dõi PSI >=0.1, cảnh báo >=0.2 sau hai cửa sổ đủ mẫu (ví dụ >=200 ticket/cửa sổ), kết hợp quality theo category và tool_error. Lab chỉ có 20 ticket nên không dùng một cửa sổ này để tự động rollback. So sánh cùng giờ/ngày và baseline mùa vụ để giảm báo động giả.

## 8. Khó khăn và kiểm chứng

- Ban đầu Langfuse 401 ở auth_check; đã đối chiếu file/env và kiểm tra bằng SDK lẫn CLI. Người dùng thay credential project và lưu .env, sau đó xác thực thành công, CP1 chạy hết và eval gửi trace. Cấu hình public identifier hiện tại được SDK 4.18.0 chấp nhận; không dùng yêu cầu tiền tố để kết luận credential sai. Không có lỗi quota Gemini trong lần chạy cuối.
- PR không tự sinh check; đã xác nhận Actions enabled, workflow active, thử push synchronize, rồi dùng workflow_dispatch. Giữ nguyên file workflow gốc.
- 71 test công khai + test bổ sung pass; [log](../../submission/evidence/pytest.txt). Test bổ sung kiểm tra thiếu/None ở mọi metric của cả baseline/candidate, denominator=0/âm, đúng biên ngưỡng, đủ năm check, override sai không promote/ghi audit, đầy đủ audit fields, digest lồng key và PSI category vắng mặt.
- Report đã replay khớp; phiên bản v1, data, policy, test công khai và các module khóa khác giữ nguyên.

## 9. Tự đánh giá tạm thời

Tự kiểm: C1 10/10 (4 ảnh, API và score); C2 15/15 (digest, baseline, filter version, 2 trace); C3 25/25 (gate và test biên); C4 17/20 và C5 18/20 (đã có trace/audit nhưng còn thiếu hình thức check tự động gắn PR); C6 8/10 (repo, report, artifact có đủ, chưa nộp LMS). Tổng tự ước lượng 93/100; bonus B1 5/5, B2 5/5. Đây là ước lượng, không phải kết quả chấm; test ẩn và coach quyết định.

Điểm học được: gate kiểm đủ bằng chứng trước chất lượng; override giữ nguyên FAIL và rollback khôi phục bundle đúng digest. Đã kiểm chứng dữ liệu ingest bằng cách đọc lại API, không chỉ dựa vào report có traced=true.

## 10. Tài liệu tham khảo và AI

- README, RULES, CHECKPOINTS, RUBRIC, SUBMISSION, docstring và dữ liệu mock trong repo.
- [Google ADK Workflow](https://github.com/google/adk-python/blob/main/docs/guides/workflow/workflow/index.md): edges và session state.
- [Langfuse Python API](https://python.reference.langfuse.com/langfuse), [score qua SDK](https://langfuse.com/docs/evaluation/evaluation-methods/scores-via-sdk).
- **OpenAI Codex** hỗ trợ đọc yêu cầu, triển khai TODO, viết test, thiết kế v2, chạy CLI/CI, phân tích report, soạn báo cáo và thao tác Git. Đây là phần triển khai có AI hỗ trợ theo yêu cầu người dùng; không tuyên bố học viên tự viết hay tự xác nhận mọi phần. Học viên cần đọc, kiểm chứng và giải thích được code trước khi nộp.
- Người dùng tự nộp link repo trên LMS; chưa có thao tác nộp LMS trong phiên này.

## 11. Rà soát bằng skill Langfuse

Đã cài và áp dụng [skill Langfuse](https://github.com/langfuse/skills/tree/main/skills/langfuse), đọc hướng dẫn instrumentation và [best practices hiện hành](https://langfuse.com/docs/observability/best-practices). [Biên bản](../../submission/evidence/langfuse-skill-audit.md) ghi phiên bản SDK và chỗ còn hạn chế. [Kiểm chứng server](../../submission/evidence/langfuse-server-verification.txt): truy hồi 521 observation bằng CLI chính thức, kiểm tag/metadata của Example 2, agent/token pipeline, subject/value/type/comment của score và đủ 60 trace v1/v2/hotfix với version/model/token/cost/user/session cùng tool ERROR. [Dữ liệu API](../../submission/evidence/langfuse-observations.json).

Trace link có dạng `https://jp.cloud.langfuse.com/project/cmxkmirb402acad0jmpebbl1k/traces/<trace_id>`; trace giữ private, nộp ảnh chụp để người chấm xem được, không tự mở rộng quyền truy cập project. Bạn có thể khám phá Tracing theo version, Sessions theo run_id, Users theo MSSV và Scores theo chất lượng trong project lab-day26.
