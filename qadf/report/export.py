"""결과 내보내기: JSON / CSV / Markdown / HTML."""

from __future__ import annotations

import csv
import html
import json
from pathlib import Path


def _pct(v):
    return "-" if v is None else f"{v * 100:.1f}%"


def _ci(ci):
    return "-" if not ci or ci[0] is None else f"[{ci[0] * 100:.0f}–{ci[1] * 100:.0f}%]"


def strip_private(evaluation: dict) -> dict:
    return {k: v for k, v in evaluation.items() if not k.startswith("_")}


def write_all(out: Path, evaluation: dict, classes: list[dict], class_summary: dict, experiment: dict | None,
              human: dict | None = None) -> list[Path]:
    out.mkdir(parents=True, exist_ok=True)
    files = []
    bundle = {"evaluation": strip_private(evaluation), "delegation_summary": class_summary,
              "delegation": classes, "experiment": experiment, "human_measured": human}
    p = out / "report.json"
    p.write_text(json.dumps(bundle, ensure_ascii=False, indent=1), encoding="utf-8")
    files.append(p)

    p = out / "delegation.csv"
    with p.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["test_id", "title", "requirement_ids", "area", "level", "level_name", "score", "reliability",
                    "measured_recall", "human_intervention_reason", "reasons"])
        for c in classes:
            w.writerow([c["test_id"], c["title"], " ".join(c["requirement_ids"]), c["area"], c["level"],
                        c["level_name"], c["score"], c["reliability"], c["measured_recall"],
                        c["human_intervention_reason"] or "", " | ".join(c["reasons"])])
    files.append(p)

    p = out / "metrics_by_area.csv"
    with p.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["group", "key", "detected", "trials", "distinct_faults", "recall", "ci_low", "ci_high", "reliability"])
        for grp in ("by_fault_area", "by_severity", "by_split"):
            for k, v in evaluation[grp].items():
                w.writerow([grp, k, v["detected"], v["trials"], v["distinct_faults"], v["recall"], v["ci95"][0],
                            v["ci95"][1], v["reliability"]])
        for k, v in evaluation["fpr_by_test_area"].items():
            w.writerow(["fpr_by_test_area", k, v["fail_on_clean"], v["executed"], "", v["fpr"], v["ci95"][0],
                        v["ci95"][1], ""])
    files.append(p)

    if experiment:
        p = out / "experiment.csv"
        with p.open("w", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f)
            keys = ["group", "kind", "human_tests_per_suite", "human_ratio", "residual_faults_per_repeat",
                    "residual_rate", "severe_missed_rate", "caught_by_human_rate", "human_minutes_per_suite",
                    "ai_minutes_per_suite", "note"]
            w.writerow(keys)
            for g in experiment["groups"]:
                w.writerow([g.get(k, "") for k in keys])
        files.append(p)

    md = render_markdown(evaluation, classes, class_summary, experiment, human)
    p = out / "report.md"
    p.write_text(md, encoding="utf-8")
    files.append(p)
    p = out / "dashboard.html"
    p.write_text(render_html(evaluation, classes, class_summary, experiment, human), encoding="utf-8")
    files.append(p)
    return files


