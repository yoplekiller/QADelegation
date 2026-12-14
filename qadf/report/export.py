"""결과 내보내기: JSON / CSV / Markdown / HTML."""

from __future__ import annotations

import csv
import html
import json
from collections import Counter
from pathlib import Path


def _pct(v):
    return "N/A" if v is None else f"{v * 100:.1f}%"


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
        un = ev.get("units")
        if un:
            L.append("## 평가 단위별 지표 (단위마다 분자·분모 분리, 분모 0 = N/A)\n")
            ex = un["execution"]
            L.append(f"**실행 상태** ({ex['unit']}, n={ex['n']}): {ex['counts']} · 판정 가능 {_pct(ex['evaluable_rate'])} · "
                     f"BLOCKED {_pct(ex['blocked_rate'])} · 실행 오류 {_pct(ex['execution_error_rate'])} · "
                     f"미실행 {_pct(ex['not_executed_rate'])} · 판정 불가 {_pct(ex['inconclusive_rate'])}\n")
            L.append("| 단위 | TP | FN | TN | FP | Precision | Recall | FNR | FPR | False PASS Rate(FOR) |\n|---|---|---|---|---|---|---|---|---|---|")
            for k in ("repeat_requirement", "fault_requirement", "test_case"):
                m = un[k]
                L.append(f"| {m['unit']} | {m['TP']} | {m['FN']} | {m['TN']} | {m['FP']} | {_pct(m['precision'])} ({m['precision_frac']}) | "
                         f"{_pct(m['recall'])} ({m['recall_frac']}) | {_pct(m['FNR'])} ({m['FNR_frac']}) | {_pct(m['FPR'])} ({m['FPR_frac']}) | "
                         f"{_pct(m['false_pass_rate_FOR'])} ({m['FOR_frac']}) |")
            fu = un["fault"]
            lo, hi = fu["detection_cp95_two_sided"]
            L.append(f"| {fu['unit']} | {fu['detected']} | {fu['missed']} | - | - | N/A | {_pct(fu['detection_rate'])} ({fu['detection_frac']}) | "
                     f"{_pct(fu['FNR'])} ({fu['FNR_frac']}) | N/A | N/A |")
            L.append(f"\n- 결함 단위 탐지율 양측 95% Clopper-Pearson: {_pct(lo)}–{_pct(hi)} · 미탐률 단측 95% 상한: {_pct(fu['miss_upper95_one_sided'])}")
            L.append(f"- 결함 단위 결과: {fu['outcomes']} (MISSED_FALSE_PASS=실행해서 PASS 라고 함, NO_VERDICT=실행 못 함, NOT_COVERED=테스트 없음)")
            tr = un["trial"]
            L.append(f"- 시행 단위({tr['unit']}): {tr['frac']} — {tr['note']}")
            sm = un["samples"]
            L.append(f"- 표본 수: 결함 {sm['faults']} · 고유 코드 위치 {sm['unique_code_locations']} · 결함군 {sm['defect_families']} "
                     f"(전부 미탐 {sm['families_all_missed']}, 일부 미탐 {sm['families_partially_missed']}) · 요구사항 {sm['requirements']} · 반복 {sm['repeats']} — {sm['note']}")
            for m in (un["repeat_requirement"], un["fault_requirement"], un["test_case"]):
                L.append(f"- {m['unit']}: {m['note']}")
            L.append(f"- {fu['note']}\n")
            for key, name in (("area", "영역"), ("op", "변형 연산자"), ("severity", "심각도")):
                g = fu["by_group"].get(key, {})
                if len(g) <= 1 and "-" in g:
                    continue
                L.append(f"| {name} (결함 단위) | 탐지/결함 | 비율 | 양측 95% CP |\n|---|---|---|---|")
                for k, x in g.items():
                    L.append(f"| {k} | {x['frac']} | {_pct(x['rate'])} | {_ci(x['cp95_two_sided'])} |")
                L.append("")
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
    L.append("## 사람 검증 비교 (실험 H1·H2)\n")
    if not human or human.get("kind") == "HUMAN_VALIDATION_PENDING":
        L.append("- 상태: **HUMAN_VALIDATION_PENDING** — 실제 사람 검증 결과 없음. 블라인드 시트: `python -m qadf human-sheet ...`\n"
                 "- H2(사람·AI 각자 TC 설계 비교): 미실시\n")
    else:
        hc = human["human_confusion"]
        L.append(f"- 실측 {human['reviewed']}건, {human['human_minutes']}분 (건당 {human['minutes_per_test']}분)")
        L.append(f"- 사람 혼동행렬 TP {hc['TP']} / FN {hc['FN']} / TN {hc['TN']} / FP {hc['FP']} · 사람 탐지율 {_pct(human['human_detection_rate'])} · 사람 FPR {_pct(human['human_FPR'])}")
        L.append(f"- AI·사람 판정 일치 {_pct(human['ai_human_agreement'])} ({human['agreement_frac']}) · AI가 놓친 결함 중 사람이 잡은 것 {human['faults_caught_that_ai_missed']}건\n")
    # Phase 8 — 인적 리소스 절감: 실측 없으면 N/A. 'AI 가 실행한 TC 비율'을 절감률로 쓰지 않는다
    L.append("## QA 인적 리소스 측정 (Phase 8)\n")
    lv = cs.get("levels", {}) if cs else {}
    n = cs.get("n_tests") if cs else None
    L.append(f"- 위임 분포(테스트 수, 절감률 아님): " + ", ".join(f"{k} {v}" for k, v in lv.items()) + f" / {n}")
    measured = human and human.get("kind") == "MEASURED_HUMAN" and human.get("human_minutes")
    L.append("| 항목 | 값 |\n|---|---|")
    for k in ("기존 수동 QA 인적 소요 시간", "AI 도입 후 인적 소요 시간(계획 검토·프롬프트 수정·TC 수정·결과 검토·오류 분석·재실행·사람 필수 테스트·증빙 검토)",
              "인적 리소스 절감률 = 1 - (도입 후 / 기존)", "결함 유출률"):
        L.append(f"| {k} | N/A (실측 없음) |")
    L.append(f"| 사람 검증 실측 시간 | {human['human_minutes'] if measured else 'N/A'} |")
    L.append(f"| AI 실행 시간(초, 실측) | {ev['overall']['run_seconds']} |")
    L.append("\n> 절감률은 기존 수동 QA 시간과 도입 후 사람 시간을 둘 다 실측해야 계산한다. 현재는 계산하지 않는다.\n")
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


