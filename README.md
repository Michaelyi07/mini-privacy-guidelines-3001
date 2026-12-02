# 会员小程序隐私保护指引文本 + 接口对照表

会员小程序的《用户隐私保护指引》文本稿与「接口—信息项」对照表，按微信公众平台《小程序用户隐私保护指引》填写要求编写；含机械化校验闸与 pytest 负例。

All data fictional; no real personal or enterprise information; no client name. 主体名称与联系方式使用占位（AC3），提审前由客户确认（见指引文末「待客户填写清单」）。

## What is inside

| Path | Content |
|---|---|
| `docs/privacy_guidelines.md` | 交付物 1：隐私保护指引文本（中文通俗版，章节结构对齐微信官方模板：主体信息 / 处理的信息 / 第三方插件与程序组件 / 你的权益 / 存储 / 使用规则 / 对外提供 / 联系方式） |
| `tables/interface_mapping.md` | 交付物 2：接口与信息项对照表（每个实际调用的隐私接口 ↔ 信息项；位置项用模糊位置接口 `wx.getFuzzyLocation` 对齐「只到街道级」口径） |
| `data/interfaces_stub.json` | S3-MINI 接口桩：小程序实际调用的隐私接口清单（依赖桩，见下） |
| `tools/validate.py` | 校验闸：golden 四项 / 逐项六字段 / 位置口径（资源地图·街道级）/ 三源集合等式 / 占位与通俗语言 |
| `tests/test_validate.py` | pytest：全量正例 + 6 个负例（缺字段 / 共享空白 / 多接口 / 位置改用途 / 联系方式非占位） |

## 集成点（stub 对接点）

| Dependency | Order ref | Stub shape | Swap point |
|---|---|---|---|
| S3-MINI（会员小程序 v1） | 本单依赖，允许接口桩先行 | `data/interfaces_stub.json`：`interfaces[] = {interface, kind, collects, required}` | 小程序联调后，把实际调用的隐私接口/组件逐条替换本清单（保持 `collects` 命名与指引信息项一致），重跑 `python tools/validate.py` 与 `pytest`，集合等式不破即仍合规 |

## 口径说明

- 信息项名称（手机号 / 微信昵称与头像 / 位置 / 相册与相机）逐字取自订单范围句，指引、对照表、接口桩三处一致。
- 「共享与委托处理」为空即失察，故一律显式写「不共享、不委托处理」（fail-closed）。
- 位置项只声明「资源地图」用途与「只到街道级」精度；「精准定位 / 持续定位 / 精确位置」为校验禁词。
- 指引正文不含任何接口标识符（`wx.*`、`open-type` 等）；接口名只出现在对照表与接口桩。
- 存储期限中的「30 天 / 十五个工作日」为草案值，属「待客户填写清单」确认项。

## Running

```bash
python tools/validate.py     # 8 项校验闸，全过输出 ALL GATES PASSED，退出码 0
pytest -v                    # 8 个用例（正例 1 + 负例 6 + 桩结构 1）
```

## AC 映射（验收标准 → 对应物）

| AC | 对应物 |
|---|---|
| 1. 每项个人信息都写明目的、方式与期限 | 指引四项逐项六字段（目的/使用方式/存储地点与期限/共享与委托/用户权利/联系方式）；`tools/validate.py` fields 闸 |
| 2. 对照表中每个调用的隐私接口都有对应的信息项 | 对照表接口列 ↔ 信息项列；接口桩；`set_equality_interfaces` / `set_equality_items` 闸 |
| 3. 文本中的联系方式与主体名称使用占位 | 指引第一、八节 + 文末「待客户填写清单」；`placeholders` 闸 + 负例 `test_contact_not_placeholder_fails` |
