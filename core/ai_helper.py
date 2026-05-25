"""
Airtest++ AI 智能助手模块
内置对接市面上免费/低成本大模型 API：
  - 通义千问 (qwen-turbo, qwen-plus)
  - Kimi/Moonshot (moonshot-v1-8k)
  - 智谱 GLM-4-Flash（完全免费）
  - DeepSeek (deepseek-chat, deepseek-coder)

使用方式：
  1. 在 config/settings.yaml 中填入你的 API Key
  2. 调用 ai_chat() 或 ai_generate_report()
  3. 没有 API Key 时，会返回内置离线建议
"""

import os
import json
import time
from typing import Dict, List, Optional

from .config import Config


# ============ 内置离线知识库（无网络/无 API Key 时使用）============

OFFLINE_KNOWLEDGE = {
    "定位元素": """定位元素有三种方式：
1️⃣ 图像识别：最通用，但受分辨率影响
   touch(Template("btn.png", threshold=0.6))
2️⃣ Poco：UI树定位，最稳定（推荐游戏/APP）
   poco("Button").click()
3️⃣ 坐标：兜底方案，不推荐
   touch((500, 800))
""",
    "报错排查": """排查步骤：
1. 检查设备是否连接：adb devices
2. 确认图片路径正确且分辨率匹配
3. 调高 timeout：wait(Template("x.png"), timeout=20)
4. 查看日志：reports/logs/test_run.log
5. 开启调试模式：threshold 调低看看能否识别到
""",
    "提速": """提速技巧：
⚡ 用 wait() 替代 sleep()
⚡ 调低 threshold 到 0.6（特征明显时）
⚡ 使用 record_pos 预定位
⚡ 关闭设备动画
⚡ 用 Poco 替代图像识别
⚡ 多设备并行执行
""",
    "登录用例": """登录用例示例：
from pages.login_page import LoginPage
login_page = LoginPage()
login_page.login(username="test_user", password="test_pass")
assert HomePage().is_logged_in()
""",
    "poco": """Poco 使用指南：
初始化：poco = AndroidUiautomationPoco()
常用方法：
• poco("Button").click()
• poco(text="确定").click()
• poco("Input").set_text("hello")
• poco.wait_for_appearance(timeout=5)
查看 UI 树：AirtestIDE → Poco Assistant
""",
    "并行": """多设备并行方案：
1. 在 config/settings.yaml 配置多台设备
2. 使用 DeviceManager 管理设备池
3. 运行：python run.py --parallel
框架已内置 AirtestMulti 支持。
""",
    "default": """这个问题很具体！建议你先检查：
1. 控制台是否有详细错误信息
2. 尝试降低 threshold 看看能否匹配到
3. 确认设备和应用状态正常

如果需要更详细的帮助，描述一下：
• 什么场景下出现的问题？
• 报错信息是什么？
• 使用的是图像识别还是 Poco？
"""
}


def _get_offline_reply(question: str) -> str:
    """根据关键词匹配离线知识库"""
    q = question.lower()
    for keyword, reply in OFFLINE_KNOWLEDGE.items():
        if keyword in q:
            return reply
    return OFFLINE_KNOWLEDGE["default"]


# ============ AI API 对接 ============

class AIProvider:
    """AI 服务提供商基类"""

    def __init__(self, name: str, api_key: str, base_url: str, model: str):
        self.name = name
        self.api_key = api_key
        self.base_url = base_url
        self.model = model

    def chat(self, messages: List[Dict], timeout: int = 30) -> str:
        raise NotImplementedError


class OpenAICompatibleProvider(AIProvider):
    """
    兼容 OpenAI 格式的 API 提供商
    适用于：通义千问、Kimi/Moonshot、智谱、DeepSeek
    """

    def chat(self, messages: List[Dict], timeout: int = 30) -> str:
        try:
            import requests
        except ImportError:
            return "[Error] 未安装 requests，请执行：pip install requests"

        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}"
        }

        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": 0.7,
            "max_tokens": 2048
        }

        try:
            resp = requests.post(
                f"{self.base_url}/chat/completions",
                headers=headers,
                json=payload,
                timeout=timeout
            )
            resp.raise_for_status()
            data = resp.json()
            return data["choices"][0]["message"]["content"]
        except Exception as e:
            return f"[Error] {self.name} 调用失败: {e}"