def compare_faults(a: dict, b: dict, faults: dict | None = None) -> dict:
    """같은 결함 기준 v1→v2 전이 (GPT 검토 Phase 5). 두 리포트에 공통인 결함만 비교한다."""
    ua, ub = a["evaluation"].get("units"), b["evaluation"].get("units")
    if not ua or not ub:
        raise ValueError("report.json 에 units 가 없음 — 최신 코드로 report 다시 생성")
    pa, pb = ua["fault"]["per_fault"], ub["fault"]["per_fault"]
    common = sorted(set(pa) & set(pb))
    cats = {"v1_miss_to_v2_detect": [], "v1_detect_to_v2_miss": [], "both_detect": [], "both_miss": []}
    for f in common:
        da, db = pa[f] == "DETECTED", pb[f] == "DETECTED"
        key = ("both_detect" if da and db else "v1_detect_to_v2_miss" if da else
               "v1_miss_to_v2_detect" if db else "both_miss")
        cats[key].append(f)
    n01, n10 = len(cats["v1_miss_to_v2_detect"]), len(cats["v1_detect_to_v2_miss"])
    # McNemar exact (양측) — 짝지은 결함 비교. 불일치 쌍이 적으면 검정력이 낮다
    from math import comb
    nd = n01 + n10
    p_mc = None
    if nd:
        k = min(n01, n10)
        p_mc = min(1.0, 2 * sum(comb(nd, i) for i in range(k + 1)) / 2 ** nd)
    out = {"common_faults": len(common), "only_in_a": sorted(set(pa) - set(pb)), "only_in_b": sorted(set(pb) - set(pa)),
           "transitions": {k: v for k, v in cats.items()},
           "counts": {k: len(v) for k, v in cats.items()},
           "mcnemar_exact_p_two_sided": None if p_mc is None else round(p_mc, 4),
           "note": "계획 1개씩 비교면 프롬프트 효과와 계획 생성 편차를 구분할 수 없다(일반화 금지)"}
    if faults:
        by = {}
        for k, v in cats.items():
            for f in v:
                op = faults.get(f, {}).get("op") or faults.get(f, {}).get("type", "-")
                by.setdefault(op, Counter())[k] += 1
        out["by_operator"] = {op: dict(c) for op, c in sorted(by.items())}
    return out