def render_markdown(ev, classes, cs, exp, human) -> str:
    o = ev["overall"]
    L = []
    L.append(f"# QADF 리포트 — {', '.join(ev['runs'])}\n")
    L.append(f"> 결과 성격: **{ev['label']}** · 계획: `{ev['plan'].get('planner')}`"
             f" {ev['plan'].get('model', '')} · 분할: {', '.join(ev['splits'])} · 반복 {ev['repeats']}회"
             f" · 테스트 {ev['n_tests']}개 · 결함 {ev['n_faults']}개\n")
    if ev["plan"].get("planner") == "scripted":
        L.append("> ⚠ scripted 계획은 결함 목록을 아는 작성자(Claude)가 쓴 기준선이다. AI 독립 평가 수치가 아니다.\n")
    L.append("## 전체 지표\n")
    L.append("| 지표 | 값 | 95% CI | 표본 |\n|---|---|---|---|")
    L.append(f"| Recall (결함 단위, 과반 반복 탐지) | {_pct(o['fault_level_recall'])} | {_ci(o['fault_level_ci95'])} | 결함 {o['faults_detected']}/{o['faults_total']} |")
    L.append(f"| Recall (결함×반복 시행) | {_pct(o['recall'])} | {_ci(o['recall_ci95'])} | 결함×반복 {o['fault_trials']} |")
    L.append(f"| Precision | {_pct(o['precision'])} | {_ci(o['precision_ci95'])} | FAIL 보고 {o['tp_findings'] + o['fp_findings']} |")
    L.append(f"| F1 | {o['f1'] if o['f1'] is not None else '-'} | | |")
    L.append(f"| False Positive Rate (정상 버전 FAIL) | {_pct(o['false_positive_rate'])} | {_ci(o['fpr_ci95'])} | |")
    L.append(f"| False Negative Rate | {_pct(o['false_negative_rate'])} | | |")
    L.append(f"| 요구사항 커버리지(실행 기준) | {_pct(o['requirement_coverage_executed'])} | | 미커버: {', '.join(o['uncovered_requirements']) or '없음'} |")
    L.append(f"| 테스트 실행률 (PASS+FAIL) | {_pct(o['execution_rate'])} | | {o['status_counts']} |")
    L.append(f"| 판정 일관성 (반복 간) | {_pct(o['verdict_consistency'])} | | 불일치 {len(o['inconsistent_cases'])}건 |")
    L.append(f"| 판정-증빙 일치율 (독립 재계산) | {_pct(o['evidence_agreement'])} | | |")
    L.append(f"| 무결성 위반 | {o['integrity_violations']} | | |")
    L.append(f"| 실행 시간 | {o['run_seconds']}초 | | 테스트당 평균 {o['mean_test_seconds']}초 |")
    llm = ev["llm"]
    L.append(f"| LLM 호출 / 토큰 | {llm['calls']}회 / 입력 {llm['input_tokens']:,} · 출력 {llm['output_tokens']:,} | | "
             f"비용 {llm['cost_usd'] if llm['cost_usd'] is not None else llm['cost_note']} |")
    L.append("")
    if o["inconsistent_cases"]:
        L.append(f"반복 간 판정이 달랐던 경우: {', '.join(o['inconsistent_cases'])}\n")
    for title, key in (("심각도별 탐지율", "by_severity"), ("결함 영역별 탐지율", "by_fault_area"), ("분할별", "by_split")):
        L.append(f"## {title}\n")
        L.append("| 구분 | 탐지/시행 | Recall | 95% CI | 결함 종류 수 | 신뢰성 |\n|---|---|---|---|---|---|")
        for k, v in ev[key].items():
            L.append(f"| {k} | {v['detected']}/{v['trials']} | {_pct(v['recall'])} | {_ci(v['ci95'])} | "
                     f"{v['distinct_faults']} | {v['reliability']} |")
        L.append("")
    L.append("## 결함별 탐지\n")
    L.append("| 결함 | 분할 | 유형 | 심각도 | 탐지/반복 | 잡은 테스트 |\n|---|---|---|---|---|---|")
    for fid, v in ev["per_fault"].items():
        L.append(f"| {fid} | {v['split']} | {v['type']} | {v['severity']} | {v['detected']}/{v['trials']} | "
                 f"{', '.join(v['by_tests']) or '— (미탐)'} |")
    L.append("")
    if ev["false_positives"]:
        L.append("## 오탐(FP) 목록 (엄격 기준: 결함의 요구사항과 다른 테스트의 FAIL)\n")
        bd = ev.get("false_positive_breakdown") or {}
        if bd:
            L.append(f"- 분류: 결함의 다른 증상(clean 에선 FAIL 없음) {bd.get('fault_side_effect', 0)}건 · "
                     f"헛경보 {bd.get('false_alarm', 0)}건 — Precision 수치는 엄격 기준 그대로\n")
        kind_ko = {"fault_side_effect": "다른 증상", "false_alarm": "헛경보"}
        for x in ev["false_positives"][:30]:
            L.append(f"- [{kind_ko.get(x.get('kind'), '?')}] {x['variant']} r{x['repeat']} `{x['test_id']}` — {x['reason']}")
        L.append("")
    if ev.get("confidence_calibration"):
        c = ev["confidence_calibration"]
        L.append("## AI 자기 확신도 vs 실제\n")
        L.append(f"- 기대값이 맞은 테스트 평균 확신도 {c['mean_conf_correct_expectation']}, "
                 f"틀린 테스트({c['n_wrong']}개) 평균 확신도 {c['mean_conf_wrong_expectation']}\n")
    sy = ev.get("systematic")
    if sy:
        c = sy["confusion"]
        L.append("## 요구사항 단위 판정 정확성 (§20)\n")
        L.append(f"> {sy['definition']}. 결함 변형의 무관한 요구사항과 판정 없음(NOT_RUN 등)은 제외\n")
        L.append("| 지표 | 값 | 95% CI | 분모 |\n|---|---|---|---|")
        L.append(f"| TP / FN(False PASS) / TN / FP | {c['TP']} / {c['FN_false_pass']} / {c['TN']} / {c['FP']} | | {c['n']} |")
        L.append(f"| Accuracy | {_pct(sy['accuracy'])} | {_ci(sy['accuracy_ci95'])} | TP+TN+FP+FN |")
        L.append(f"| False PASS Rate (AI PASS 중 실제 결함) | {_pct(sy['false_pass_rate'])} | {_ci(sy['false_pass_rate_ci95'])} | FN+TN |")
        L.append(f"| Miss Rate (실제 결함 중 놓침, 시행 단위) | {_pct(sy['miss_rate_case'])} | | TP+FN |")
        L.append(f"| 고유 결함 미탐률 | {_pct(sy['fault_miss_rate'])} | 단측 95% 상한 {_pct(sy['fault_miss_upper95_one_sided'])} | 고유 결함 {sy['unique_faults']} |")
        L.append(f"| 반복 미탐 횟수(결함×반복) / 고유 미탐 결함 | {sy['repeated_miss_count']} / {len(sy['unique_missed_faults'])} | | |")
        L.append(f"\n- 상한 계산: {sy['fault_miss_upper_note']}\n")
        dv = sy.get("detection_views")
        if dv:
            L.append("| 탐지 기준 (결함 단위) | 탐지 | 비율 | 정의 |\n|---|---|---|---|")
            for k, name in (("strict", "엄격(기본)"), ("symptom", "증상"), ("signal", "이상 신호")):
                x = dv[k]
                L.append(f"| {name} | {x['detected']}/{x['total']} | {_pct(x['rate'])} | {x['def']} |")
            L.append("\n> 엄격과 신호의 차이 = AI 실행 중 이상이 보였는데 결함으로 보고되지 않은 결함. 사람 검토 대상.\n")
        L.append("## 체계적 False PASS (§14)\n")
        if sy["systematic_false_pass"] or sy["intermittent_false_pass"]:
            L.append("| 결함 | 요구사항 | 반복 | 판정 | 일관성 | 정확성 | 종류 |\n|---|---|---|---|---|---|---|")
            for x in sy["systematic_false_pass"] + sy["intermittent_false_pass"]:
                L.append(f"| {x['fault_id']} | {x['req_id']} | {x['repeats']} | {x['verdicts']} | "
                         f"{_pct(x['consistency'])} | {_pct(x['accuracy'])} | {x['kind']}"
                         + (" (결함은 다른 요구사항 테스트가 탐지)" if x.get("fault_detected_via_other_requirement") else "") + " |")
            L.append("\n> 일관성이 높아도 정확성이 0이면 신뢰할 수 있는 테스트가 아니다. 해당 요구사항 테스트는 L3 로 승격된다.\n")
        else:
            L.append("- 없음\n")
        L.append("## 미탐 원인 (§16, 자동 추정 — 사람 확정 전)\n")
        if sy["miss_causes"]:
            for m in sy["miss_causes"]:
                L.append(f"- {m['fault_id']} ({m['type']}, {m['severity']}) → **{m['cause']}** — {m['evidence']}")
            L.append("")
        else:
            L.append("- 미탐 없음\n")
    g = ev.get("gaps")
    if g:
        cv = g["coverage"]
        L.append("## 테스트 누락 분석 (§6, Ground Truth 미사용)\n")
        L.append("| 커버리지 | 값 | 표본 |\n|---|---|---|")
        for k, name in (("requirement", "요구사항"), ("boundary", "경계값"), ("exception_code", "예외 응답 코드"),
                        ("permission", "권한 조건(401/403)"), ("state_transition", "상태 전이")):
            v = cv[k]
            L.append(f"| {name} | {_pct(v.get('rate'))} | {str(v.get('covered', '')) + '/' + str(v.get('total', '')) if 'total' in v else v.get('note', '')} |")
        L.append("")
        nb = [b for b in g["boundaries"] if b["status"] != "COVERED"]
        if nb:
            L.append("| 요구사항 | 경계 조건 | 상태 | 확인한 경계값 | 확인한 바깥값 |\n|---|---|---|---|---|")
            for b in nb:
                L.append(f"| {b['req_id']} | {b['text']} | {b['status']} | {b['found_on'] or '-'} | {b['found_off'] or '-'} |")
            L.append("")
        miss_exc = [x for x in g["exception_codes"] if not x["covered"]]
        if miss_exc:
            L.append("- 검증 안 된 예외 코드: " + ", ".join(f"{x['req_id']} {x['code']}" for x in miss_exc))
        if g["untested_requirements"]:
            L.append(f"- 테스트 없는 요구사항: {g['untested_requirements']}")
        if g["tests_without_assertion"]:
            L.append(f"- Assertion 없는 테스트: {g['tests_without_assertion']}")
        L.append("")
    rl = ev.get("release")
    if rl:
        L.append("## 최종 품질 평가 · 배포 권고 (§27)\n")
        L.append(f"**{rl['recommendation']}** — {rl['decided_by']}\n")
        L.append(f"- 범위: {rl['scope']}")
        for r in rl["residual_risks"]:
            L.append(f"- {r}")
        L.append(f"- 추가 테스트 필요: {'예' if rl['additional_testing_needed'] else '아니오'}\n")
    L.append("## 위임 Level\n")
    L.append("| Level | 테스트 수 |\n|---|---|")
    for k, v in cs["levels"].items():
        L.append(f"| {k} | {v} |")
    L.append(f"\n- AI 완전 위임 비율: {_pct(cs['autonomous_ratio'])}")
    L.append(f"- 강제 승격 규칙 적용 횟수: {cs['forced_rule_counts']}\n")
    L.append("| 테스트 | Level | 점수 | 신뢰성 | 사람 개입 이유 |\n|---|---|---|---|---|")
    for c in classes:
        L.append(f"| {c['test_id']} {c['title']} | {c['level_name']} | {c['score']} | {c['reliability']} | "
                 f"{c['human_intervention_reason'] or '-'} |")
    L.append("")
    if exp:
        L.append("## 사람 개입 비율별 실험\n")
        L.append("가정: " + " / ".join(f"{k}: {v}" for k, v in exp["assumptions"].items()) + "\n")
        L.append("| 실험군 | 성격 | 사람 검증 수/회 | 잔존 결함 비율 | 심각 결함 미탐 비율 | 사람 시간(분, 가정) |\n|---|---|---|---|---|---|")
        for g in exp["groups"]:
            if g["kind"] == "NOT_RUN":
                L.append(f"| {g['group']} | 미실시 | - | - | - | {g['note']} |")
                continue
            L.append(f"| {g['group']} | {g['kind']} | {g['human_tests_per_suite']} | {_pct(g['residual_rate'])} | "
                     f"{_pct(g['severe_missed_rate'])} | {g['human_minutes_per_suite'] if g['human_minutes_per_suite'] is not None else '-'} |")
        L.append("")
    if human:
        L.append("## 사람 실측 검증\n")
        L.append(f"- 검증 {human['reviewed']}건, {human['human_minutes']}분, AI가 놓친 결함 중 사람이 잡은 것 "
                 f"{human['faults_caught_that_ai_missed']}건, 사람 오탐 {human['human_false_positives']}건\n")
    return "\n".join(L)


