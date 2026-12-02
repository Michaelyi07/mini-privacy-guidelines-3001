# -*- coding: utf-8 -*-
"""交付校验脚本：四项 golden / 逐项六字段 / 位置口径 / 三源集合等式 / 占位与通俗用语。

用途（对应投标承诺的验证闸）：
  1. completeness check：官方模板必备章节齐全
  2. golden-list：四个信息项逐字出现且不多不少
  3. per-item 六字段非空（共享为空=显式「不共享、不委托」，fail-closed）
  4. location：目的=资源地图 only、精度=街道级；禁「精准定位/持续定位/精确位置」
  5. set-equality：{指引项} == {对照表信息项} == {接口桩覆盖信息项}，
     且对照表接口集合 == 接口桩接口集合
  6. contact/主体名称占位；指引正文无接口标识符（通俗语言）
"""

import argparse
import json
import os
import re
import sys

if sys.stdout is not None:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_GUIDELINES = os.path.join(ROOT, "docs", "privacy_guidelines.md")
DEFAULT_MAPPING = os.path.join(ROOT, "tables", "interface_mapping.md")
DEFAULT_STUB = os.path.join(ROOT, "data", "interfaces_stub.json")

GOLDEN_ITEMS = ["手机号", "微信昵称与头像", "位置", "相册与相机"]
REQUIRED_FIELDS = [
    "收集目的", "使用方式", "存储地点与期限",
    "共享与委托处理情况", "用户权利与行使方式", "联系方式",
]
REQUIRED_SECTIONS = [
    "一、收集方（开发者）主体信息", "二、我们处理的信息", "三、第三方插件",
    "四、你的权益", "五、信息的存储", "六、信息的使用规则", "七、信息的对外提供",
    "联系方式（占位）", "待客户填写清单",
]
FORBIDDEN_IN_GUIDELINES = [  # 接口标识符不得出现在通俗指引正文
    "wx.", "open-type", "getPhoneNumber", "chooseAvatar", "chooseMedia",
    "getLocation", "chooseMedia(", "gcj02", "nickname\"",
]
FORBIDDEN_LOCATION_PHRASES = ["精准定位", "持续定位", "精确位置"]


class GateFailure(Exception):
    """任一闸失败时抛出，携带全部失败清单。"""


def parse_items(guidelines_text):
    """从指引文本解析逐项小节 -> {item: {field: value}}。"""
    items = {}
    for name in GOLDEN_ITEMS:
        m = re.search(r"^### %s\s*$" % re.escape(name), guidelines_text, re.M)
        if not m:
            continue
        section = guidelines_text[m.end():]
        nxt = re.search(r"^### |^## ", section, re.M)
        if nxt:
            section = section[:nxt.start()]
        fields = {}
        for field in REQUIRED_FIELDS:
            # 值两侧只容许空格/制表符，不容许换行——防止空字段吞下一行当值（fail-closed）
            fm = re.search(r"^-\s*%s[：:][ \t]*(.+?)[ \t]*$" % re.escape(field), section, re.M)
            fields[field] = fm.group(1).strip() if fm else ""
        items[name] = fields
    return items


def norm_iface(cell):
    """接口名规范化：去反引号与尾注「（...）」，得到与接口桩一致的裸接口名。"""
    name = cell.strip().replace("`", "")
    name = re.sub(r"（[^）]*）$", "", name).strip()
    return name


def parse_mapping(mapping_text):
    """解析对照表 markdown 表格 -> (items 集合, [(interface, item), ...])。"""
    rows = []
    for line in mapping_text.splitlines():
        s = line.strip()
        if not (s.startswith("|") and s.endswith("|")):
            continue
        cells = [c.strip() for c in s.strip("|").split("|")]
        if len(cells) < 9 or cells[0] in ("信息项",) or set(cells[0]) <= {"-", " ", ":"}:
            continue
        rows.append(cells)
    items = {r[0] for r in rows}
    interfaces = [(norm_iface(r[6]), r[0]) for r in rows]
    return items, interfaces


def parse_stub(stub_data):
    """解析接口桩 JSON -> (collects 集合, [(interface, item), ...])。"""
    interfaces = [(i["interface"], i["collects"]) for i in stub_data["interfaces"]]
    collects = {i["collects"] for i in stub_data["interfaces"]}
    return collects, interfaces


