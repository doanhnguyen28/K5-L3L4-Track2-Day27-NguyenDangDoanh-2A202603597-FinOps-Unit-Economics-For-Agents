# Bài làm Ngày 27 · FinOps

Họ tên: Nguyễn Đăng Doanh
Mã sinh viên: 2A202603597

> Trả lời ngắn gọn, dẫn số liệu bạn chạy được. Câu hỏi đầy đủ nằm trong README của từng bài.

## Kết quả chạy & deliverable

- `pytest -q` (trong `exercises/`): **55 passed**, 0 failed.
- **Cost ledger per resolved ticket** (bài 1): `outputs/ex01_cost_ledger.txt`
- **Showback report Markdown** (bài 2): `showback.md`
- **Router Pareto** (bài 3): `pareto.csv` + biểu đồ `outputs/pareto.png` (script vẽ: `outputs/plot_pareto.py`)
- **Script pass/fail cho mỗi lần cắt** (bài 7): `outputs/ex07_gate_results.txt` (cả 4 ứng viên, kèm exit code)
- Output các bài còn lại: `outputs/ex03_cascade.txt`, `outputs/ex04_caching.txt`, `outputs/ex05_trap.txt`, `outputs/ex06_sampling.txt`
- Số liệu phụ dùng để trả lời câu hỏi (hoà vốn escalation, cascade với human cost $1.5, phân rã log...):
  `outputs/extra_analysis.py` → `outputs/extra_analysis.txt`

Môi trường: Python venv `.venv` ở thư mục gốc repo, `numpy`, `pytest` (+ `matplotlib` chỉ để vẽ biểu đồ).

---

## Bài 1 · Unit economics

Output:
```
Request RAG (Sonnet 5.5, không cache): $0.0214
A · Sonnet: $0.0100/call, $0.1652/resolved ticket
B · Haiku : $0.0005/call, $0.6486/resolved ticket
```

1. **Per call** B (Haiku) rẻ hơn A (Sonnet) **20 lần** ($0.0005 vs $0.0100). Nhưng **per resolved ticket**
   B đắt hơn A **3.93 lần** ($0.6486 vs $0.1652). Lý do: B chỉ tự giải quyết 70/100 ticket nên 30 ticket phải
   escalate sang người. Tổng cost của B là $45.40, trong đó **human escalation $45.00 (99.1%)**; model call chỉ
   $0.20 (0.4%) và tool $0.20 (0.4%). Term chiếm gần hết cost của B là chi phí escalation sang người, chứ không phải token.
2. Gọi h là chi phí escalation mỗi ticket. Cost per resolved:
   A = (100·3·$0.01 + 100·$0.002 + 8h) / 92 = (3.2 + 8h)/92; B = (100·4·$0.0005 + 100·$0.002 + 30h)/70 = (0.4 + 30h)/70.
   Cho bằng nhau: 70(3.2 + 8h) = 92(0.4 + 30h) ⇒ 187.2 = 2200h ⇒ **h ≈ $0.085/ticket**
   (khi đó cả hai ≈ $0.0422/resolved ticket). Chỉ khi chi phí xử lý một ticket bởi người **dưới ~8.5 cent**
   thì B mới rẻ hơn hoặc bằng A; thực tế chi phí nhân sự CSKH cao hơn nhiều, nên A thắng.
3. "Requests served" và "per token" chỉ đo **đầu vào** (bao nhiêu call, bao nhiêu token), không đo **kết quả**
   (vấn đề của khách có được giải quyết không). Một model rẻ per token có thể: (a) cần nhiều call/retry hơn
   (B dùng 4 call/ticket so với 3), (b) giải quyết ít ticket hơn, đẩy cost sang người (escalation, khiếu nại,
   churn), và chi phí đó không nằm trên hoá đơn LLM. Nhìn dashboard token, đội vận hành thấy cost giảm 20 lần
   và tưởng là tối ưu thành công, trong khi cost thật trên mỗi đơn vị giá trị (resolved ticket) tăng gần 4 lần.
   Vì vậy KPI đúng phải là cost per resolved ticket, gộp cả tool cost và human cost.

## Bài 2 · Visibility & attribution

