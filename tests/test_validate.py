# -*- coding: utf-8 -*-
"""交付校验闸的 pytest 用例：全量正例 + 负例（缺字段/多接口/位置措辞/共享空白）。

负例口径（对应投标承诺）：把实现被测行为删掉，测试必须红——
即改动交付文本/桩中受闸保护的点后，run_all 必须抛 GateFailure。
"""

import copy
import json
import os

import pytest

from tools.validate import GateFailure, load_inputs, run_all

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def texts():
    return load_inputs(
        os.path.join(ROOT, "docs", "privacy_guidelines.md"),
        os.path.join(ROOT, "tables", "interface_mapping.md"),
        os.path.join(ROOT, "data", "interfaces_stub.json"),
    )


def test_all_gates_pass_on_delivered_text():
    g, m, s = texts()
    results = run_all(g, m, s)
    assert len(results) == 8
    assert all(ok for _g, ok, _d in results)


def test_missing_field_fails():
    g, m, s = texts()
    broken = g.replace("- 使用方式：你在登录页面点击「用手机号登录」并同意本指引后",
                       "- 使用方式：（占位）")  # 置空不算删除行，直接删行更狠
    # 直接删除整行字段
    broken = "\n".join(
        ln for ln in g.splitlines()
        if not ln.startswith("- 使用方式：你在登录页面点击")
    )
    with pytest.raises(GateFailure):
        run_all(broken, m, s)


def test_sharing_blank_fails_fail_closed():
    g, m, s = texts()
    head, sep, tail = g.partition("### 相册与相机")
    assert sep, "锚点「### 相册与相机」必须命中（否则测试假绿）"
    broken = head + sep + tail.replace(
        "- 共享与委托处理情况：不共享、不委托处理。",
        "- 共享与委托处理情况：", 1)
    assert broken != g
    with pytest.raises(GateFailure):
        run_all(broken, m, s)


def test_extra_interface_in_stub_fails_set_equality():
    g, m, s = texts()
    broken = copy.deepcopy(s)
    broken["interfaces"].append(
        {"interface": "wx.getClipboardData", "kind": "api",
         "collects": "相册与相机", "required": False})
    # 桩接口集合 > 对照表接口集合 -> set_equality_interfaces 失败
    with pytest.raises(GateFailure):
        run_all(g, m, broken)


def test_location_wrong_purpose_fails():
    g, m, s = texts()
    broken = g.replace("只用于资源地图：在你打开「资源地图」页面时",
                       "用于向你推荐附近优惠活动：在你打开「资源地图」页面时")
    assert broken != g
    with pytest.raises(GateFailure):
        run_all(broken, m, s)


def test_location_continuous_tracking_wording_fails():
    g, m, s = texts()
    broken = g.replace("不会在后台一直跟踪你的位置", "将在后台持续定位你的位置")
    assert broken != g
    with pytest.raises(GateFailure):
        run_all(broken, m, s)


def test_contact_not_placeholder_fails():
    g, m, s = texts()
    broken = g.replace("联系邮箱：【占位】", "联系邮箱：privacy@example-site.cn")
    assert broken != g
    with pytest.raises(GateFailure):
        run_all(broken, m, s)


def test_stub_json_is_valid_and_collects_cover_golden():
    g, m, s = texts()
    collects = {i["collects"] for i in s["interfaces"]}
    assert collects == {"手机号", "微信昵称与头像", "位置", "相册与相机"}
    json.dumps(s, ensure_ascii=False)  # 可序列化
