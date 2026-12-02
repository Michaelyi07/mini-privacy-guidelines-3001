# Verification Log（真实运行记录）

环境：Windows（win32）· Python 3.13.14 · git 2.55.0.windows.3 · 仓库标准库实现，无第三方依赖

## Gate 1-8：tools/validate.py（2026-12-02 真实运行）

```
$ python tools/validate.py
PASS structure                  missing=[]
PASS golden_items               got=['位置', '微信昵称与头像', '手机号', '相册与相机']
PASS fields                     empty/missing 见 fails
PASS location                   purpose_ok=True precision_ok=True forbidden=[]
PASS set_equality_items         guidelines=['位置', '微信昵称与头像', '手机号', '相册与相机'] mapping=['位置', '微信昵称与头像', '手机号', '相册与相机'] stub=['位置', '微信昵称与头像', '手机号', '相册与相机']
PASS set_equality_interfaces    mapping=['button open-type="chooseAvatar"', 'button open-type="getPhoneNumber"', 'input type="nickname"', 'wx.chooseMedia', 'wx.getFuzzyLocation'] stub=['button open-type="chooseAvatar"', 'button open-type="getPhoneNumber"', 'input type="nickname"', 'wx.chooseMedia', 'wx.getFuzzyLocation']
PASS placeholders               contact/主体 占位
PASS plain_language             forbidden=[]
ALL 8 GATES PASSED
（退出码 0）
```

## Gate 9：pytest 全量（正例 + 负例）

```
$ python -m pytest -v
configfile: pytest.ini
testpaths: tests
collecting ... collected 8 items

tests/test_validate.py::test_all_gates_pass_on_delivered_text PASSED     [ 12%]
tests/test_validate.py::test_missing_field_fails PASSED                  [ 25%]
tests/test_validate.py::test_sharing_blank_fails_fail_closed PASSED      [ 37%]
tests/test_validate.py::test_extra_interface_in_stub_fails_set_equality PASSED [ 50%]
tests/test_validate.py::test_location_wrong_purpose_fails PASSED         [ 62%]
tests/test_validate.py::test_location_continuous_tracking_wording_fails PASSED [ 75%]
tests/test_validate.py::test_contact_not_placeholder_fails PASSED        [ 87%]
tests/test_validate.py::test_stub_json_is_valid_and_collects_cover_golden PASSED [100%]

============================== 8 passed in 0.06s ==============================
```

负例证明闸有效（删掉被测行为测试必红）：
- `test_missing_field_fails`：删除任一「使用方式」行 → 闸报「缺字段」
- `test_sharing_blank_fails_fail_closed`：共享字段置空 → 闸报 fail-closed
- `test_extra_interface_in_stub_fails_set_equality`：桩多一个接口 → 集合等式失败
- `test_location_wrong_purpose_fails`：位置用途改「推荐优惠活动」→ 闸报未限定资源地图
- `test_location_continuous_tracking_wording_fails`：出现「持续定位」→ 闸报禁词
- `test_contact_not_placeholder_fails`：联系方式填真实值 → 闸报占位缺失

## 通俗语言 pass（plain_language 闸留痕）

指引正文（docs/privacy_guidelines.md）经 `plain_language` 闸检查：无 `wx.*`、`open-type`、`getPhoneNumber`、`chooseAvatar`、`chooseMedia`、`getLocation`、`gcj02` 等接口标识符；接口名只出现在对照表与接口桩。全文无「精准定位/持续定位/精确位置」措辞。

## 独立上下文审查留痕（2026-12-02）

独立审查代理（全新会话，输入=订单原文+仓库，机制级判定）实测：validate 8 闸全过退出码 0、pytest 8 passed、负例手工破坏（删字段行 / 桩加未声明接口）均真实失败。审查发现 2 项 MAJOR 并已修复后复验全绿：

1. 位置接口口径：`wx.getLocation` 官方口径为精确位置，与文本「只到街道级」矛盾 → 桩与对照表改 `wx.getFuzzyLocation`（模糊地理位置，userFuzzyLocation），与「只到街道级、不跟踪」自洽。
2. 相册授权方向：`wx.chooseMedia` 为「收集你选中的照片或视频信息」（读取），原标注「相册（仅写入）」属 `saveImageToPhotosAlbum` 的方向 → 对照表改为「收集你选中的照片或视频信息（相册读取）；摄像头」。

## 结构依据（微信官方模板，2026-12-02 核验）

指引章节结构对齐微信公众平台《小程序用户隐私保护指引》内容介绍（developers.weixin.qq.com/miniprogram/dev/framework/user-privacy/miniprogram-intro.html）现行要求：收集方主体信息 / 处理的信息（逐项用途）/ 第三方插件与 SDK / 用户权益（撤回授权、通知开发者删除、查阅复制更正删除、注销）/ 存储期限与地区 / 使用规则 / 对外提供（共享/转让/公开披露）。本单无第三方 SDK，第三节如实声明无。
