"""Private, offline hand-off between fresh visitor agents and the report writer."""
import argparse
from contextlib import redirect_stdout
from datetime import datetime, timedelta, timezone
import hashlib
import json
from pathlib import Path
import re
import secrets
import sys


PRIVATE = Path(__file__).resolve().parent / "private"
FIXTURE = PRIVATE / "DCBA_personas_v1.json"
SHA256 = "87f14cb4f26c6b4d52ea56815201f90d24e48b8bdd3d3880ee6f7e213e182ffd"
VIEWS = {"desktop": [1440, 900], "mobile": [390, 844]}
LANGUAGES = {"ja": "日本語", "en": "英語", "yue": "広東語"}
JST = timezone(timedelta(hours=9))
CORE = [f"{i:02}" for i in range(1, 11)]
FIELDS = {"reaction": "印象・気持ちの変化", "friction": "不満・曖昧さと強さ、行動への影響",
          "next": "この先の意向（未実施）", "limits": "未確認・環境の制約"}


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def save(path, obj):
    with path.open("x", encoding="utf-8") as file:
        json.dump(obj, file, ensure_ascii=False, indent=2)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def text(value):
    return isinstance(value, str) and bool(value.strip())


def load_cases(extra):
    if not FIXTURE.is_file():
        raise ValueError(f"非公開の {FIXTURE.name} を復元してください。_persona/README.md 参照")
    data = read(FIXTURE)
    raw = json.dumps(data, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    require(hashlib.sha256(raw.encode()).hexdigest() == SHA256, "固定条件 v1 が一致しません")
    cases = {c["id"]: dict(c) for c in data["cases"]}
    require(list(cases) == CORE, "固定10件が不正です")
    for who in ("09", "10"):
        cases[who]["scenario"] = data["lumina"] + "\n\n" + cases[who]["scenario"]
    if extra:
        batch = read(extra)
        require(isinstance(batch, list) and batch, "追加は空でないJSON配列で指定してください")
        for c in batch:
            require(isinstance(c, dict) and set(c) == {"id", "device", "language", "scenario"},
                    "追加条件のキーは id, device, language, scenario です")
            who = c["id"]
            require(text(who) and re.fullmatch(r"X[0-9]{2,4}", who) and who not in cases,
                    "追加IDは重複しない X01, X02 … を使ってください")
            require(text(c["scenario"]) and c["device"] in VIEWS and c["language"] in LANGUAGES,
                    f"{who} の初期条件・端末・言語を確認してください")
            cases[who] = c
    return cases


def start(args):
    cases = load_cases(args.extra)
    key = datetime.now(JST).strftime("%Y%m%d-%H%M%S-") + secrets.token_hex(4)
    root = PRIVATE / "runs" / key
    root.mkdir(parents=True)
    meta = dict(run=key, version=1, site=args.site, ids=list(cases),
                views={i: VIEWS[c["device"]] for i, c in cases.items()},
                languages={i: c["language"] for i, c in cases.items()})
    save(root / "run.json", meta)
    for who, case in cases.items():
        (root / who).mkdir()
        save(root / who / "brief.json", case)
    print(json.dumps(meta))


def summary(root, meta):
    pending = [i for i in meta["ids"] if not (root / i / "visit.json").exists()]
    return dict(run=meta["run"], pending=pending, complete=not pending)


def record(root, meta, batch):
    require(isinstance(batch, list) and batch, "stdin に訪問結果をJSON配列で渡してください")
    pending = set(summary(root, meta)["pending"])
    # Check the entire batch before writing any of it.
    for row in batch:
        require(isinstance(row, dict) and set(row) == {"id", "route", *FIELDS}, "訪問結果のキーが不正です")
        who = row["id"]
        require(text(who) and who in pending, "対象外、重複、または記録済みのIDです")
        pending.remove(who)
        route = row["route"]
        require(isinstance(route, list) and route and all(map(text, route)), f"{who} の観察経路がありません")
        require(all(text(row[k]) for k in FIELDS), f"{who} に未記入欄があります")
    for row in batch:
        save(root / row["id"] / "visit.json", row)


def check_complete(root, meta):
    state = summary(root, meta)
    require(state["complete"], "未完了 " + ", ".join(state["pending"]))


def collect(root, meta):
    check_complete(root, meta)
    site = "公開版" if meta["site"] == "public" else "ローカル版"
    print(f"# DCBA ペルソナ訪問記録　{site}　v1\n")
    print(f"実施識別子　{meta['run']}（日本時間）\n")
    print("初期条件を固定した模擬訪問。実際の顧客の意見や注文実績は示していません。")
    for index, who in enumerate(meta["ids"]):
        if index == 0:
            print("\n## 固定10件")
        elif index == len(CORE):
            print("\n## 今回だけの追加枠")
        row = read(root / who / "visit.json")
        w, h = meta["views"][who]
        lang = LANGUAGES[meta["languages"][who]]
        print(f"\n### {who}　{lang}　{w} × {h}\n")
        scenario = read(root / who / "brief.json")["scenario"]
        print(scenario.split("\n\n", 1)[-1] if who in ("09", "10") else scenario)
        print("\n**訪問の経路と観察**\n")
        for n, step in enumerate(row["route"], 1):
            print(f"{n}. {step}")
        for k, label in FIELDS.items():
            print(f"\n**{label}**　{row[k]}")


def finish(root, meta):
    """The reviewer supplies the comparison only after every independent visit."""
    check_complete(root, meta)
    review = json.load(sys.stdin)
    require(isinstance(review, dict) and all(text(review.get(k)) for k in
            ("target", "previous", "summary")), "target, previous, summary が必要です")
    changes = review.get("changes")
    require(isinstance(changes, dict) and set(changes) == set(CORE)
            and all(text(v) for v in changes.values()), "固定10件の差分を過不足なく記載してください")
    out = root / f"DCBA_persona_v1_{meta['site']}_{meta['run']}.md"
    with out.open("x", encoding="utf-8") as stream, redirect_stdout(stream):
        print("# DCBA ペルソナ再訪レビュー\n")
        print(f"**実施対象**　{review['target']}\n")
        print(f"**比較元**　{review['previous']}\n")
        print("## まとめ\n")
        print(review["summary"])
        print("\n## 固定10件の変化\n")
        for who in CORE:
            print(f"- **{who}**　{changes[who]}")
        print("\n---\n")
        collect(root, meta)
    print(out)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    cmd = parser.add_subparsers(dest="action", required=True)
    p = cmd.add_parser("start")
    p.add_argument("--site", choices=["public", "local"], default="public")
    p.add_argument("--extra", type=Path)
    for name in ("brief", "record", "status", "collect", "finish"):
        p = cmd.add_parser(name)
        p.add_argument("run")
        if name == "brief":
            p.add_argument("who")
    args = parser.parse_args()
    if args.action == "start":
        return start(args)
    require(re.fullmatch(r"\d{8}-\d{6}-[0-9a-f]{8}", args.run), "実施識別子が不正です")
    root = PRIVATE / "runs" / args.run
    meta = read(root / "run.json")
    if args.action == "brief":
        require(args.who in meta["ids"], "対象外のIDです")
        print(read(root / args.who / "brief.json")["scenario"])
    elif args.action == "collect":
        collect(root, meta)
    elif args.action == "finish":
        finish(root, meta)
    else:
        if args.action == "record":
            record(root, meta, json.load(sys.stdin))
        print(json.dumps(summary(root, meta)))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, TypeError) as error:
        sys.exit(str(error))
