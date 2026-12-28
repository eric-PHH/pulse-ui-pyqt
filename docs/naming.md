# 命名与风格基准（Naming & Style Baseline）

本文件是 **pulseui**（PyQt5 / GPL-3.0-or-later，仓库 `pulse-ui-pyqt`）与
**pulsewidgets**（PySide6 / MIT，仓库 `pulse-widgets`）共同的规范。两库由同一位作者维护，
对外承诺"换库只换包名"，所以名字、签名与视觉必须同源，代码必须各自独立。

当前对齐锚：**pulseui 0.3.2** ↔ `docs/api_snapshot.json`（321 个根名字，其中 291 个类、
21 个模块级函数、7 个其它名，含 `theme` / `resource` 两个保留名）。

---

## 1. 谁是基准

| 维度 | 基准 | 跟随 | 理由 |
|---|---|---|---|
| API、命名、签名、枚举值 | `pulseui` | `pulsewidgets` | 已发布 PyPI / 已被现役工程引用，改名会破坏下游 |
| 产品推广、License 友好 | — | `pulsewidgets` | MIT + PySide6(LGPL)，闭源项目可直接采用 |

规则：

1. **公开名由 pulseui 定义**，冻结在 `docs/api_snapshot.json`。pulsewidgets 只照抄拼写。
2. pulsewidgets 缺的能力先登记进 `pulse-widgets/compat/target_api.json`，再实现；**不允许自造同义新名**。
3. pulsewidgets 可以先有实现，但对外名必须回头补进 pulseui，或明确标为私有（前缀 `_`）。
4. 版本各自 semver 演进，**不合版号**；对齐关系用 `api_snapshot.json` 的 `version` 记录。

## 2. 平替的唯一定义

下游工程换库**只改包名**，其余一字不动：

```python
# GPL / PyQt5 环境
from pulseui import PushButton, PrimaryPushButton, SwitchButton, setTheme, themeColor

# MIT / PySide6 环境
from pulsewidgets import PushButton, PrimaryPushButton, SwitchButton, setTheme, themeColor
```

必须保持一致的：类名、方法名、参数名与顺序、枚举成员名**与值**、信号名、模块级函数名。

刻意不一致的：

- **包名不同**——这是平替的开关，不做同名包。
- 模块内部路径不做承诺（`pulseui.widgets.basic.button` ↔ `pulsewidgets.controls.button` 之类）。
  跨库引用一律走 **包根**。
- `theme` 在两边都是**子模块**（`pulseui.theme` / `pulsewidgets.theme`），不要用同名函数顶替。

## 3. 命名规则

- **类** PascalCase；同族用限定前缀：`PushButton` / `PrimaryPushButton` / `TransparentPushButton` /
  `TogglePushButton`；`ToolButton` 族同理。
- **枚举**成员 UPPER_SNAKE，值取首字母大写：`Theme.LIGHT = "Light"`、`Theme.DARK = "Dark"`、`Theme.AUTO = "Auto"`。
- **方法** camelCase（Qt 传承，pulseui 既有习惯）：`setText` / `setVal` / `getVal` / `setError` / `isError` /
  `setChecked` / `isChecked` / `setCurrentItem` / `currentRouteKey` / `addItem` / `addPage` / `setThemeColor`。
- **信号**：过去式 + 名词，如 `clicked` / `toggled` / `checkedChanged` / `themeChangedFinished`。
- **模块级函数** camelCase：`setTheme` / `toggleTheme` / `isDarkTheme` / `themeColor` / `setThemeColor` /
  `setFont` / `setStyleSheet`。
- snake_case 是 pulsewidgets 的**内部**风格，只能作为额外别名存在，不能成为对外主名。
- 一个语义只允许一个对外主名（避免 `Switch` 与 `SwitchButton` 同时作为主名）。别名必须是旧名的兼容层，而不是第二套命名。

## 4. 视觉基准

- 语义色、圆角、间距、字号、动效统一收敛到 **`pulse-widgets/src/pulsewidgets/theme/tokens.json`**
  （pulsewidgets 运行时直接读它；pulseui 侧以 `theme/color.py`、`qss/` 与 `docs/api_snapshot.json` 对齐）。
- **已完全一致**：`success` / `warning` / `error` 与 pulseui `PulseSystemColor` 的三组值逐字节相同。
- **accent 已统一（2026-12-28 起）**：pulseui `qconfig.themeColor` 的 `#009FAA`（light）/ `#29F1FF`（dark）
  与 pulsewidgets `tokens.json` 同值；hover / pressed 也按 pulseui 那一套 HSV 派生
  （`#00B7C3` / `#008A94`，`#4FF3FF` / `#24D2DE`），`series[0]` 跟着 accent 走。
  于是两库默认观感一致，平替连颜色都不用改。
  例外是 `system_accent()`：它读的是操作系统真实 accent（Windows 上可能是 `#0078D4`），
  与库默认色无关，`follow_system_accent()` 仍会按设计覆盖默认。
  再改一次色的做法：只动 `pulsewidgets/theme/tokens.json` 一处 → 跑 `tests/test_token_spec.py`
  → 重出 `docs/images`；pulseui 侧对应动 `qconfig.themeColor` 与
  `theme/style_sheet.py` 的 `ThemeColor.PRIMARY`，两边都要重出图。

## 5. 法律边界（不可越线）

- 共享的是**名字、接口形状、视觉规格**，不是代码。
- **GPLv3 代码 / QSS / 资源图不得进入 MIT 包**（会传染）。反向 MIT → GPL 合法，但同样不做：
  两库保持零 `import` 关系，各自独立实现（pulsewidgets 纯 `QPainter`，无 `_rc`、无 QSS 树）。
- 新控件在 pulsewidgets 里的实现只能参考接口与视觉，不得复制 pulseui 源码片段。

## 6. 机器校验

```bash
# 主库：快照必须与当前代码一致，过期即失败
python tools/export_api_snapshot.py --check

# 平替库：承诺名必须能从包根导入，且覆盖率不得回退
cd pulse-widgets
python tools/api_coverage.py --baseline
python -m pytest tests/test_api_coverage.py tests/test_naming_compat.py
```

- `pulse-widgets/compat/pulseui_surface.json` 是 `docs/api_snapshot.json` 的冻结副本，用
  `python tools/api_coverage.py --sync ../docs/api_snapshot.json` 刷新。
- 覆盖率现状（2026-12-28）：类名 36/291、函数 5/21、共享类上的方法 289/390（74.1%）。
  分母是 pulseui **全量**公开面（含配置系统、QSS 层、图标绘制），不是"必须 100%"的承诺；
  它的用途是**防倒退**和**看缺口**，`--missing` 可列全部缺口。

## 7. 变更流程

1. 新能力：先在 pulseui 定名 → `python tools/export_api_snapshot.py` → 在 pulsewidgets 登记
   `compat/target_api.json` → 实现 → `--sync` 快照 → `--baseline` 刷新基线。
2. 改名 / 删名：视为破坏性变更，两库都要升 minor 并在 README 写迁移说明。
3. 视觉变更：只改 `tokens.json`（必要时同步 pulseui 的对应色值），再重出 `docs/images/` 与示例截图。