Log thiếu tag: `req-007` thiếu `user_id`, `req-008` thiếu `feature`. Tỉ lệ spend prod thiếu tag bắt buộc: **5.8%**
($0.01875 / $0.32375). Showback theo tenant (prod): acme $0.1320 (40.8%), lawfirm $0.1160 (35.8%),
startup_x $0.0487 (15.1%), **(untagged) $0.0270 (8.3%)**, tổng $0.3237. Xem đầy đủ trong `showback.md`.

1. Report trả lời: **acme tốn nhất** ($0.1320, 40.8% spend prod), lawfirm đứng thứ hai ($0.1160, 35.8%).
   Tuy vậy phần `(untagged)` là **$0.0270 (8.3%)**, **lớn hơn khoảng cách giữa acme và lawfirm ($0.0160)**.
   Nghĩa là thứ hạng chưa chắc chắn: nếu `req-012` (user `u_007`, không có tag tenant lẫn `team_id`) thuộc
   lawfirm thì lawfirm sẽ là $0.1430 và vượt acme. Câu trả lời đúng cho CFO là "acme tốn nhất, với 8.3% spend
   chưa attribute được và đủ lớn để đổi thứ hạng top 2". Cũng lưu ý `req-010` không có tag tenant mà phải
   fallback sang `team_id`, và dòng dev (`internal`, $0.15) cùng staging ($0.007) đã bị loại khỏi showback prod.
2. Luật ở gateway (ví dụ LiteLLM pre-call hook / proxy middleware):
   - Với request có `env:prod` (hoặc mọi API key prod): **từ chối (HTTP 400) nếu thiếu `user_id`, `feature`, `model`**,
     trả lỗi rõ ràng để client sửa. Riêng `model` luôn do gateway điền nên không bao giờ thiếu.
   - Tránh chặn nhầm: (a) **tự suy ra tag từ API key / virtual key** (key được cấp gắn sẵn `tenant`, `feature`
     mặc định), nên client hợp lệ không cần tự gửi; (b) với job hệ thống không có người dùng (batch, cron),
     cho phép `user_id` dạng service account (`svc:<job>`) thay vì null; (c) triển khai theo hai pha:
     **pha 1 log-only/warn** (đo xem ai thiếu tag, thông báo cho đội sở hữu), **pha 2 enforce** sau khi tỉ lệ
     thiếu tag gần 0. Tag hỏng (`broken-tag`) chỉ bị bỏ qua, không làm request fail.
   - Dashboard theo dõi `untagged_share` hằng ngày, alert khi > 0.
3. **Bắt đầu bằng showback.** Dữ liệu tag hiện vẫn chưa sạch (5.8% spend thiếu tag bắt buộc, 8.3% không có
   tenant), nên tính tiền thật (chargeback) sẽ gây tranh cãi. Showback giúp các tenant/đội quen với số liệu, sửa
   tag, và thống nhất cách phân bổ phần dùng chung (system prompt, cache, eval) trước. Rủi ro: showback
   **không có hậu quả tài chính**, nên các đội có thể xem report rồi bỏ qua, không thay đổi hành vi, và cost tiếp
   tục tăng. Cách giảm rủi ro: đặt budget/alert cho từng tenant, review hằng tháng, và đặt sẵn mốc chuyển sang
   chargeback khi `untagged_share` < 1%.

## Bài 3 · Routing & cascade theo Pareto

Baseline 100% Sonnet: resolution 98.3%, **$0.00819/resolved**. Bảng quét ngưỡng trong `outputs/ex03_cascade.txt`,
biểu đồ trong `outputs/pareto.png`.

| th | escalate | resolution | $/resolved | gate 90% |
|---:|---:|---:|---:|:---:|
| 0.0–0.3 | 0.0% | 81.8% | 0.00049 | FAIL |
| 0.5 | 10.7% | 87.4% | 0.00145 | FAIL |
| **0.6** | **17.4%** | **90.5%** | **0.00199** | **PASS** |
| 0.7 | 24.0% | 93.8% | 0.00249 | PASS |
| 0.9 | 70.7% | 98.0% | 0.00620 | PASS |
| 1.0 | 100% | 98.3% | 0.00860 | PASS |

1. Với gate 90%, ngưỡng được chọn là **0.6** (resolution 90.5%, escalate 17.4%, $0.00199/resolved).
   So với gọi thẳng Sonnet ($0.00819), tiết kiệm **≈ 75.6%** cost per resolved ticket (giảm khoảng 4.1 lần).
   Ngưỡng 0.6 nằm trên đường Pareto.
