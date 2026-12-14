"""Phân tích bổ sung cho ANSWERS.md (chạy từ thư mục exercises/)."""
import sys
sys.path.insert(0, ".")
from _loader import load_impl

e1 = load_impl("ex01_unit_economics", "cost_calculator")
S, H = "claude-sonnet-5-5", "claude-haiku-5-5"
call = e1.Usage(uncached_input=3_000, output=400)
cs, ch = e1.request_cost(S, call), e1.request_cost(H, call)
a = e1.build_scenario(S, 3, 92); b = e1.build_scenario(H, 4, 70)
ca, cb = e1.cost_per_resolved_ticket(a), e1.cost_per_resolved_ticket(b)
print("== Bài 1")
print(f"per call: Sonnet ${cs:.4f}, Haiku ${ch:.4f} -> Haiku rẻ hơn {cs/ch:.1f}x")
print(f"per resolved: A ${ca:.4f}, B ${cb:.4f} -> B đắt hơn {cb/ca:.2f}x")
tot_b = sum(e1.ticket_cost(t) for t in b)
model_b = sum(e1.request_cost(m, u) for t in b for m, u in t.calls)
tool_b = sum(t.tool_cost_usd for t in b); hum_b = sum(t.human_escalation_cost_usd for t in b)
print(f"B tổng ${tot_b:.2f}: model ${model_b:.2f} ({model_b/tot_b:.1%}), tool ${tool_b:.2f} ({tool_b/tot_b:.1%}), human ${hum_b:.2f} ({hum_b/tot_b:.1%})")
# hoà vốn: (3.2 + 8h)/92 = (0.4 + 30h)/70
h = (70 * 3.2 - 92 * 0.4) / (92 * 30 - 70 * 8)
a2 = e1.cost_per_resolved_ticket(e1.build_scenario(S, 3, 92, human_cost_usd=h))
b2 = e1.cost_per_resolved_ticket(e1.build_scenario(H, 4, 70, human_cost_usd=h))
print(f"escalation hoà vốn h = ${h:.4f} -> A ${a2:.5f}, B ${b2:.5f}")

e3 = load_impl("ex03_cascade_pareto", "cascade")
data = e3.generate_eval_dataset()
ths = [round(0.1 * i, 1) for i in range(11)]
print("\n== Bài 3")
for hc in (0.0, 1.5):
    base = e3.large_only(data, hc)
    res = e3.sweep(data, ths, hc)
    best = e3.choose_threshold(res, 0.90)
    front = [r["threshold"] for r in e3.pareto_frontier(res)]
    print(f"human_cost={hc}: baseline ${base['cost_per_resolved']:.5f}, chọn th={best['threshold']} "
          f"${best['cost_per_resolved']:.5f} (tiết kiệm {1-best['cost_per_resolved']/base['cost_per_resolved']:.1%}), pareto={front}")
    for r in res:
        flag = "ĐẮT HƠN baseline" if r["cost_per_resolved"] > base["cost_per_resolved"] else ""
        print(f"   th={r['threshold']:.1f} res={r['resolution_rate']:.1%} ${r['cost_per_resolved']:.5f} {flag}")
    if hc == 0.0:
        th = e3.choose_threshold([e3.large_only(data, 1.5)] + e3.sweep(data, ths, 1.5), 0.0)
        print(f"   (với human 1.5, phương án rẻ nhất không cần gate: th={th['threshold']})")

e4 = load_impl("ex04_prompt_caching", "caching")
print("\n== Bài 4")
cached = e4.expected_request_cost(S, 8_000, 200, 500, hit_rate=0.8)
out = 500 * 10 / 1e6
print(f"output ${out:.5f} / ${cached:.5f} = {out/cached:.1%}; prefix ${cached-out-0.0004:.5f}; suffix $0.00040")
print(f"order-first: hit 2/10 = 20% < hoà vốn {e4.break_even_hit_rate(S):.1%}")
for hr in (0.2, 0.0):
    print(f"  hit {hr:.0%}: ${e4.expected_request_cost(S, 8_000, 200, 500, hit_rate=hr):.5f} vs không cache $0.02140")
print(f"Haiku hoà vốn 5m: {e4.break_even_hit_rate(H):.1%}, 1h: {e4.break_even_hit_rate(H, '1h'):.1%}")

e6 = load_impl("ex06_log_sampling", "sampler")
tr = e6.generate_traces()
keep = [t for t in tr if e6.must_keep_trace(t)]
err = sum(any(l["level"] in ("ERROR", "WARN") for l in t["logs"]) for t in tr)
slow = sum(t["latency_s"] > 10 for t in tr); exp = sum(t["cost_usd"] > 1 for t in tr)
print("\n== Bài 6")
print(f"must-keep traces: {len(keep)}/{len(tr)} ({len(keep)/len(tr):.1%}) -> {len(keep)*10} log; ERROR/WARN={err}, slow={slow}, cost>1={exp}")
normal_logs = (len(tr) - len(keep)) * 10
print(f"normal traces {len(tr)-len(keep)} -> {normal_logs} log, giữ {8538-len(keep)*10}")
print(f"giới hạn trên nếu không có must-keep: 1/(0.6*0.1+0.4*0.01) = {1/(0.6*0.1+0.4*0.01):.1f}x")
