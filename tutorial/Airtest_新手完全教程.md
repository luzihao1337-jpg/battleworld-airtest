# Airtest++ 新手完全教程

> 本教程专为零基础同学编写，从安装到进阶，手把手带你掌握 Airtest 自动化测试。  
> 配合 **Airtest++** 框架使用效果更佳（我们做了超多优化和可视化工具！）

---

## 目录

1. [认识 Airtest++](#一认识-airtest)
2. [环境搭建](#二环境搭建)
3. [第一个自动化脚本](#三第一个自动化脚本)
4. [核心概念详解](#四核心概念详解)
5. [Page Object 模式实战](#五page-object-模式实战)
6. [提升稳定性](#六提升稳定性)
7. [提升执行速度](#七提升执行速度)
8. [多设备并行测试](#八多设备并行测试)
9. [查看测试报告](#九查看测试报告)
10. [常见问题排错](#十常见问题排错)
11. [Airtest++ 专属功能](#十一airtest-专属功能)
12. [多类型测试整合平台](#十二多类型测试整合平台)
13. [进阶技巧](#十三进阶技巧)

---

## 一、认识 Airtest

### 1.1 什么是 Airtest？

Airtest 是网易开源的一款**跨平台 UI 自动化测试框架**，支持：

- **Android** 手机/平板 APP 和游戏
- **iOS** 设备（需 Mac + Xcode）
- **Windows** 桌面应用程序
- **Web** 网页（配合 Selenium）

它最大的特点是**基于图像识别**，不需要知道 App 的内部结构，只要能看到界面就能自动化。

### 1.2 Airtest vs 其他工具

| 工具 | 定位方式 | 学习难度 | 适用场景 |
|------|---------|---------|---------|
| Airtest | 图像识别 + UI 树 | 低 | 游戏、复杂 UI、多端混合 |
| Appium | UI 树（XML） | 中 | 原生 APP、标准控件 |
| Selenium | DOM 元素 | 中 | Web 网页 |
| PyAutoGUI | 图像/坐标 | 低 | 简单桌面自动化 |

### 1.3 本框架的优势

我们在 Airtest 基础上做了**30+ 项优化**：

- **PO 模式**：页面元素集中管理，一改全改
- **自动重试**：偶发失败自动重试 3 次
- **弹窗拦截**：自动关闭广告/权限/升级弹窗
- **平台抽象**：一套代码跑 Android + Windows + Web
- **设备池管理**：多设备动态分配，自动并行
- **可视化报告**：测试完成自动生成美观 HTML 报告
- **AI 助手**：内置智能问答，随时解惑

---

## 二、环境搭建

### 2.1 安装 AirtestIDE（推荐新手）

AirtestIDE 是一个**可视化集成开发环境**，自带录制功能。

**步骤：**

1. 访问官网：https://airtest.netease.com
2. 下载对应系统的版本（Windows 下载 `AirtestIDE-win.zip`）
3. 解压到任意目录（**路径不要含中文**）
4. 双击 `AirtestIDE.exe` 启动

> 你当前已经拥有 AirtestIDE-win-1.2.17，可直接使用！

### 2.2 安装 Python 依赖

打开命令行（CMD 或 PowerShell），执行：

```bash
pip install airtest pocoui pyyaml selenium
```

**各包作用：**

| 包名 | 作用 |
|------|------|
| `airtest` | 核心自动化库 |
| `pocoui` | Poco UI 树定位 |
| `pyyaml` | 读取 YAML 配置文件 |
| `selenium` | Web 浏览器自动化 |

### 2.3 连接第一台设备

#### Android 真机

1. 手机开启 **开发者选项** → **USB 调试**
2. 用数据线连接电脑
3. 手机上允许调试授权
4. AirtestIDE 右侧「远程设备连接」应显示你的手机

#### Android 模拟器

推荐使用 **MuMu模拟器**、**雷电模拟器** 或 **Android Studio 自带模拟器**。

模拟器一般自动连接，如果不行尝试：

```bash
adb connect 127.0.0.1:7555  # MuMu 默认端口
adb connect 127.0.0.1:5555  # 其他模拟器
```

#### Windows 应用

1. AirtestIDE → 「Windows 窗体连接」
2. 点击选择器，拖动到目标窗口
3. 或输入窗口标题正则表达式

---

## 三、第一个自动化脚本

### 3.1 使用 AirtestIDE 录制（最快上手）

1. 连接设备后，在 IDE 左侧新建 `.air` 脚本
2. 在设备画面上**直接点击、滑动**
3. IDE 自动在代码区生成对应代码
4. 点击「运行」按钮查看效果

**录制的代码长这样：**

```python
# -*- coding: utf-8 -*-
from airtest.core.api import *

auto_setup(__file__)

touch(Template(r"tpl123456789.png", record_pos=(0.123, -0.456), resolution=(1080, 1920)))
swipe(Template(r"tpl987654321.png"), vector=[0.5, -0.5])
assert_exists(Template(r"tpl_success.png"), "请找到成功提示")
```

### 3.2 手动编写（推荐）

录制适合快速原型，但维护性不好。建议手写：

```python
# -*- coding: utf-8 -*-
from airtest.core.api import *

# 自动初始化
auto_setup(__file__)

# 等待元素出现（最多等10秒）
wait(Template("start_button.png"), timeout=10)

# 点击
touch(Template("start_button.png"))

# 输入文字
text("username123")

# 滑动（从屏幕右边滑到左边）
swipe((1000, 500), (200, 500))

# 断言：判断某个元素存在
assert_exists(Template("home_page_icon.png"), "应该进入首页")

# 截图留证
snapshot(msg="操作完成截图")
```

### 3.3 常用 API 速查表

| API | 作用 | 示例 |
|-----|------|------|
| `touch()` | 点击 | `touch(Template("btn.png"))` |
| `double_click()` | 双击 | `double_click((500, 800))` |
| `swipe()` | 滑动 | `swipe((500, 1000), (500, 500))` |
| `text()` | 输入文字 | `text("Hello")` |
| `wait()` | 等待元素 | `wait(Template("x.png"), timeout=10)` |
| `exists()` | 判断存在 | `if exists(Template("x.png")):` |
| `assert_exists()` | 断言存在 | `assert_exists(Template("x.png"))` |
| `snapshot()` | 截图 | `snapshot(msg="备注")` |
| `sleep()` | 休眠 | `sleep(2)` |
| `keyevent()` | 按键 | `keyevent("BACK")` |

---

## 四、核心概念详解

### 4.1 Template（模板）

`Template` 是 Airtest 的核心，代表一张**待识别的截图**。

```python
from airtest.core.api import Template

# 基础用法
tpl = Template("button.png")

# 指定识别阈值（默认0.7，越低越容易匹配但可能误识别）
tpl = Template("button.png", threshold=0.6)

# 指定点击位置（默认点中心）
# target_pos: 1=左上 2=中上 3=右上 4=左中 5=中心 6=右中 7=左下 8=中下 9=右下
tpl = Template("button.png", target_pos=5)

# 分辨率适配（在多设备上很有用）
tpl = Template("button.png", resolution=(1080, 1920))
```

### 4.2 Poco（UI 树定位）

对于游戏（Unity、Cocos2d-x）和原生 App，Poco 比图像识别**更稳定**。

```python
from poco.drivers.android.uiautomation import AndroidUiautomationPoco

poco = AndroidUiautomationPoco()

# 通过类型定位
poco("Button").click()

# 通过文字定位
poco(text="确定").click()

# 通过 name 定位
poco("btn_login").click()

# 链式定位
poco("ScrollView").child("Button")[2].click()

# 等待出现
poco("Loading").wait_for_appearance(timeout=10)
poco("Loading").wait_for_disappearance(timeout=10)
```

**图像识别 vs Poco 怎么选？**

| 场景 | 推荐方式 | 原因 |
|------|---------|------|
| 游戏（Unity/cocos）| Poco | 图像易抖动，UI 树稳定 |
| 标准原生 App | Poco | 元素有 ID/文本，定位精准 |
| WebView/H5 页面 | 图像识别 | Poco 可能穿透不了 |
| 动态/不规则元素 | 图像识别 | 没有标准 UI 属性 |
| 弹窗/广告 | 图像识别 | 弹窗可能是系统层 |

### 4.3 坐标系

Airtest 使用**绝对坐标**，原点 (0, 0) 在左上角：

```
(0,0) ----------→ X
  |
  |    (540, 960) ← 屏幕中心（1080x1920）
  |
  ↓ Y
```

**注意**：不同设备分辨率不同，**尽量避免写死坐标**！

如果必须用坐标，可以按比例计算：

```python
from airtest.core.api import device

w, h = device().get_current_resolution()
center_x = w // 2
center_y = h // 2

touch((center_x, center_y))
```

---

## 五、Page Object 模式实战

### 5.1 为什么需要 PO 模式？

**传统写法的问题：**

```python
# test_login.py
def test_login():
    touch(Template("images/login_btn.png"))
    text("user")
    touch(Template("images/password_input.png"))
    text("pass")
    touch(Template("images/submit.png"))
```

- 元素散落在各个用例中
- UI 一改，所有用例都要改
- 可读性差，不知道在操作什么页面

**PO 模式写法：**

```python
# pages/login_page.py
class LoginPage(BasePage):
    USERNAME_INPUT = "login_username.png"
    PASSWORD_INPUT = "login_password.png"
    LOGIN_BUTTON = "login_button.png"

    def login(self, username, password):
        self.input_text(self.USERNAME_INPUT, username)
        self.input_text(self.PASSWORD_INPUT, password)
        self.click(self.LOGIN_BUTTON)
        return self

# cases/test_login.py
def test_login():
    LoginPage().login("user", "pass")
    assert HomePage().is_logged_in()
```

### 5.2 框架中的 PO 基类

我们已为你封装好 `BasePage`，直接使用：

```python
from core.base_page import BasePage
from core.decorators import log_action

class MyPage(BasePage):
    # 页面唯一标识，用于判断当前是否在页面
    page_identifier = "my_page_logo.png"

    # 定义元素
    BUTTON_A = "btn_a.png"
    INPUT_B = "input_b.png"

    @log_action("点击按钮A")
    def do_something(self):
        self.click(self.BUTTON_A)
        return self  # 链式调用

    def fill_form(self, text):
        self.input_text(self.INPUT_B, text)
        return self
```

### 5.3 链式调用

```python
MyPage() \
    .do_something() \
    .fill_form("hello") \
    .click("submit.png")
```

---

## 六、提升稳定性

### 6.1 用 wait 替代 sleep

```python
# ❌ 不好：不管元素有没有都等3秒
sleep(3)
touch(Template("btn.png"))

# ✅ 好：元素出现了就继续，最多等10秒
wait(Template("btn.png"), timeout=10)
touch(Template("btn.png"))
```

### 6.2 使用重试装饰器

```python
from core.decorators import retry

@retry(max_attempts=3, interval=1)
def unstable_operation():
    # 这个操作不稳定，失败会自动重试3次
    touch(Template("network_btn.png"))
```

### 6.3 弹窗自动拦截

```python
from core.popup_handler import PopupHandler

popup = PopupHandler()

# 注册常见弹窗
popup.add_template("images/popups/upgrade.png")
popup.add_template("images/popups/ad_close.png")

# 执行关键操作前，先清弹窗
popup.wait_for_clear(timeout=5)

# 或者装饰器方式
from core.decorators import popup_safe

@popup_safe(popup)
def critical_operation():
    touch(Template("important_btn.png"))
```

### 6.4 失败自动截图

```python
from core.decorators import screenshot_on_failure

@screenshot_on_failure
def test_something():
    touch(Template("might_fail.png"))
    # 如果失败，会自动截图保存到 reports/screenshots/
```

---

## 七、提升执行速度

### 7.1 调低识别阈值

特征明显的按钮可以调低 threshold：

```python
# 默认 0.7，可以降到 0.6 提速
touch(Template("very_distinct_btn.png", threshold=0.6))
```

### 7.2 使用 record_pos 预定位

如果元素位置固定，可以预先记录位置，避免全屏搜索：

```python
# record_pos 是相对屏幕中心的位置 (-1~1)
touch(Template("btn.png", record_pos=(0.2, -0.3)))
```

### 7.3 关闭设备动画

Android 开发者选项中关闭：

- 窗口动画缩放 → **关闭**
- 过渡动画缩放 → **关闭**
- 动画程序时长缩放 → **关闭**

### 7.4 减少截图频率

合并连续操作：

```python
# ❌ 每次操作都截图
snapshot()
touch(A)
snapshot()
touch(B)
snapshot()

# ✅ 只在关键点截图
touch(A)
touch(B)
snapshot(msg="关键状态")
```

---

## 八、多设备并行测试

### 8.1 配置多设备

编辑 `config/settings.yaml`：

```yaml
devices:
  android:
    - serial: "ABCD1234"
      resolution: [1080, 1920]
    - serial: "EFGH5678"
      resolution: [1080, 2400]
```

### 8.2 使用设备池

```python
from core.device_manager import DeviceManager

dm = DeviceManager()
dm.initialize()

# 获取一个空闲设备
device = dm.get_device(platform="android", timeout=30)
if device:
    try:
        adapter = device.adapter
        # 执行测试...
    finally:
        dm.release_device(device.serial)
```

### 8.3 全量并行执行

```python
# 在所有空闲设备上同时跑同一个用例
results = dm.run_on_all_devices(my_test_function)

for serial, result in results.items():
    print(f"设备 {serial}: {result}")
```

---

## 九、查看测试报告

### 9.1 Airtest 自带报告

运行完脚本后执行：

```bash
airtest report path/to/your_script.air --log_root path/to/log --outfile report.html
```

### 9.2 框架增强报告

使用框架的报告生成器：

```python
from utils.report_generator import ReportGenerator, TestResult

report = ReportGenerator()
report.start_run()

# ... 执行用例 ...
report.add_result(TestResult(
    name="test_login",
    status="passed",  # passed / failed / skipped
    duration=12.5,
    message="登录成功",
    screenshot="reports/screenshots/login.png"
))

report.end_run()
report_path = report.generate()
print(f"报告已生成: {report_path}")
```

报告包含：
- 统计概览（总用例、通过率、耗时）
- 用例执行详情
- 失败截图查看
- 日志详情展开

---

## 十、常见问题排错

### Q1: 设备连接不上？

```bash
# 1. 检查 adb 是否识别到设备
adb devices

# 2. 如果没有，尝试重启 adb
adb kill-server
adb start-server

# 3. 检查 USB 调试是否开启
# 4. 换条数据线（有些线只能充电）
```

### Q2: 图像识别失败？

1. **检查图片路径**是否正确
2. **降低 threshold** 到 0.6 试试
3. **确认分辨率**：不同设备需要不同分辨率的截图
4. **重新截图**：UI 可能更新了
5. **使用 Poco** 替代图像识别

### Q3: 脚本运行很慢？

1. 用 `wait()` 替代 `sleep()`
2. 调低 threshold
3. 关闭设备动画
4. 检查是否有不必要的 snapshot()

### Q4: Poco 找不到元素？

1. 确认游戏/App **已集成 Poco SDK**（游戏需要）
2. 使用 AirtestIDE 的 **Poco Assistant** 查看 UI 树
3. 尝试用 `poco(text="xxx")` 或 `poco(name="xxx")` 定位
4. 有些 WebView 页面 Poco 无法穿透，改用图像识别

### Q5: Windows 应用连接不上？

1. 以**管理员身份**运行 AirtestIDE
2. 确保应用窗口**没有被最小化**
3. 尝试用进程名连接：`windows:///?process_re=app.exe`

---

## 十一、Airtest++ 专属功能

### 11.1 小白模式 —— 不写代码就能跑测试

如果你刚入门，还没完全学会写脚本，可以直接用 Airtest++ 的可视化控制台：

1. 用浏览器打开 `ui/dashboard.html`
2. 确保左上角显示的是「小白模式」
3. 勾选你想测试的场景（比如 🔐 登录流程测试）
4. 点巨大的「一键启动」按钮
5. 看实时日志和进度条，等它跑完
6. 测试完成后，AI 会自动生成分析报告

就是这么简单！完全不用写代码。

### 11.2 深度模式 —— 精细控制每个参数

如果你已经会写 Airtest 了，切换到「深度模式」：

- 自由选择要跑哪些用例
- 调节识别阈值（0.1~1.0）
- 设置超时时间、重试次数、轮询间隔
- 开启单步调试（每一步执行完会暂停）
- 选择执行模式（串行 / 并行）
- 勾选是否启用弹窗拦截、失败截图、灰度加速、AI 报告

### 11.3 AI 智能助手

控制台右下角常驻一个 🤖 AI 助手，你可以问它：

- "怎么定位这个元素？"
- "脚本报错了怎么排查？"
- "帮我写个登录用例"
- "怎么让脚本跑得更快？"
- "Poco 和图像识别该选哪个？"

**没有 API Key 也能用！** 离线知识库已经内置了常见问题的答案。

**想让 AI 更智能？** 推荐接入 **智谱 GLM-4-Flash**，完全免费：
1. 访问 [open.bigmodel.cn](https://open.bigmodel.cn) 注册
2. 创建 API Key
3. 在控制台「AI 设置」页面粘贴保存

### 11.4 AI 自动生成测试报告

测试完成后，AI 会自动分析结果并生成报告，包含：

- **总体评价**：一句话总结本次测试质量
- **失败分析**：每个失败用例的原因 + 修复建议
- **性能分析**：哪些用例耗时过长
- **行动建议**：按 P0/P1/P2 优先级排序

在代码里也可以调用：

```python
from core.ai_helper import ai_generate_report

results = [
    {"name": "test_login", "status": "passed", "duration": 12.5, "message": "登录成功"},
    {"name": "test_wrong", "status": "failed", "duration": 15.0, "message": "识别超时"},
]

report_md = ai_generate_report(results)
print(report_md)
```

### 11.5 AI 报错诊断

遇到报错不知道咋整？把报错信息丢给 AI：

```python
from core.ai_helper import ai_diagnose_error

advice = ai_diagnose_error(
    error_message="PocoNoSuchNodeException: ...",
    screenshot_path="reports/screenshots/error.png"
)
print(advice)
```

---

## 十二、进阶技巧

### 11.1 自定义日志

```python
from utils.logger import get_logger

logger = get_logger()
logger.info("普通信息")
logger.warning("警告信息")
logger.error("错误信息")
```

### 11.2 读取测试数据

```python
import yaml

with open("data/test_accounts.yaml", "r") as f:
    accounts = yaml.safe_load(f)

for account in accounts:
    test_login(account["username"], account["password"])
```

### 11.3 平台切换

```python
from core.platform_adapter import PlatformAdapter

# 同一套代码跑不同平台
for platform in ["android", "windows", "web"]:
    with PlatformAdapter(platform) as adapter:
        # 执行通用测试逻辑
        run_common_tests(adapter)
```

### 11.4 接入 CI/CD

在 `Jenkinsfile` 或 `.gitlab-ci.yml` 中添加：

```yaml
test:
  script:
    - pip install -r requirements.txt
    - python -m pytest cases/ --html=reports/report.html
  artifacts:
    paths:
      - reports/
```

---

## 附录：项目目录结构参考

```
airtest_framework/
├── config/
│   └── settings.yaml          # 配置文件
├── core/
│   ├── __init__.py
│   ├── base_page.py           # PO 基类
│   ├── config.py              # 配置读取
│   ├── decorators.py          # 装饰器
│   ├── device_manager.py      # 设备管理
│   ├── platform_adapter.py    # 平台适配
│   └── popup_handler.py       # 弹窗处理
├── utils/
│   ├── __init__.py
│   ├── logger.py              # 日志工具
│   ├── report_generator.py    # 报告生成
│   └── image_utils.py         # 图像处理
├── pages/                     # 页面对象
│   ├── login_page.py
│   └── home_page.py
├── cases/                     # 测试用例
│   └── test_login.py
├── data/                      # 测试数据
├── images/                    # 截图资源
│   ├── android/
│   ├── ios/
│   ├── win/
│   └── web/
├── reports/                   # 报告输出
│   └── logs/
├── ui/
│   └── dashboard.html         # 可视化控制台
└── tutorial/
    └── Airtest_新手完全教程.md   # 本教程
```

---

## 十二、多类型测试整合平台（新增！）

Airtest++ 不再只是 Airtest 的增强，现在是一个**一站式测试平台**，整合了四大测试能力。

### 12.1 四大测试能力一览

| 类型 | 图标 | 技术方案 | 用例格式 | 适合测什么 |
|------|------|---------|---------|-----------|
| **Airtest** | 📱 | 图像识别 + Poco | Python 脚本 | APP、游戏、桌面应用 |
| **API 接口** | 🔗 | requests | YAML/JSON | RESTful 接口、微服务 |
| **性能压测** | ⚡ | 自研并发引擎 | YAML | 接口并发、容量评估 |
| **Web UI** | 🌐 | Selenium | YAML | 网页功能、兼容性 |

### 12.2 在控制台切换测试类型

打开 `ui/dashboard.html`，在「一键启动」按钮上方有四个标签：

- 📱 **Airtest** - 原来的图像识别自动化
- 🔗 **API 接口** - RESTful 接口测试
- ⚡ **性能压测** - 并发压力测试
- 🌐 **Web UI** - 浏览器自动化

点击切换后，**小白模式的场景卡片**和**深度模式的参数面板**都会自动变为对应测试类型的专属内容。

### 12.3 API 接口测试快速上手

**用例格式（YAML）：**

```yaml
- name: 获取用户列表
  url: https://jsonplaceholder.typicode.com/users
  method: GET
  assertions:
    - type: status_code
      expected: 200
    - type: response_contains
      expected: "id"

- name: 创建帖子
  url: https://jsonplaceholder.typicode.com/posts
  method: POST
  headers:
    Content-Type: application/json
  body:
    title: "测试"
    body: "Airtest++"
    userId: 1
  assertions:
    - type: status_code
      expected: 201
    - type: json_path
      path: $.id
      expected_is_not_null: true
```

**运行：**

```bash
python run.py --type api --case cases/api/demo_api_cases.yaml
```

**支持的断言类型：**

- `status_code` - 状态码匹配
- `json_path` - JSON 路径取值匹配
- `response_contains` - 响应文本包含

### 12.4 性能压测快速上手

**用例格式（YAML）：**

```yaml
- name: 用户列表接口压测
  url: https://jsonplaceholder.typicode.com/users
  method: GET
  concurrent: 10    # 并发用户数
  duration: 30      # 压测时长（秒）
  ramp_up: 5        # 启动爬坡（秒）
```

**运行：**

```bash
python run.py --type perf --case cases/perf/demo_perf_cases.yaml
```

**报告指标：**

- TPS（每秒事务数）
- 平均/最小/最大响应时间
- P50 / P90 / P99 分位响应时间
- 错误率

### 12.5 Web UI 测试快速上手

**用例格式（YAML）：**

```yaml
- name: 百度搜索
  url: https://www.baidu.com
  browser: chrome
  steps:
    - action: input
      selector: '#kw'
      value: "Airtest++"
    - action: click
      selector: '#su'
    - action: sleep
      seconds: 2
    - action: assert_text
      selector: '.result'
      expected: "Airtest"
```

**运行：**

```bash
python run.py --type web_ui --case cases/web_ui/demo_web_ui_cases.yaml
```

**支持的操作（action）：**

- `open` - 打开 URL
- `input` - 输入文本
- `click` - 点击元素
- `assert_text` - 断言文本
- `assert_exist` - 断言元素存在
- `screenshot` - 截图
- `sleep` - 等待
- `back` / `refresh` - 返回/刷新

### 12.6 统一报告与 AI 分析

无论哪种测试类型，执行完成后都会生成：

1. **标准 HTML 报告** - 统一的统计卡片 + 详情表格
2. **AI 分析报告** - 根据测试类型给出专属优化建议

在「报告中心」可以看到所有历史报告，并带有类型标签（Airtest / API / 性能 / Web UI）。

---

## 十三、进阶技巧

---

## 下一步

1. 打开 `ui/dashboard.html`，体验可视化控制台
2. 在控制台顶部切换不同测试类型，感受一站式测试平台
3. 参考 `cases/api/`、`cases/perf/`、`cases/web_ui/` 的示例用例
4. 遇到问题，点击右下角的 🤖 **AI 助手** 提问

祝你测试愉快！🎉