def render_html(ev, classes, cs, exp, human) -> str:
    md = render_markdown(ev, classes, cs, exp, human)
    # 의존성 없는 간단 변환: 표·제목·목록만
    out, in_table = [], False
    for line in md.splitlines():
        if line.startswith("|"):
            cells = [html.escape(c.strip()) for c in line.strip("|").split("|")]
            if set("".join(cells)) <= set("-: "):
                continue
            if not in_table:
                out.append("<table>")
                in_table = True
                out.append("<tr>" + "".join(f"<th>{c}</th>" for c in cells) + "</tr>")
            else:
                out.append("<tr>" + "".join(f"<td>{c}</td>" for c in cells) + "</tr>")
            continue
        if in_table:
            out.append("</table>")
            in_table = False
        if line.startswith("# "):
            out.append(f"<h1>{html.escape(line[2:])}</h1>")
        elif line.startswith("## "):
            out.append(f"<h2>{html.escape(line[3:])}</h2>")
        elif line.startswith("> "):
            out.append(f"<p class='note'>{html.escape(line[2:])}</p>")
        elif line.startswith("- "):
            out.append(f"<li>{html.escape(line[2:])}</li>")
        elif line.strip():
            out.append(f"<p>{html.escape(line)}</p>")
    if in_table:
        out.append("</table>")
    bars = "".join(
        f"<div class='bar'><span>{html.escape(k)}</span><i style='width:{v * 6}px'></i><b>{v}</b></div>"
        for k, v in cs["levels"].items())
    style = ("body{font-family:system-ui,'Malgun Gothic',sans-serif;max-width:1100px;margin:24px auto;padding:0 16px;"
             "color:#1d1d1f}table{border-collapse:collapse;margin:8px 0 20px;font-size:13px}"
             "td,th{border:1px solid #ddd;padding:4px 8px;text-align:left;vertical-align:top}th{background:#f4f4f6}"
             ".note{background:#fff8e1;padding:8px 12px;border-left:4px solid #f0b400}"
             ".bar{display:flex;align-items:center;gap:8px;font-size:13px}.bar span{width:200px}"
             ".bar i{display:inline-block;height:14px;background:#4f6bed}")
    return (f"<!doctype html><html lang='ko'><head><meta charset='utf-8'><title>QADF 리포트</title>"
            f"<style>{style}</style></head><body>{''.join(out[:3])}<h2>위임 Level 분포</h2>{bars}"
            f"{''.join(out[3:])}</body></html>")


