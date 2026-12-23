#!/usr/bin/env python3
"""Generate a static index.html for a BE7000 a73 apk feed Pages site."""
import argparse
import html
import json
import os

ARCH = "aarch64_cortex-a73"
SITES = [
    ("packages", "openwrt-packages", "官方 packages 扩展软件包"),
    ("others", "openwrt-others", "官方 base / luci / routing / telephony / video"),
    ("extras", "openwrt-extras", "第三方 kenzok8/small-package + openwrt-honk"),
]

CAT_DESC = {
    "base": "基础系统组件、核心库与常用工具",
    "luci": "LuCI Web 管理界面与插件",
    "packages": "核心系统包与官方扩展软件包（工具、服务、开发库）",
    "routing": "路由协议与网络工具",
    "telephony": "语音与电话相关组件",
    "video": "图形、音视频与显示相关组件",
    "kenzok8": "第三方插件（kenzok8/small-package、honk）",
}

SITE_CATS = {
    "packages": ["packages"],
    "others": ["base", "luci", "packages", "routing", "telephony", "video"],
    "extras": ["kenzok8"],
}


def build_repositories(scope, discovered_cats=None):
    """Build apk repository lines from actual categories, so no category is missed."""
    lines = []
    for s, repo, _ in SITES:
        cats = list(SITE_CATS.get(s, []))
        if s == scope and discovered_cats:
            cats.extend(discovered_cats)
        for cat in sorted(set(cats)):
            lines.append("https://zh8416.github.io/%s/%s/%s" % (repo, ARCH, cat))
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--site", required=True)
    ap.add_argument("--arch", default=ARCH)
    ap.add_argument("--scope", required=True, choices=["packages", "others", "extras"])
    ap.add_argument("--repository", required=True)
    ap.add_argument("--built-at", default="")
    args = ap.parse_args()

    feed = os.path.join(args.site, args.arch)
    cats = []
    all_pkgs = []
    total_count = 0
    total_bytes = 0
    if os.path.isdir(feed):
        for cat in sorted(os.listdir(feed)):
            d = os.path.join(feed, cat)
            if not os.path.isdir(d):
                continue
            apks = sorted(f for f in os.listdir(d) if f.endswith(".apk"))
            if not apks:
                continue
            size = sum(os.path.getsize(os.path.join(d, f)) for f in apks)
            total_count += len(apks)
            total_bytes += size
            names = [f[:-4] for f in apks]
            all_pkgs.extend(names)
            cats.append({
                "cat": cat,
                "count": len(apks),
                "mb": round(size / 1048576, 1),
                "desc": CAT_DESC.get(cat, "软件包分类"),
                "index": "%s/%s/packages.adb" % (args.arch, cat),
            })
    all_pkgs.sort()
    REPOSITORIES = build_repositories(args.scope, [c["cat"] for c in cats])

    site_cards = []
    for scope, repo, desc in SITES:
        cls = "site-card current" if scope == args.scope else "site-card"
        site_cards.append(
            '<a class="%s" href="https://zh8416.github.io/%s/">'
            '<div class="site-name">%s</div><div class="site-desc">%s</div></a>'
            % (cls, repo, repo.replace("openwrt-", ""), html.escape(desc))
        )

    rows = "\n".join(
        '<tr><td><code>%s</code></td><td>%s</td><td class="num">%d</td><td class="num">%.1f MB</td>'
        '<td><a href="%s">packages.adb</a></td></tr>'
        % (html.escape(c["cat"]), html.escape(c["desc"]), c["count"], c["mb"], html.escape(c["index"]))
        for c in cats
    )

    payload = json.dumps(all_pkgs, ensure_ascii=False, separators=(",", ":"))
    trim_note = (
        "单站受 GitHub Pages 1GB 限制：本页 Packages 站点仅收录 ≤20MB 的 apk，"
        "完整产物（含大包）保存在 Actions 常规 artifact 中，保留 30 天；"
        if args.scope == "packages"
        else "本站点未做单包体积裁剪；"
    ) + "内核模块 kmod 需完整内核构建树，GitHub 侧仅发布用户态包。"
    page = """<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>BE7000 a73 软件包源 - %s</title>
<style>
:root{--bg:#f6f8fa;--card:#fff;--fg:#1f2328;--muted:#57606a;--line:#d0d7de;--accent:#0969da;--accent-soft:#ddf4ff}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--fg);font:15px/1.65 -apple-system,BlinkMacSystemFont,"Segoe UI","PingFang SC","Microsoft YaHei",sans-serif}
.wrap{max-width:960px;margin:0 auto;padding:32px 20px 60px}
h1{font-size:26px;margin:0 0 6px}
h2{font-size:18px;margin:32px 0 12px;padding-bottom:8px;border-bottom:1px solid var(--line)}
.sub{color:var(--muted);margin:0 0 24px}
.badge{display:inline-block;background:var(--accent-soft);color:var(--accent);border-radius:6px;padding:2px 9px;font-size:12px;font-weight:600;margin-right:6px}
.sites{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:12px}
.site-card{display:block;background:var(--card);border:1px solid var(--line);border-radius:10px;padding:14px 16px;text-decoration:none;color:inherit}
.site-card:hover{border-color:var(--accent)}
.site-card.current{border-color:var(--accent);box-shadow:0 0 0 2px var(--accent-soft)}
.site-name{font-weight:700;color:var(--accent);margin-bottom:4px}
.site-desc{font-size:13px;color:var(--muted)}
.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:16px 18px}
table{width:100%%;border-collapse:collapse;font-size:14px}
th,td{text-align:left;padding:9px 10px;border-bottom:1px solid var(--line)}
th{color:var(--muted);font-weight:600;background:#f6f8fa}
tr:last-child td{border-bottom:none}
td.num{text-align:right;font-variant-numeric:tabular-nums}
a{color:var(--accent)}
code{background:#eff1f3;border-radius:4px;padding:1px 5px;font:13px/1.5 ui-monospace,SFMono-Regular,Consolas,monospace}
pre{background:#0d1117;color:#e6edf3;border-radius:10px;padding:14px 16px;overflow-x:auto;font:13px/1.6 ui-monospace,SFMono-Regular,Consolas,monospace;margin:0}
.bar{display:flex;gap:10px;align-items:center;margin-bottom:12px;flex-wrap:wrap}
input{flex:1;min-width:200px;padding:9px 12px;border:1px solid var(--line);border-radius:8px;font-size:14px;background:var(--card)}
button{border:1px solid var(--line);background:var(--card);border-radius:8px;padding:8px 14px;cursor:pointer;font-size:13px;color:var(--fg)}
button:hover{border-color:var(--accent);color:var(--accent)}
#pkgs{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:4px 12px;max-height:320px;overflow-y:auto;font-size:12.5px;color:var(--muted);margin-top:10px}
#pkgs div{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.tip{font-size:13px;color:var(--muted);margin-top:10px}
.footer{margin-top:36px;font-size:12.5px;color:var(--muted);line-height:1.9}
</style>
</head>
<body>
<div class="wrap">
<h1>BE7000 a73 软件包源</h1>
<p class="sub">
<span class="badge">%s</span>
<span class="badge">%s</span>
<span class="badge">%d 个 apk / %.1f MB</span>
由 GitHub Actions 自动编译并按同一把私钥签名，源码与配置锁定，保证与设备 vermagic 一致。
</p>
<h2>三个软件源</h2>
<div class="sites">%s</div>
<h2>本站点包含的包（%s）</h2>
<div class="card">
<table>
<thead><tr><th>分类</th><th>涵盖内容</th><th style="text-align:right">包数</th><th style="text-align:right">体积</th><th>索引</th></tr></thead>
<tbody>
%s
</tbody>
</table>
</div>
<h2>路由器端配置</h2>
<div class="card">
<div class="bar"><span>把下面内容写入 <code>/etc/apk/repositories</code>，然后执行 <code>apk update</code></span><button onclick="copyCfg()">复制配置</button></div>
<pre id="cfg">%s</pre>
<p class="tip">签名公钥与设备 <code>/etc/apk/keys/public-key.pem</code> 一致；右侧站点均使用同一把签名密钥。直接访问分类目录会 404，apk 会自动读取目录下的 <code>packages.adb</code>，属正常行为。</p>
</div>
<h2>包名检索（本站共 %d 个）</h2>
<div class="card">
<div class="bar"><input id="q" placeholder="输入包名关键字过滤，如 luci、honk、xray、python" oninput="render()"><span id="cnt" class="tip"></span></div>
<div id="pkgs"></div>
</div>
<div class="footer">
<div>构建仓库：<code>%s</code> · 构建时间：%s</div>
<div>架构：<code>%s</code> · 源码基线：<code>zh8416/openwrt@d86a0a440cdbdf43da5c80386f7d2a2165be3424</code></div>
<div>%s</div>
</div>
</div>
<script>
const PKGS=%s;
const el=document.getElementById('pkgs'),cnt=document.getElementById('cnt');
function render(){const q=document.getElementById('q').value.trim().toLowerCase();
 const list=q?PKGS.filter(function(p){return p.toLowerCase().indexOf(q)>=0;}):PKGS;
 cnt.textContent='显示 '+list.length+' / '+PKGS.length;
 el.innerHTML=list.slice(0,1500).map(function(p){return '<div title="'+p+'">'+p+'</div>';}).join('');
}
function copyCfg(){const t=document.getElementById('cfg').textContent;
 if(navigator.clipboard){navigator.clipboard.writeText(t).then(function(){alert('已复制');});}
 else{alert('请手动选中复制');}
}
render();
</script>
</body>
</html>
""" % (
        html.escape(args.scope),
        html.escape(args.scope),
        html.escape(args.repository),
        total_count,
        total_bytes / 1048576,
        "".join(site_cards),
        html.escape(args.repository),
        rows,
        html.escape(REPOSITORIES),
        total_count,
        html.escape(args.repository),
        html.escape(args.built_at or "-"),
        html.escape(args.arch),
        trim_note,
        payload,
    )

    with open(os.path.join(args.site, "index.html"), "w", encoding="utf-8", newline="\n") as f:
        f.write(page)
    print("generated index.html: %d packages, %.1f MB" % (total_count, total_bytes / 1048576))


if __name__ == "__main__":
    main()