2. Với `human_cost_usd=1.5`, kết quả đổi hẳn: baseline Sonnet còn **$0.03413/resolved**, còn **mọi ngưỡng
   cascade đều đắt hơn baseline**. `choose_threshold` (gate 90%) chọn **th = 1.0** ($0.03454), nhưng vẫn đắt hơn
   Sonnet-only 1.2%. Ngưỡng 0.6 vọt lên $0.15945 (gấp 4.7 lần baseline). Đường Pareto chỉ còn một điểm (th=1.0).
   Lý do: khi mỗi ticket không giải quyết được tốn $1.5, mỗi điểm % resolution mất đi đắt hơn rất nhiều so với
   phần tiền token tiết kiệm được (Haiku chỉ tiết kiệm khoảng $0.004/ticket so với Sonnet). Ngưỡng tối ưu bị đẩy
   lên cao (gần như escalate hết) và phương án tốt nhất thực tế là **gọi thẳng Sonnet**. Đây chính là bài học
   của bài 1: tối ưu token mà làm giảm resolution sẽ lỗ khi tính chi phí con người.
3. Ở **ngưỡng 1.0** cascade đắt hơn gọi thẳng Sonnet ($0.00860 so với $0.00819, khi human_cost=0). Ở ngưỡng này
   100% ticket bị escalate: mỗi ticket **trả cả call Haiku lẫn call Sonnet**, mà câu trả lời cuối cùng vẫn là của
   Sonnet nên resolution không tăng (98.3% như baseline). Call Haiku trở thành chi phí thuần (~5% cost Sonnet).
   Tổng quát: cascade chỉ lời khi phần ticket Haiku tự xử lý đủ nhiều để bù cho phần "trả hai lần" của các ticket
   bị escalate. Khi escalation rate tiến về 100%, cascade luôn đắt hơn Sonnet-only. Với human_cost=1.5 thì mọi
   ngưỡng đều đắt hơn (xem câu 2).
4. Trước khi đưa ngưỡng vào production cần kiểm:
   - **Eval trên dữ liệu thật**: tập ticket lịch sử có nhãn, đúng phân bố production (tỉ lệ dễ/khó, ngôn ngữ,
     tenant), đủ lớn để có khoảng tin cậy. 90.5% rất sát gate 90%, nên chỉ cần dao động nhỏ là fail; cần biên an
     toàn hoặc chọn 0.7.
   - **Calibration của confidence**: Haiku có confidence calibrate tốt không, có ổn định qua các phiên bản model
     và prompt không. Đổi model/prompt thì phải quét lại ngưỡng.
   - **Chất lượng theo từng lát**: resolution theo tenant, feature, loại ticket; tránh trường hợp trung bình qua
     gate nhưng một nhóm khách (ví dụ hoàn tiền, khiếu nại) bị giảm mạnh.
   - **Chi phí escalation sang người thật** (câu 2 cho thấy nó đổi hoàn toàn quyết định) và cost của lỗi sai
     (trả lời sai nhưng tự tin).
   - **Latency/TTFT**: ticket bị escalate chịu thêm độ trễ của hai lần gọi; kiểm p95 so với SLO (bài 7).
   - Triển khai dần: shadow mode → canary vài % traffic → theo dõi online metrics, có rollback.

## Bài 4 · Prompt caching

Output: không cache **$0.02140/req → $64,200/tháng**; cache hit 80% **$0.01004/req → $30,120/tháng** (giảm 53%).
Hit rate hoà vốn (Sonnet): **TTL 5m 20.8%**, **TTL 1h 51.3%**. Prefix ổn định trước: 9 hit / 1 miss;
order ID lên đầu: 2 hit / 8 miss.

1. Từ h·r + (1−h)·w = 1 ⇒ h = (w − 1)/(w − r). Với Sonnet (r = 0.05):
   **TTL 5m: 0.25/1.20 = 20.8%**; **TTL 1h: 1/1.95 = 51.3%** (Haiku, r = 0.10: 21.7% và 52.6%).
   Nên trả thêm cho TTL 1h khi **khoảng cách giữa các request dùng chung prefix thường lớn hơn 5 phút nhưng nhỏ
   hơn 1 giờ** (traffic thưa, ban đêm, tenant nhỏ, agent loop có tool call chậm, batch job chạy rải rác). Khi đó
   TTL 5m liên tục hết hạn và phải ghi lại (hit thực tế dưới 20.8%, cache lỗ), còn TTL 1h giữ được hit rate trên
   51.3%. Nếu traffic dày (request cách nhau dưới 5 phút) thì TTL 5m đã đạt hit cao mà write premium rẻ hơn
   (1.25× so với 2×), nên không cần 1h.
