"""data/stats.json(종목별 연도별 응시·합격) → 데이터 리포트와 보강 글의 합격률 표"""
import re
from charts import table, bars, line

MAIN = ["기사", "산업기사", "기능사"]


def pct(a):
    return round(a[1] / a[0] * 100, 1) if a and a[0] else None


def fmt(v):
    return "-" if v is None else f"{v}%"


def rows_of(s, year, grade=None):
    out = []
    for name, v in s["exams"].items():
        y = v["y"].get(year)
        if not y or (grade and v["g"] != grade):
            continue
        w, p = y.get("w") or [0, 0], y.get("p") or [0, 0]
        out.append(dict(name=name, g=v["g"], wn=w[0], wp=pct(w), pn=p[0], pp=pct(p)))
    return out


def expand(text, s):
    """{{rates:전기기사,전기기능사}} → 최근 연도 합격률 표"""
    year = s["years"][-1]

    def repl(m):
        names = [n.strip() for n in m.group(1).split(",")]
        head = ["종목", "필기 응시", "필기 합격률", "실기 응시", "실기 합격률"]
        body = []
        for n in names:
            y = s["exams"][n]["y"][year]
            w, p = y.get("w") or [0, 0], y.get("p") or [0, 0]
            body.append([n, f"{w[0]:,}명", fmt(pct(w)), f"{p[0]:,}명", fmt(pct(p))])
        return table(head, body, f"{year}년 한국산업인력공단 시행 결과")

    return re.sub(r"\{\{rates:([^}]+)\}\}", repl, text)