def compare(a: dict, b: dict) -> str:
    """두 리포트(report.json) 비교. b = 새 모델/프롬프트."""
    ea, eb = a["evaluation"], b["evaluation"]
    L = [f"# 모델 비교: {ea['plan'].get('model') or ea['plan'].get('planner')} → "
         f"{eb['plan'].get('model') or eb['plan'].get('planner')}\n",
         "| 지표 | 기존 | 신규 |\n|---|---|---|"]
    for k in ("recall", "precision", "f1", "false_positive_rate", "requirement_coverage_executed",
              "verdict_consistency", "evidence_agreement"):
        L.append(f"| {k} | {ea['overall'][k]} | {eb['overall'][k]} |")
    la = {c["test_id"]: c for c in a["delegation"]}
    lb = {c["test_id"]: c for c in b["delegation"]}
    L.append("\n## Level 변경 추천\n")
    holdout_ok = "holdout" in eb["splits"] or "all" in eb["splits"]
    regress = (eb["overall"]["recall"] or 0) < (ea["overall"]["recall"] or 0) or \
        (eb["overall"]["false_positive_rate"] or 0) > (ea["overall"]["false_positive_rate"] or 0)
    for tid in sorted(set(la) & set(lb)):
        x, y = la[tid]["level"], lb[tid]["level"]
        if y < x and not holdout_ok:
            L.append(f"- {tid}: L{x}→L{y} 보류 (독립 평가(holdout) 결과 없음)")
        elif y < x and regress:
            L.append(f"- {tid}: L{x}→L{y} 보류 (전체 지표 퇴보)")
        elif y != x:
            L.append(f"- {tid}: L{x}→L{y} {'추천' if y < x else '사람 개입 강화'}")
    if regress:
        L.append("\n⚠ 신규 결과가 기존보다 Recall 이 낮거나 FPR 이 높다 → 해당 영역 사람 개입 비중 상향")
    return "\n".join(L)
