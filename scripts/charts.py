"""리포트에서 쓰는 표·그래프 HTML 조각"""
from html import escape


def table(head, rows, caption=""):
    h = "".join(f"<th>{escape(str(c))}</th>" for c in head)
    b = "".join("<tr>" + "".join(f"<td>{escape(str(c))}</td>" for c in r) + "</tr>" for r in rows)
    cap = f"<caption>{escape(caption)}</caption>" if caption else ""
    return f'<div class="table-scroll"><table>{cap}<thead><tr>{h}</tr></thead><tbody>{b}</tbody></table></div>'


def bars(items, unit="", maxv=None, fmt="{:,.1f}"):
    """items: [(라벨, 값)] 가로 막대그래프"""
    if not items:
        return ""
    top = maxv or max(v for _, v in items) or 1
    out = ['<div class="bars">']
    for label, v in items:
        w = max(1.0, min(100.0, v / top * 100))
        out.append(f'<div class="bar-row"><span class="bar-label">{escape(str(label))}</span>'
                   f'<span class="bar-track"><span class="bar-fill" style="width:{w:.1f}%"></span></span>'
                   f'<span class="bar-val">{fmt.format(v)}{unit}</span></div>')
    out.append("</div>")
    return "".join(out)


def line(points, unit="", title=""):
    """points: [(x라벨, 값)] 꺾은선그래프(SVG)"""
    if len(points) < 2:
        return ""
    W, H, L, R, T, B = 640, 260, 16, 16, 30, 34
    vals = [v for _, v in points]
    lo, hi = min(vals), max(vals)
    pad = (hi - lo) * 0.15 or 1
    lo, hi = max(0, lo - pad), hi + pad
    xs = [L + 24 + i * (W - L - R - 48) / (len(points) - 1) for i in range(len(points))]
    ys = [T + (hi - v) / (hi - lo) * (H - T - B) for v in vals]
    pts = " ".join(f"{x:.1f},{y:.1f}" for x, y in zip(xs, ys))
    s = [f'<figure class="chart"><svg viewBox="0 0 {W} {H}" role="img" aria-label="{escape(title)}">',
         f'<polyline points="{pts}" fill="none" stroke="currentColor" stroke-width="2.5"/>']
    for (lab, v), x, y in zip(points, xs, ys):
        s.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.5" fill="currentColor"/>')
        s.append(f'<text x="{x:.1f}" y="{y - 9:.1f}" text-anchor="middle" class="v">{v:,.1f}{unit}</text>')
        s.append(f'<text x="{x:.1f}" y="{H - 10}" text-anchor="middle" class="x">{escape(str(lab))}</text>')
    s.append("</svg>")
    if title:
        s.append(f"<figcaption>{escape(title)}</figcaption>")
    s.append("</figure>")
    return "".join(s)
