"""
报告生成器
将测试结果转换为美观的 HTML 报告
支持 Airtest 原生日志 + 自定义增强
"""

import os
import json
import time
from typing import List, Dict
from datetime import datetime


class TestResult:
    """单个测试结果"""

    def __init__(self, name: str, status: str = "pending", duration: float = 0,
                 message: str = "", screenshot: str = None, logs: List[str] = None):
        self.name = name
        self.status = status  # passed / failed / skipped / pending
        self.duration = duration
        self.message = message
        self.screenshot = screenshot
        self.logs = logs or []
        self.timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")


class ReportGenerator:
    """HTML 报告生成器"""

    def __init__(self, output_dir: str = None):
        self.output_dir = output_dir or "reports"
        self.results: List[TestResult] = []
        self.start_time = None
        self.end_time = None
        os.makedirs(self.output_dir, exist_ok=True)

    def start_run(self):
        """开始测试运行"""
        self.start_time = time.time()
        self.results = []

    def end_run(self):
        """结束测试运行"""
        self.end_time = time.time()

    def add_result(self, result: TestResult):
        """添加测试结果"""
        self.results.append(result)

    def add_result_from_airtest(self, log_root: str):
        """
        从 Airtest 日志目录解析结果
        """
        # Airtest 生成的 log.txt 路径
        log_file = os.path.join(log_root, "log.txt")
        if not os.path.exists(log_file):
            return

        # 解析 Airtest 日志格式
        # 这里简化处理，实际需要解析 Airtest 的 log.html 数据结构
        pass

    def generate(self, filename: str = None) -> str:
        """
        生成 HTML 报告

        Returns:
            报告文件路径
        """
        if filename is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"test_report_{timestamp}.html"

        report_path = os.path.join(self.output_dir, filename)

        stats = self._calculate_stats()
        html_content = self._build_html(stats)

        with open(report_path, "w", encoding="utf-8") as f:
            f.write(html_content)

        return report_path

    def _calculate_stats(self) -> Dict:
        """计算统计信息"""
        total = len(self.results)
        passed = sum(1 for r in self.results if r.status == "passed")
        failed = sum(1 for r in self.results if r.status == "failed")
        skipped = sum(1 for r in self.results if r.status == "skipped")

        duration = 0
        if self.start_time and self.end_time:
            duration = self.end_time - self.start_time

        return {
            "total": total,
            "passed": passed,
            "failed": failed,
            "skipped": skipped,
            "pass_rate": f"{(passed / total * 100):.1f}%" if total > 0 else "0%",
            "duration": f"{duration:.1f}s",
        }

    def _build_html(self, stats: Dict) -> str:
        """构建 HTML 报告内容"""
        # 使用内联样式，不依赖外部 CSS
        rows = ""
        for r in self.results:
            status_color = {
                "passed": "#52c41a",
                "failed": "#f5222d",
                "skipped": "#faad14",
                "pending": "#8c8c8c",
            }.get(r.status, "#8c8c8c")

            screenshot_html = ""
            if r.screenshot and os.path.exists(r.screenshot):
                rel_path = os.path.relpath(r.screenshot, self.output_dir)
                screenshot_html = f'<img src="{rel_path}" style="max-width:200px;max-height:150px;border-radius:4px;" onclick="window.open(this.src)">'

            logs_html = ""
            if r.logs:
                logs_html = "<details><summary>查看日志</summary><pre>" + "\n".join(r.logs) + "</pre></details>"

            rows += f"""
            <tr>
                <td>{r.name}</td>
                <td><span class="badge" style="background:{status_color}">{r.status.upper()}</span></td>
                <td>{r.duration:.1f}s</td>
                <td>{r.message or "-"}</td>
                <td>{r.timestamp}</td>
                <td>{screenshot_html}</td>
                <td>{logs_html}</td>
            </tr>
            """

        return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Airtest 测试报告</title>
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;
            background: #f0f2f5;
            color: #333;
            line-height: 1.6;
        }}
        .container {{ max-width: 1400px; margin: 0 auto; padding: 20px; }}
        .header {{
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 30px;
            border-radius: 12px;
            margin-bottom: 24px;
            box-shadow: 0 4px 12px rgba(0,0,0,0.1);
        }}
        .header h1 {{ font-size: 28px; margin-bottom: 8px; }}
        .header .subtitle {{ opacity: 0.9; font-size: 14px; }}
        .stats-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 16px;
            margin-bottom: 24px;
        }}
        .stat-card {{
            background: white;
            padding: 20px;
            border-radius: 10px;
            box-shadow: 0 2px 8px rgba(0,0,0,0.06);
            text-align: center;
            transition: transform 0.2s;
        }}
        .stat-card:hover {{ transform: translateY(-2px); }}
        .stat-card .number {{
            font-size: 36px;
            font-weight: bold;
            margin: 8px 0;
        }}
        .stat-card .label {{ color: #666; font-size: 14px; }}
        .stat-pass {{ color: #52c41a; }}
        .stat-fail {{ color: #f5222d; }}
        .stat-skip {{ color: #faad14; }}
        .stat-total {{ color: #1890ff; }}
        .table-container {{
            background: white;
            border-radius: 10px;
            padding: 24px;
            box-shadow: 0 2px 8px rgba(0,0,0,0.06);
            overflow-x: auto;
        }}
        .table-container h2 {{
            font-size: 18px;
            margin-bottom: 16px;
            padding-bottom: 12px;
            border-bottom: 2px solid #f0f0f0;
        }}
        table {{
            width: 100%;
            border-collapse: collapse;
            font-size: 14px;
        }}
        th {{
            background: #fafafa;
            padding: 12px;
            text-align: left;
            font-weight: 600;
            border-bottom: 2px solid #e8e8e8;
            position: sticky;
            top: 0;
        }}
        td {{
            padding: 12px;
            border-bottom: 1px solid #f0f0f0;
            vertical-align: top;
        }}
        tr:hover {{ background: #fafafa; }}
        .badge {{
            display: inline-block;
            padding: 4px 12px;
            border-radius: 12px;
            color: white;
            font-size: 12px;
            font-weight: 600;
        }}
        .progress-bar {{
            width: 100%;
            height: 8px;
            background: #f0f0f0;
            border-radius: 4px;
            overflow: hidden;
            margin-top: 8px;
        }}
        .progress-fill {{
            height: 100%;
            border-radius: 4px;
            background: linear-gradient(90deg, #52c41a, #73d13d);
            transition: width 0.5s ease;
        }}
        details {{ margin-top: 8px; }}
        details summary {{
            cursor: pointer;
            color: #1890ff;
            font-size: 12px;
        }}
        details pre {{
            background: #f6f8fa;
            padding: 12px;
            border-radius: 6px;
            margin-top: 8px;
            font-size: 12px;
            overflow-x: auto;
            max-height: 200px;
            overflow-y: auto;
        }}
        .footer {{
            text-align: center;
            padding: 24px;
            color: #999;
            font-size: 12px;
        }}
        @media (max-width: 768px) {{
            .stats-grid {{ grid-template-columns: repeat(2, 1fr); }}
            th, td {{ padding: 8px; font-size: 12px; }}
            .header h1 {{ font-size: 20px; }}
        }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>Airtest 自动化测试报告</h1>
            <div class="subtitle">
                生成时间: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")} |
                总耗时: {stats['duration']} |
                通过率: {stats['pass_rate']}
            </div>
            <div class="progress-bar">
                <div class="progress-fill" style="width: {stats['pass_rate']}"></div>
            </div>
        </div>

        <div class="stats-grid">
            <div class="stat-card">
                <div class="label">总用例数</div>
                <div class="number stat-total">{stats['total']}</div>
            </div>
            <div class="stat-card">
                <div class="label">通过</div>
                <div class="number stat-pass">{stats['passed']}</div>
            </div>
            <div class="stat-card">
                <div class="label">失败</div>
                <div class="number stat-fail">{stats['failed']}</div>
            </div>
            <div class="stat-card">
                <div class="label">跳过</div>
                <div class="number stat-skip">{stats['skipped']}</div>
            </div>
        </div>

        <div class="table-container">
            <h2>用例执行详情</h2>
            <table>
                <thead>
                    <tr>
                        <th>用例名称</th>
                        <th>状态</th>
                        <th>耗时</th>
                        <th>说明</th>
                        <th>时间</th>
                        <th>截图</th>
                        <th>日志</th>
                    </tr>
                </thead>
                <tbody>
                    {rows if rows else '<tr><td colspan="7" style="text-align:center;color:#999;padding:40px;">暂无数据</td></tr>'}
                </tbody>
            </table>
        </div>

        <div class="footer">
            由 Airtest 自动化测试框架生成 |
            <a href="https://airtest.netease.com" target="_blank" style="color:#667eea;">Airtest 官网</a>
        </div>
    </div>

    <script>
        // 简单的交互：点击行高亮
        document.querySelectorAll('tbody tr').forEach(row => {{
            row.addEventListener('click', function() {{
                document.querySelectorAll('tbody tr').forEach(r => r.style.background = '');
                this.style.background = '#e6f7ff';
            }});
        }});
    </script>
</body>
</html>"""