def render_compare_faults(a: dict, b: dict, r: dict) -> str:
    ea, eb = a["evaluation"], b["evaluation"]
    fa, fb = ea["units"]["fault"], eb["units"]["fault"]
    def row(name, x, y):
        return f"| {name} | {x} | {y} |"
    sa, sb = ea.get("systematic", {}), eb.get("systematic", {})
    L = [f"# 결함 기준 비교: {', '.join(ea['runs'])} → {', '.join(eb['runs'])}\n",
         f"- 계획 해시 A {ea['plan_sha256'][:12]} / B {eb['plan_sha256'][:12]} · 프롬프트 {ea['plan'].get('prompt_version')} → {eb['plan'].get('prompt_version')}",
         f"- 공통 결함 {r['common_faults']}개 (A에만 {len(r['only_in_a'])}, B에만 {len(r['only_in_b'])})\n",
         "| 지표 | A | B |\n|---|---|---|",
         row("엄격 탐지(결함)", fa["detection_frac"], fb["detection_frac"]),
         row("양측 95% CP", fa["detection_cp95_two_sided"], fb["detection_cp95_two_sided"]),
         row("미탐 단측 95% 상한", _pct(fa["miss_upper95_one_sided"]), _pct(fb["miss_upper95_one_sided"]))]
    for k, nm in (("symptom", "증상 탐지"), ("signal", "이상 신호")):
        xa, xb = sa.get("detection_views", {}).get(k), sb.get("detection_views", {}).get(k)
        if xa and xb:
            L.append(row(nm, f"{xa['detected']}/{xa['total']}", f"{xb['detected']}/{xb['total']}"))
    for k, nm in (("repeat_requirement", "요구사항×반복"),):
        ma, mb = ea["units"][k], eb["units"][k]
        L.append(row(f"FNR ({nm})", f"{_pct(ma['FNR'])} ({ma['FNR_frac']})", f"{_pct(mb['FNR'])} ({mb['FNR_frac']})"))
        L.append(row(f"False PASS Rate ({nm})", f"{_pct(ma['false_pass_rate_FOR'])} ({ma['FOR_frac']})", f"{_pct(mb['false_pass_rate_FOR'])} ({mb['FOR_frac']})"))
        L.append(row(f"FPR ({nm})", f"{_pct(ma['FPR'])} ({ma['FPR_frac']})", f"{_pct(mb['FPR'])} ({mb['FPR_frac']})"))
    L.append(row("체계적 False PASS (결함,요구사항)", len(sa.get("systematic_false_pass", [])), len(sb.get("systematic_false_pass", []))))
    L.append(row("BLOCKED 비율", _pct(ea["units"]["execution"]["blocked_rate"]), _pct(eb["units"]["execution"]["blocked_rate"])))
    L.append(row("TC 수", ea["n_tests"], eb["n_tests"]))
    L.append(row("실행 시간(초)", ea["overall"]["run_seconds"], eb["overall"]["run_seconds"]))
    L.append(row("요구사항 커버리지(실행)", _pct(ea["overall"]["requirement_coverage_executed"]), _pct(eb["overall"]["requirement_coverage_executed"])))
    L.append("\n## 같은 결함 기준 전이\n\n| 전이 | 개수 | 결함 |\n|---|---|---|")
    for k, nm in (("v1_miss_to_v2_detect", "A 미탐 → B 탐지"), ("v1_detect_to_v2_miss", "A 탐지 → B 미탐 (회귀)"),
                  ("both_detect", "둘 다 탐지"), ("both_miss", "둘 다 미탐")):
        v = r["transitions"][k]
        L.append(f"| {nm} | {len(v)} | {', '.join(v) if k != 'both_detect' else '-'} |")
    L.append(f"\n- McNemar exact 양측 p = {r['mcnemar_exact_p_two_sided']} (불일치 쌍만 사용)")
    if r.get("by_operator"):
        L.append("\n| 연산자/유형 | A미탐→B탐지 | 회귀 | 둘 다 탐지 | 둘 다 미탐 |\n|---|---|---|---|---|")
        for op, c in r["by_operator"].items():
            L.append(f"| {op} | {c.get('v1_miss_to_v2_detect', 0)} | {c.get('v1_detect_to_v2_miss', 0)} | {c.get('both_detect', 0)} | {c.get('both_miss', 0)} |")
    L.append(f"\n> {r['note']}")
    return "\n".join(L)