# ============ 预设免费/低成本模型配置 ============

PRESET_PROVIDERS = {
    "zhipu": {
        "name": "智谱 GLM-4-Flash",
        "base_url": "https://open.bigmodel.cn/api/paas/v4",
        "model": "glm-4-flash",  # 完全免费
        "note": "智谱 GLM-4-Flash 目前完全免费，推荐优先使用"
    },
    "qwen": {
        "name": "通义千问",
        "base_url": "https://dashscope.aliyuncs.com/compatible-mode/v1",
        "model": "qwen-turbo",  # 有免费额度
        "note": "阿里云 DashScope，新用户有免费额度"
    },
    "moonshot": {
        "name": "Kimi (Moonshot)",
        "base_url": "https://api.moonshot.cn/v1",
        "model": "moonshot-v1-8k",  # 有免费额度
        "note": "Moonshot，新用户赠送 15元额度"
    },
    "deepseek": {
        "name": "DeepSeek",
        "base_url": "https://api.deepseek.com/v1",
        "model": "deepseek-chat",  # 低成本
        "note": "DeepSeek，价格便宜效果优秀"
    }
}


def _get_active_provider() -> Optional[AIProvider]:
    """从配置中获取当前启用的 AI 提供商"""
    ai_config = Config.get("ai", {})
    provider_key = ai_config.get("provider", "zhipu")
    api_key = ai_config.get("api_key", "")

    if not api_key:
        return None

    preset = PRESET_PROVIDERS.get(provider_key)
    if not preset:
        return None

    return OpenAICompatibleProvider(
        name=preset["name"],
        api_key=api_key,
        base_url=preset["base_url"],
        model=preset["model"]
    )


def ai_chat(question: str, context: str = "", use_offline: bool = False) -> str:
    """
    AI 智能问答

    Args:
        question: 用户问题
        context: 上下文信息（如当前报错日志）
        use_offline: 强制使用离线知识库

    Returns:
        AI 回复或离线建议
    """
    if use_offline:
        return _get_offline_reply(question)

    provider = _get_active_provider()
    if not provider:
        # 没有 API Key，返回离线建议
        return _get_offline_reply(question)

    system_prompt = """你是 Airtest++ 智能测试助手，专门帮助测试人员解决自动化测试中的问题。
你的回答要简洁、实用，多用代码示例，适当使用 emoji 让回答更生动。
如果用户遇到报错，请给出具体的排查步骤和修复方案。"""

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": f"问题：{question}\n\n上下文：{context}"}
    ]

    reply = provider.chat(messages)
    if reply.startswith("[Error]"):
        # API 调用失败，降级到离线
        return _get_offline_reply(question)
    return reply


def ai_generate_report(test_results: List[Dict]) -> str:
    """
    AI 自动生成测试报告分析

    Args:
        test_results: 测试结果列表，每项包含 name, status, duration, message

    Returns:
        AI 生成的测试报告分析（Markdown 格式）
    """
    provider = _get_active_provider()

    # 统计数据
    total = len(test_results)
    passed = sum(1 for r in test_results if r.get("status") == "passed")
    failed = sum(1 for r in test_results if r.get("status") == "failed")
    skipped = sum(1 for r in test_results if r.get("status") == "skipped")

    # 构建 Prompt
    results_text = "\n".join([
        f"- {r['name']}: {r['status']} (耗时{r.get('duration',0):.1f}s) {r.get('message','')}"
        for r in test_results
    ])

    prompt = f"""请根据以下自动化测试结果，生成一份专业的测试报告分析。

测试统计：
- 总用例数：{total}
- 通过：{passed}
- 失败：{failed}
- 跳过：{skipped}
- 通过率：{passed/total*100:.1f}% if total > 0 else 0%

用例详情：
{results_text}

请从以下几个方面分析并输出 Markdown 格式报告：
1. 总体评价（一句话总结）
2. 失败的用例分析（可能的原因和修复建议）
3. 性能分析（哪些用例耗时过长，优化建议）
4. 后续行动建议（优先级排序）

要求语言简洁专业，适合发给开发和测试团队阅读。"""

    if not provider:
        # 离线生成简单报告
        return _generate_offline_report(test_results, total, passed, failed, skipped)

    messages = [
        {"role": "system", "content": "你是资深测试工程师，擅长自动化测试报告分析和质量评估。"},
        {"role": "user", "content": prompt}
    ]

    reply = provider.chat(messages)
    if reply.startswith("[Error]"):
        return _generate_offline_report(test_results, total, passed, failed, skipped)
    return reply