2. Prompt cache khớp theo **prefix chính xác từ token đầu tiên**. Khi đặt order ID (khác nhau mỗi khách) lên đầu,
   mọi prompt khác nhau ngay từ segment đầu, nên `shared_prefix_tokens` = 0 và khoá cache (gồm cả order ID) là duy
   nhất cho mỗi đơn. Chỉ khi cùng một đơn hỏi lại thì mới hit (2/10 trong mô phỏng, A1 và B2 lặp lại). Mỗi miss
   vẫn **ghi** toàn bộ 8,000 token system/policy/tools vào cache với hệ số 1.25×, nên trả write premium mà gần
   như không bao giờ đọc lại. Hit 20% dưới mức hoà vốn 20.8%, nên cost/request là $0.02156, cao hơn không cache
   ($0.02140); hit 0% thì lên $0.02540 (+19%). Bài 7 thấy đúng hiện tượng này: ứng viên "order ID lên đầu" có
   cost +11%. Cách sửa: phần ổn định (system → policy → tools) đứng trước, đặt cache breakpoint sau tools, phần
   thay đổi (order ID, câu hỏi) đặt sau breakpoint.
3. Sau khi cache (hit 80%), cost một request là $0.01004, gồm: output 500 token × $10/MTok = **$0.00500
   (≈ 49.8%)**, prefix $0.00464 (46.2%), suffix $0.00040 (4%). **Output chiếm khoảng một nửa** và trở thành khoản
   lớn nhất. Đòn bẩy tiếp theo là **giảm output token**: giới hạn `max_tokens`, yêu cầu trả lời ngắn hoặc
   structured output, bỏ phần lặp lại câu hỏi, giới hạn reasoning/thinking budget (reasoning tính giá output).
   Sau đó là **routing/cascade** sang model rẻ hơn cho câu dễ (bài 3, giảm cả giá input lẫn output), **Batch API**
   (−50%) cho tác vụ không cần realtime, và tăng hit rate lên trên 80% (TTL phù hợp, chuẩn hoá prefix).
4. (Tuỳ chọn) **Chưa làm**: không chạy thí nghiệm trên llama.cpp. Dự đoán dựa trên mô phỏng: với layout
   "prefix ổn định trước", KV cache của ~8,000 token đầu được tái sử dụng nên TTFT chỉ phụ thuộc ~200 token
   suffix; với "order ID lên đầu", mỗi request phải prefill lại toàn bộ ~8,200 token nên TTFT cao hơn nhiều lần.

## Bài 5 · Semantic-cache trap

| ngưỡng | hits | false hits | false-hit rate | với entity guard |
|---:|---:|---:|---:|---|
| 0.80 | 11 | 8 | 73% | 3 hits, 0 false |
| 0.85 | 8 | 7 | **88%** | 1 hit, 0 false |
| 0.90 | 7 | 6 | 86% | 1 hit, 0 false |
| 0.95 | 0 | 0 | 0% | 0 hits |