def build(s):
    year, prev = s["years"][-1], str(int(s["years"][-1]) - 5)
    basis = f"{year}년 시행 결과 · 한국산업인력공단 공공데이터 · {s['asof']} 집계"
    out = []

    # 등급별
    mins = {"기사": 500, "산업기사": 300, "기능사": 1000}
    slugs = {"기사": "engineer", "산업기사": "industrial-engineer", "기능사": "craftsman"}
    tips = {
        "기사": "<p>기사 필기는 과목마다 40점 이상이면서 전 과목 평균 60점 이상이어야 합격합니다. 필기 합격률이 낮은 종목은 과목 수가 많거나 계산 문제 비중이 높은 경우가 많아, 과락이 나는 과목을 먼저 찾아 보강하는 것이 효과적입니다. 응시 자격에 학력·경력 요건이 있으니 접수 전에 자격부터 확인하세요.</p>",
        "산업기사": "<p>산업기사는 기사보다 응시 자격 문턱이 낮아 경력이 짧은 사람이 먼저 도전하는 경우가 많습니다. 같은 분야의 기사와 합격률을 비교해 보면 어느 쪽이 내 상황에 맞는지 판단하는 데 도움이 됩니다.</p>",
        "기능사": "<p>기능사는 응시 자격 제한이 없고 필기는 100점 만점에 60점 이상이면 합격합니다. 필기보다 실기에서 당락이 갈리는 종목이 많아, 실기 합격률을 먼저 보고 연습 장소와 비용을 계획하는 것이 좋습니다.</p>",
    }
    for g in MAIN:
        rows = [r for r in rows_of(s, year, g) if r["wn"] >= mins[g] and r["wp"] is not None]
        low = sorted(rows, key=lambda r: r["wp"])[:20]
        high = sorted(rows, key=lambda r: -r["wp"])[:15]
        plow = sorted([r for r in rows if r["pp"] is not None and r["pn"] >= mins[g] // 3], key=lambda r: r["pp"])[:15]
        avg_w = round(sum(r["wn"] * r["wp"] for r in rows) / sum(r["wn"] for r in rows), 1)
        head = ["종목", "필기 응시", "필기 합격률", "실기 합격률"]
        row = lambda r: [r["name"], f"{r['wn']:,}명", fmt(r["wp"]), fmt(r["pp"])]
        out.append(dict(
            slug=f"passrate-{slugs[g]}", title=f"{g} 합격률 순위 — 어려운 종목과 해볼 만한 종목",
            short=f"{year}년 {g} 필기·실기 합격률이 낮은 종목과 높은 종목",
            description=f"{year}년 {g} 시험에서 필기·실기 합격률이 낮은 종목과 높은 종목을 응시자 수와 함께 정리했습니다.",
            basis=basis, html="".join([
                f"<p>{year}년에 필기 응시자가 {mins[g]:,}명 이상인 {g} {len(rows)}개 종목의 평균 필기 합격률은 <strong>{avg_w}%</strong>입니다. "
                f"가장 낮은 종목은 <strong>{low[0]['name']}({low[0]['wp']}%)</strong>, 가장 높은 종목은 <strong>{high[0]['name']}({high[0]['wp']}%)</strong>입니다.</p>",
                "<h2>필기 합격률이 낮은 20종목</h2>", bars([(r["name"], r["wp"]) for r in low], "%", maxv=100),
                table(head, [row(r) for r in low]),
                "<h2>필기 합격률이 높은 15종목</h2>", table(head, [row(r) for r in high]),
                "<h2>실기에서 많이 떨어지는 15종목</h2>",
                table(["종목", "실기 응시", "실기 합격률", "필기 합격률"],
                      [[r["name"], f"{r['pn']:,}명", fmt(r["pp"]), fmt(r["wp"])] for r in plow]),
                "<h2>합격률을 볼 때</h2>", tips[g],
                "<p>합격률이 낮다고 반드시 문제가 어려운 것은 아닙니다. 준비 없이 응시하는 사람이 많은 종목은 합격률이 낮게 나오고, "
                "전공자 위주로 응시하는 종목은 높게 나옵니다. 종목별 10년 흐름은 <a href=\"/tools/passrate-search.html\">합격률 검색기</a>에서 확인하세요.</p>",
            ])))

    # 응시자 많은 종목
    allr = rows_of(s, year)
    pop = sorted(allr, key=lambda r: -r["wn"])[:30]
    out.append(dict(slug="most-applied", title="사람들이 가장 많이 보는 국가기술자격 30종",
                    short=f"{year}년 필기 응시자 상위 30개 종목",
                    description=f"{year}년 필기 응시 인원이 많은 국가기술자격 30개 종목과 합격률입니다.",
                    basis=basis, html="".join([
        f"<p>{year}년 필기 응시자가 가장 많은 종목은 <strong>{pop[0]['name']}({pop[0]['wn']:,}명)</strong>입니다. "
        f"상위 30종목의 응시 인원을 모두 더하면 {sum(r['wn'] for r in pop):,}명으로, 전체 {sum(r['wn'] for r in allr):,}명의 "
        f"{sum(r['wn'] for r in pop) / sum(r['wn'] for r in allr) * 100:.0f}%입니다.</p>",
        bars([(r["name"], r["wn"]) for r in pop], "명", fmt="{:,.0f}"),
        table(["종목", "등급", "필기 응시", "필기 합격률", "실기 합격률"],
              [[r["name"], r["g"], f"{r['wn']:,}명", fmt(r["wp"]), fmt(r["pp"])] for r in pop]),
        "<h2>많이 본다고 좋은 자격은 아닙니다</h2><p>응시자가 많은 종목은 채용 공고에서 자주 요구되거나 학원·교재가 잘 갖춰진 경우가 많습니다. 반면 보유자도 그만큼 늘어나므로 "
        "자격증 하나만으로 차별화하기는 어렵습니다. 지원하려는 일자리의 채용 공고에서 실제로 요구하는지 먼저 확인하세요. "
        "<a href=\"/blog/job-demand-analysis.html\">채용 수요 확인 방법</a>을 참고할 수 있습니다.</p>",
    ])))

    # 증감
    chg = []
    for name, v in s["exams"].items():
        a, b = v["y"].get(prev), v["y"].get(year)
        if a and b and a.get("w") and b.get("w") and a["w"][0] >= 500 and b["w"][0] > 0:
            chg.append(dict(name=name, a=a["w"][0], b=b["w"][0], d=round((b["w"][0] / a["w"][0] - 1) * 100, 1)))
    up = sorted(chg, key=lambda r: -r["d"])[:20]
    down = sorted(chg, key=lambda r: r["d"])[:20]
    head = ["종목", f"{prev}년", f"{year}년", "증감"]
    row = lambda r: [r["name"], f"{r['a']:,}명", f"{r['b']:,}명", f"{r['d']:+}%"]
    out.append(dict(slug="applicant-trend", title="뜨는 자격증, 식는 자격증 — 5년간 응시자 변화",
                    short=f"{prev}년과 {year}년 필기 응시자를 비교한 증가·감소 종목",
                    description=f"{prev}년 대비 {year}년 필기 응시자가 가장 많이 늘고 줄어든 국가기술자격 종목입니다.",
                    basis=f"{prev}년·{year}년 비교 · 한국산업인력공단 공공데이터", html="".join([
        f"<p>{prev}년에 500명 이상이 응시한 {len(chg)}개 종목 가운데 {sum(1 for r in chg if r['d'] > 0)}개는 응시자가 늘고 "
        f"{sum(1 for r in chg if r['d'] < 0)}개는 줄었습니다. 증가 폭이 가장 큰 종목은 <strong>{up[0]['name']}({up[0]['d']:+}%)</strong>입니다.</p>",
        "<h2>응시자가 많이 늘어난 20종목</h2>", table(head, [row(r) for r in up]),
        "<h2>응시자가 많이 줄어든 20종목</h2>", table(head, [row(r) for r in down]),
        "<h2>해석할 때</h2><p>법에서 선임 인력 기준이 생기거나 강화되면 관련 자격 응시자가 빠르게 늘어납니다. 종목이 새로 개편되거나 이름이 바뀌면 비교 대상이 달라져 줄어든 것처럼 보일 수 있습니다. "
        "또 응시자 감소가 곧 가치 하락을 뜻하지는 않습니다.</p>",
    ])))

    # 필기·실기 격차
    gap = [dict(r, d=round(r["wp"] - r["pp"], 1)) for r in allr
           if r["wp"] is not None and r["pp"] is not None and r["wn"] >= 1000 and r["pn"] >= 500]
    a = sorted(gap, key=lambda r: -r["d"])[:15]
    b = sorted(gap, key=lambda r: r["d"])[:15]
    head = ["종목", "필기 합격률", "실기 합격률", "차이"]
    row = lambda r: [r["name"], fmt(r["wp"]), fmt(r["pp"]), f"{r['d']:+}%p"]
    out.append(dict(slug="written-vs-practical", title="필기가 어려운 시험, 실기가 어려운 시험",
                    short="필기와 실기 합격률 차이가 큰 종목 비교",
                    description="필기는 쉽게 붙지만 실기에서 많이 떨어지는 종목과 그 반대인 종목을 합격률 차이로 정리했습니다.",
                    basis=basis, html="".join([
        f"<p>필기 응시 1,000명 이상, 실기 응시 500명 이상인 {len(gap)}개 종목을 비교했습니다. "
        f"실기의 벽이 가장 높은 종목은 <strong>{a[0]['name']}</strong>(필기 {a[0]['wp']}%, 실기 {a[0]['pp']}%)이고, "
        f"필기를 넘으면 수월한 종목은 <strong>{b[0]['name']}</strong>(필기 {b[0]['wp']}%, 실기 {b[0]['pp']}%)입니다.</p>",
        "<h2>실기가 더 어려운 15종목</h2>", table(head, [row(r) for r in a]),
        "<h2>필기가 더 어려운 15종목</h2>", table(head, [row(r) for r in b]),
        "<h2>공부 순서에 반영하기</h2><p>실기가 어려운 종목은 필기 합격 직후가 아니라 <strong>필기 공부 때부터 실기 연습 장소와 장비를 알아 두는 것</strong>이 좋습니다. "
        "필기 합격은 2년간 유효하므로 그 안에 실기 기회를 몇 번 가질 수 있는지 <a href=\"/blog/annual-exam-plan.html\">연간 일정</a>을 보고 계산하세요. "
        "필기가 어려운 종목은 과목별 과락을 피하는 배분이 우선입니다.</p>",
    ])))

    # 두 단계 통과율
    both = [dict(r, t=round(r["wp"] * r["pp"] / 100, 1)) for r in allr
            if r["wp"] is not None and r["pp"] is not None and r["wn"] >= 1000 and r["pn"] >= 500]
    low = sorted(both, key=lambda r: r["t"])[:20]
    high = sorted(both, key=lambda r: -r["t"])[:15]
    head = ["종목", "필기", "실기", "두 단계 곱"]
    row = lambda r: [r["name"], fmt(r["wp"]), fmt(r["pp"]), f"{r['t']}%"]
    out.append(dict(slug="both-stage-rate", title="최종 합격까지 얼마나 어려울까 — 필기×실기 비교",
                    short="필기와 실기 합격률을 곱해 본 체감 난이도",
                    description="필기 합격률과 실기 합격률을 곱해 두 단계를 모두 넘는 어려움을 비교한 참고 지표입니다.",
                    basis=basis, html="".join([
        f"<p>같은 해의 필기 합격률과 실기 합격률을 곱한 값입니다. 이 값이 가장 낮은 종목은 <strong>{low[0]['name']}({low[0]['t']}%)</strong>, "
        f"가장 높은 종목은 <strong>{high[0]['name']}({high[0]['t']}%)</strong>입니다.</p>",
        "<p><strong>주의:</strong> 실제 최종 합격률이 아닙니다. 실기 응시자에는 이전 해에 필기를 통과한 사람과 재응시자가 섞여 있어, 난이도를 서로 견주는 참고 지표로만 보세요.</p>",
        "<h2>낮은 20종목</h2>", bars([(r["name"], r["t"]) for r in low], "%", maxv=100), table(head, [row(r) for r in low]),
        "<h2>높은 15종목</h2>", table(head, [row(r) for r in high]),
    ])))

    # 등급별 추이
    parts = ["<p>등급별로 모든 종목의 응시자와 합격자를 더해 연도별 합격률을 계산했습니다. 시험을 준비할 때 내가 보는 종목이 같은 등급 평균보다 높은지 낮은지 비교하는 기준으로 쓸 수 있습니다.</p>"]
    summary = []
    for g in ["기술사", "기능장", "기사", "산업기사", "기능사"]:
        pts, ppts = [], []
        for y in s["years"]:
            rs = [v["y"][y] for v in s["exams"].values() if v["g"] == g and y in v["y"]]
            for key, acc in (("w", pts), ("p", ppts)):
                n = sum(r[key][0] for r in rs if r.get(key))
                k = sum(r[key][1] for r in rs if r.get(key))
                if n:
                    acc.append((y, round(k / n * 100, 1)))
        summary.append([g, f"{pts[-1][1]}%", f"{ppts[-1][1]}%"])
        parts += [f"<h2>{g} 필기 합격률</h2>", line(pts, "", f"{g} 연도별 필기 합격률(%)"),
                  f"<h2>{g} 실기·면접 합격률</h2>", line(ppts, "", f"{g} 연도별 실기 합격률(%)")]
    parts.insert(1, f"<h2>{year}년 요약</h2>" + table(["등급", "필기", "실기·면접"], summary))
    out.append(dict(slug="grade-trend", title="등급별 합격률 10년 흐름",
                    short="기술사부터 기능사까지 연도별 필기·실기 합격률",
                    description="기술사·기능장·기사·산업기사·기능사의 연도별 필기·실기 합격률을 그래프로 정리했습니다.",
                    basis=f"{s['years'][0]}~{year}년 · 한국산업인력공단 공공데이터", html="".join(parts)))
    return out