def _generate_offline_report(results: List[Dict], total: int, passed: int, failed: int, skipped: int) -> str:
    """离线生成基础报告"""
    lines = [
        "# Airtest++ 测试报告分析",
        "",
        f"**总体评价**：本次测试共执行 {total} 个用例，通过 {passed} 个，失败 {failed} 个，跳过 {skipped} 个，通过率 {passed/total*100:.1f if total else 0}%。",
        "",
        "## 失败用例分析",
        ""
    ]

    failed_cases = [r for r in results if r.get("status") == "failed"]
    if failed_cases:
        for r in failed_cases:
            lines.append(f"- **{r['name']}**：{r.get('message', '未提供错误信息')}")
            lines.append("  - 建议：检查截图是否过期、设备连接是否稳定、timeout 是否过短")
            lines.append("")
    else:
        lines.append("✅ 所有用例均通过，未发现失败项。")
        lines.append("")

    lines.extend([
        "## 性能分析",
        ""
    ])

    # 找出耗时最长的3个
    sorted_by_time = sorted(results, key=lambda x: x.get("duration", 0), reverse=True)[:3]
    lines.append("耗时最长的用例：")
    for r in sorted_by_time:
        lines.append(f"- {r['name']}：{r.get('duration',0):.1f}s")
    lines.extend([
        "",
        "优化建议：",
        "- 用 `wait()` 替代 `sleep()` 减少无效等待",
        "- 调低图像识别 threshold（从 0.7 降到 0.6）",
        "- 使用 Poco 替代部分图像识别",
        "",
        "## 后续行动建议",
        ""
    ])

    if failed > 0:
        lines.append(f"1. **优先修复** {failed} 个失败用例（可能是截图过期或环境问题）")
    lines.append("2. **性能优化**：对耗时较长的用例进行识别加速调优")
    lines.append("3. **稳定性提升**：增加弹窗拦截和重试机制覆盖")
    lines.append("4. **资源维护**：定期清理过期截图，更新匹配模板")
    lines.append("")
    lines.append("---")
    lines.append("💡 提示：接入 AI API 后，报告分析将更加智能和深入。在 `config/settings.yaml` 中配置你的 API Key 即可体验。")

    return "\n".join(lines)


def ai_diagnose_error(error_message: str, screenshot_path: str = None) -> str:
    """
    AI 诊断错误原因

    Args:
        error_message: 报错信息
        screenshot_path: 报错时的截图路径（可选）

    Returns:
        诊断结果和修复建议
    """
    provider = _get_active_provider()

    context = f"报错信息：{error_message}"
    if screenshot_path:
        context += f"\n截图路径：{screenshot_path}"

    prompt = f"""请诊断以下 Airtest 自动化测试报错，给出可能的原因和修复方案：

{context}

请按以下格式回复：
🔍 可能原因：
✅ 修复方案：
⚠️ 预防措施："""

    if not provider:
        return _get_offline_reply(error_message)

    messages = [
        {"role": "system", "content": "你是 Airtest 自动化测试专家，擅长报错诊断和问题解决。"},
        {"role": "user", "content": prompt}
    ]

    reply = provider.chat(messages)
    if reply.startswith("[Error]"):
        return _get_offline_reply(error_message)
    return reply