1. Ở ngưỡng 0.85, cache có 8 hit, trong đó **7 là false hit, false-hit rate ≈ 88%**. Chỉ một paraphrase thật
   ("giao hàng vào chủ nhật") được hit. Hậu quả với khách: nhận **câu trả lời của người khác**. Ví dụ hỏi đơn
   #48291 nhưng nhận trạng thái giao hàng của #48213, báo "đã hoàn tiền" cho đơn #77102 trong khi chưa hoàn,
   hủy nhầm đơn hoặc nói nhầm là đã hủy (#55501 / #55510), báo mã SALE20 còn dùng được vì SALE50 còn dùng được.
   Nghiêm trọng nhất là trường hợp số điện thoại: trả về danh sách đơn của **số điện thoại khác**, tức **lộ dữ
   liệu cá nhân (PII)** của khách khác. Hậu quả: khách mất niềm tin, ticket khiếu nại (tốn thêm human cost), rủi
   ro pháp lý về bảo vệ dữ liệu. Tiền tiết kiệm được từ cache nhỏ hơn nhiều so với thiệt hại này.
2. Tăng lên 0.95 thì hết false hit nhưng **cũng hết mọi hit** (0 hit / 16 cặp): cache trở nên vô dụng, vẫn trả
   cost embedding và lookup cho mỗi request mà không tiết kiệm được gì. Vấn đề gốc là **similarity không phân biệt
   được near-miss với paraphrase**: các cặp near-miss (khác 1–2 chữ số) có similarity 0.83–0.93, **cao hơn** phần
   lớn paraphrase thật (0.51–0.92). Không có ngưỡng nào tách được hai nhóm, vì hai phân bố chồng lên nhau theo
   chiều ngược. Similarity cao chỉ nói hai câu "trông giống nhau", không nói chúng có cùng đáp án. Cần thêm tín
   hiệu khác (entity guard, chỉ cache câu hỏi chung không có dữ liệu cá nhân, phân vùng cache theo user/tenant).
3. Entity guard chỉ so **các từ có chữ số**, nên bỏ sót các khác biệt mang nghĩa không chứa chữ số:
   - **Phủ định / đối nghĩa**: "Có giao hàng chủ nhật **không**?" và "Shop **không** giao chủ nhật à?";
     "đơn đã giao" và "đơn **chưa** giao"; "muốn **hủy**" và "muốn **đặt lại**".
   - **Ngày tháng, số lượng viết bằng chữ**: "giao **thứ hai**" và "giao **thứ ba**", "**hai** món" và "**ba** món",
     "tháng **mười**", "**hôm qua**" và "**hôm nay**".
   - **Thực thể là tên riêng, không có số**: tên sản phẩm, màu, size chữ (M/L), thành phố ("ship **Hà Nội**" và
     "ship **Đà Nẵng**"), phương thức thanh toán, tên khách.
   - **Ngữ cảnh ngầm**: "đơn **của tôi** đang ở đâu?" không có mã đơn, nên guard cho qua nhưng mỗi user có đáp án
     khác. Phải phân vùng cache theo user/session hoặc không cache những câu phụ thuộc trạng thái cá nhân.
   - Ngược lại guard cũng có thể **chặn nhầm** (false negative), ví dụ "đơn #48213" và "đơn 48213 nhé" là cùng
     entity sau khi chuẩn hoá, nhưng "1 món" và "một món" thì lệch nhau.
4. (Tuỳ chọn) **Không đo được**: không có `GEMINI_API_KEY` trong môi trường nên chưa chạy embedding thật. Lập luận:
   embedding thật hiểu ngữ nghĩa nên paraphrase (với trigram phần lớn chỉ 0.51–0.83) sẽ có điểm cao hơn, nhưng
   near-miss gần như giống hệt về chữ và ngữ nghĩa (chỉ khác một mã số, mà embedding vốn kém nhạy với chữ số)
   nên **vẫn có điểm rất cao, thường > 0.9**. Bẫy vì vậy **nặng thêm** theo nghĩa vận hành: điểm của mọi thứ dồn
   lên cao, đội vận hành tự tin đặt ngưỡng 0.85–0.9 vì paraphrase hit tốt, và near-miss lọt qua cùng lúc. Hai
   nhóm vẫn không tách được bằng ngưỡng, nên guard dựa trên entity/rule là bắt buộc chứ không phải tuỳ chọn.

## Bài 6 · Log sampling

Output: **50,000 log → giữ 8,538 (giảm 5.9×)**; ERROR giữ được **98/98**. Với 1M log/ngày, 4 KB/log:
**$2.10/ngày → $0.36/ngày**.

1. Mức giảm đo được là **5.9×**, thấp hơn mức "10–100×" trên slide vì:
   - **Tỉ lệ trace bắt buộc giữ cao**: 567/5,000 trace (11.3%) rơi vào luật giữ 100% (369 có ERROR/WARN, 176
     chậm > 10s, 45 cost > $1, có trùng lặp). Phần này tạo 5,670 log, **chiếm 66% số log giữ lại**. Dữ liệu giả lập
     cố ý có tỉ lệ lỗi/chậm cao (5% WARN, 2% ERROR, 3% slow), production khoẻ thường thấp hơn nhiều.
   - **Log mix chủ yếu là INFO**: mỗi trace 6 INFO + 4 DEBUG. Kể cả khi không có trace bắt buộc giữ, mức giảm tối
     đa chỉ là 1 / (0.6·10% + 0.4·1%) ≈ **15.6×**. Slide giả định hệ thống thật có DEBUG/verbose chiếm đa số
     (tool I/O, prompt dump), nơi 1% DEBUG cho ra mức giảm hàng chục lần.
2. Dùng chung `bucket(trace_id)` để **giữ hoặc bỏ cả trace một cách nhất quán**: nếu trace được giữ ở mức DEBUG
   (bucket < 1%) thì cũng được giữ toàn bộ INFO (vì 1% < 10%), nên trace được chọn là **trace hoàn chỉnh**, đọc
   được từ đầu tới cuối agent loop. Nếu tung đồng xu riêng cho từng log, mỗi trace chỉ còn vài log rời rạc (bước 2
   có, bước 3 mất), không tái dựng được luồng agent và không debug được. Ngoài ra hash theo trace_id là
   **deterministic**: nhiều service/collector khác nhau (gateway, tool server, LLM proxy) tự quyết định giống nhau
   mà không cần phối hợp, và chạy lại cho ra cùng kết quả.
3. Head sampling quyết định giữ/bỏ **ngay lúc trace bắt đầu**, khi chưa biết trace sẽ chạy bao lâu, tốn bao nhiêu,
   hay có lỗi không. Với tỉ lệ 10%/1% nó sẽ **bỏ khoảng 90% trace chậm > 10s và trace cost > $1**, đúng những trace
   quan trọng nhất cho SRE (điều tra p95/p99 latency, agent loop vô hạn, tool treo) và FinOps (outlier cost, prompt
   phình to, retry storm). Trong dữ liệu này là khoảng 158/176 trace chậm và 40/45 trace đắt bị mất. Tail sampling
   buffer cả trace rồi mới quyết định dựa trên latency, cost và lỗi cuối cùng.
4. Một số cách điều chỉnh mà không vượt ngân sách log:
   - **Giữ baseline nhỏ nhưng là trace đầy đủ**: ví dụ 0.5–1% trace bình thường được giữ đủ mọi level (cùng cơ chế
     bucket), đủ thấy pattern request bình thường mà volume chỉ tăng khoảng 1%.
   - **Tách metrics khỏi logs**: pattern bình thường (latency, số bước loop, token, tool call count) đưa vào
     metrics/aggregate (rẻ, không sampling), log chi tiết chỉ cần cho mẫu.
   - **Sampling theo chiều**: đảm bảo mỗi feature/tenant/model có tối thiểu N trace/giờ (stratified hoặc
     rate-limited sampling), tránh feature ít traffic bị mất hết.
   - **Ingest nhưng không index**: giữ toàn bộ log trong archive rẻ (S3, ingest $0.10/GB), chỉ index phần sample
     ($1.70/1M event là khoản đắt hơn). Khi cần thì rehydrate.
   - **Bật tạm thời**: tăng tỉ lệ sampling theo feature flag trong cửa sổ debug ngắn, có TTL tự tắt.
   - Đặt **budget/alert cho log cost** (ví dụ dựa trên `log_cost`) để kiểm soát khi tăng tỉ lệ.

## Bài 7 · Cut-validation gate

| Ứng viên | eval | p95 latency | p95 TTFT | Δ cost | Kết quả |
|---|---:|---:|---:|---:|---|
| cascade ngưỡng 0.6 | 0.905 | 3900 ms | 700 ms | −76% | **PASS** (exit 0) |
| 100% Haiku | 0.818 | 1900 ms | 300 ms | **−94%** | FAIL: `eval_below_min`, `eval_regression` |
| order ID lên đầu | 0.920 | 3350 ms | 560 ms | +11% | FAIL: `no_savings` |
| scale-to-zero ban đêm | 0.920 | 9400 ms | 8900 ms | −17% | FAIL: `latency_p95`, `ttft_p95` |

SLO: eval ≥ 0.90, giảm tối đa 0.02 so với baseline, p95 latency ≤ 4000 ms, p95 TTFT ≤ 800 ms.

1. Rẻ nhất là **100% Haiku 5.5** ($0.00049/resolved, rẻ hơn baseline 94%). Nó bị loại vì chất lượng: eval
   **0.818 < 0.90** (`eval_below_min`) và giảm **0.102** so với baseline 0.92, vượt mức cho phép 0.02
   (`eval_regression`). Khớp với bài 3: Haiku đơn lẻ chỉ resolution 81.8%. Như bài 1 đã chỉ ra, khoảng 10 điểm %
   ticket không giải quyết được sẽ chuyển thành chi phí người và trải nghiệm xấu, lớn hơn nhiều so với tiền token
   tiết kiệm được. Rẻ per call không có nghĩa là rẻ per resolved ticket.
2. Scale-to-zero FAIL vì cold start: 2/20 request (10%) bị TTFT 8.9–9.3s. Với p95 nearest-rank trên 20 mẫu
   (phần tử thứ 19), chỉ cần 2 request lạnh là p95 nhảy lên 8900 ms, gấp 11 lần SLO 800 ms. Một số cách giữ phần
   lớn khoản tiết kiệm 17%:
   - **Scale-to-one thay vì scale-to-zero** ban đêm: giữ 1 replica ấm (min_replicas = 1, có thể dùng GPU nhỏ hơn
     hoặc model đã quantize), vẫn cắt phần lớn replica dư nhưng loại bỏ cold start.
   - **Pre-warm theo lịch**: scale up trước khung giờ traffic tăng trở lại (ví dụ 6h sáng) dựa trên forecast,
     thay vì đợi request đầu tiên.
   - **Fallback sang API managed khi đang cold start**: nếu không có replica sẵn sàng, router gửi request sang
     API provider (Haiku/Sonnet) trong lúc instance khởi động. Request đầu vẫn nhanh, chỉ trả giá API cho vài
     request ban đêm.
   - Rút ngắn cold start (cache model weights trên local NVMe, snapshot container, model nhỏ hơn).
   Sau khi chỉnh cần chạy lại gate với latency đo thật.
3. Mục đích của một lần "cắt cost" là giảm cost. Nếu cost không giảm (ở đây **tăng 11%**, $0.0091 so với
   $0.00819) thì thay đổi đó chỉ thêm rủi ro và độ phức tạp (cấu hình cache, một biến thể prompt mới cần maintain,
   một điểm có thể lỗi) mà không có lợi ích, nên không có lý do để ship. Trường hợp này còn cho thấy **bug cấu
   hình**: bật cache nhưng order ID đứng đầu làm hit rate gần 0 và phải trả write premium (bài 4). Gate fail thì
   bug được bắt trước khi lên production, thay vì để hoá đơn cuối tháng phát hiện. Gate fail cả khi cost bằng
   baseline (`>=`) để buộc mọi thay đổi chứng minh được tiết kiệm có thật, không chấp nhận "trung tính" theo mặc
   định.
4. Gắn script vào:
   - **CI/CD của repo cấu hình router/prompt/model**: mọi PR đổi model, ngưỡng cascade, prompt layout, cấu hình
     cache, cấu hình autoscaling đều phải chạy eval offline → sinh file candidate JSON → chạy `gate.py` với
     baseline hiện tại. Exit code 1 thì chặn merge (required status check).
   - **Trước khi rollout cấu hình router/gateway** (bước release pipeline): chạy lại trên số liệu shadow/canary
     (latency, TTFT, cost đo thật trên một phần nhỏ traffic) trước khi tăng lên 100%. Fail thì tự động rollback.
   - **Định kỳ (nightly/weekly)** so sánh production với baseline để phát hiện drift (giá provider đổi, model
     update, phân bố ticket đổi).
   - **Quyền override**: không để người viết PR tự override. Override cần **2 bên phê duyệt**: owner sản phẩm/chất
     lượng (eng lead hoặc on-call SRE chịu trách nhiệm SLO) và FinOps owner cho phần cost. Override phải có lý
     do ghi lại (ticket/ADR), có thời hạn, và được log để audit. Ví dụ hợp lệ: hotfix khẩn cấp khi provider sự cố,
     hoặc chủ động đánh đổi một ít eval để lấy tiết kiệm lớn đã được duyệt. Riêng các SLO liên quan an toàn/PII
     thì không được override.