def run_all(guidelines_text, mapping_text, stub_data):
    """跑全部闸，返回 [(gate, ok, detail)]；任一失败 raise GateFailure(失败清单)。"""
    results = []
    fails = []

    # 1 结构完整性
    missing_sec = [s for s in REQUIRED_SECTIONS if s not in guidelines_text]
    results.append(("structure", not missing_sec, "missing=%s" % missing_sec))
    if missing_sec:
        fails.append("structure: 缺章节 %s" % missing_sec)

    # 2 golden 四项
    items = parse_items(guidelines_text)
    got = sorted(items.keys())
    ok = got == sorted(GOLDEN_ITEMS)
    results.append(("golden_items", ok, "got=%s" % got))
    if not ok:
        fails.append("golden_items: 实际解析到 %s" % got)

    # 3 六字段非空（共享字段必须显式非空，fail-closed）
    for name, fields in items.items():
        for field, val in fields.items():
            if not val:
                fails.append("fields: 「%s」缺字段「%s」或为空" % (name, field))
    empty_share = [n for n, f in items.items()
                   if not f.get("共享与委托处理情况", "").strip()]
    if empty_share:
        fails.append("fields(fail-closed): 共享字段为空 %s" % empty_share)
    results.append(("fields", not any(f.startswith("fields") for f in fails),
                    "empty/missing 见 fails"))

    # 4 位置口径
    loc = items.get("位置", {})
    purpose = loc.get("收集目的", "")
    usage = loc.get("使用方式", "")
    ok_purpose = purpose.startswith("只用于资源地图") and "附近" in purpose
    ok_precision = ("街道" in usage and "只到街道级" in usage)
    bad = [p for p in FORBIDDEN_LOCATION_PHRASES if p in guidelines_text]
    ok_loc = ok_purpose and ok_precision and not bad
    results.append(("location", ok_loc,
                    "purpose_ok=%s precision_ok=%s forbidden=%s" % (ok_purpose, ok_precision, bad)))
    if not ok_purpose:
        fails.append("location: 位置收集目的未限定「资源地图」")
    if not ok_precision:
        fails.append("location: 位置精度未写「只到街道级」")
    if bad:
        fails.append("location: 出现禁用措辞 %s" % bad)

    # 5 集合等式（指引项 == 对照表项 == 桩覆盖项；对照表接口 == 桩接口）
    m_items, m_ifaces = parse_mapping(mapping_text)
    s_items, s_ifaces = parse_stub(stub_data)
    g_set, m_set, s_set = set(items.keys()), m_items, s_items
    eq_items = (g_set == m_set == s_set == set(GOLDEN_ITEMS))
    eq_ifaces = ({i for i, _ in m_ifaces} == {i for i, _ in s_ifaces})
    results.append(("set_equality_items", eq_items,
                    "guidelines=%s mapping=%s stub=%s" % (sorted(g_set), sorted(m_set), sorted(s_set))))
    results.append(("set_equality_interfaces", eq_ifaces,
                    "mapping=%s stub=%s" % (sorted(i for i, _ in m_ifaces), sorted(i for i, _ in s_ifaces))))
    if not eq_items:
        fails.append("set_equality_items: 三源信息项集合不一致 %s / %s / %s"
                     % (sorted(g_set), sorted(m_set), sorted(s_set)))
    if not eq_ifaces:
        fails.append("set_equality_interfaces: 对照表与桩的接口集合不一致")

    # 6 占位 + 通俗语言
    ok_contact = ("主体名称：【占位】" in guidelines_text
                  and "联系邮箱：【占位】" in guidelines_text)
    bad_lang = [t for t in FORBIDDEN_IN_GUIDELINES if t in guidelines_text]
    ok_lang = not bad_lang
    results.append(("placeholders", ok_contact, "contact/主体 占位"))
    results.append(("plain_language", ok_lang, "forbidden=%s" % bad_lang))
    if not ok_contact:
        fails.append("placeholders: 主体名称或联系方式未使用占位")
    if bad_lang:
        fails.append("plain_language: 指引正文出现接口标识符 %s" % bad_lang)

    if fails:
        raise GateFailure("; ".join(fails))
    return results


def load_inputs(guidelines_path, mapping_path, stub_path):
    with open(guidelines_path, "r", encoding="utf-8") as f:
        guidelines_text = f.read()
    with open(mapping_path, "r", encoding="utf-8") as f:
        mapping_text = f.read()
    with open(stub_path, "r", encoding="utf-8") as f:
        stub_data = json.load(f)
    return guidelines_text, mapping_text, stub_data


def main():
    ap = argparse.ArgumentParser(description="交付校验（四项/六字段/位置/集合等式/占位）")
    ap.add_argument("--guidelines", default=DEFAULT_GUIDELINES)
    ap.add_argument("--mapping", default=DEFAULT_MAPPING)
    ap.add_argument("--stub", default=DEFAULT_STUB)
    args = ap.parse_args()
    guidelines_text, mapping_text, stub_data = load_inputs(
        args.guidelines, args.mapping, args.stub)
    try:
        results = run_all(guidelines_text, mapping_text, stub_data)
    except GateFailure as e:
        print("FAIL: %s" % e)
        return 1
    for gate, _ok, detail in results:
        print("PASS %-26s %s" % (gate, detail))
    print("ALL %d GATES PASSED" % len(results))
    return 0


if __name__ == "__main__":
    sys.exit(main())
