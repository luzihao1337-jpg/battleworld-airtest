"""
CLI 游戏测试引擎（TCP + JSON 协议）
适用于终端/MUD 类游戏、分布式游戏服务器的自动化测试
直接通过 socket 连接网关，发送指令并断言世界状态

用例格式 (YAML):
    - name: 登录并战斗
      host: 127.0.0.1
      port: 9310
      username: test_player
      password: test123
      register_if_needed: true
      steps:
        - type: login
        - type: wait
          seconds: 1
        - type: move
          dir: right
        - type: attack
        - type: wait
          seconds: 1
      assertions:
        - type: state_path
          path: self.alive
          expected: true
        - type: state_path
          path: self.hp
          expected_above: 0
        - type: event_contains
          text: "攻击"
"""

import json
import socket
import time
import yaml
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class CLIGameResult:
    """单个游戏测试用例结果"""
    name: str
    status: str = "pending"  # passed / failed / skipped / error
    duration: float = 0.0
    host: str = ""
    port: int = 9310
    username: str = ""
    steps_executed: int = 0
    total_steps: int = 0
    message: str = ""
    final_state: Dict = field(default_factory=dict)
    events_captured: List[str] = field(default_factory=list)
    failed_assertions: List[str] = field(default_factory=list)


class GameConnection:
    """封装 TCP + JSON 游戏协议连接"""

    def __init__(self, host: str, port: int, timeout: int = 10):
        self.host = host
        self.port = port
        self.timeout = timeout
        self.sock: Optional[socket.socket] = None
        self.recv_buf = ""
        self.last_state: Optional[Dict] = None
        self.all_events: List[str] = []

    def connect(self) -> bool:
        try:
            self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.sock.settimeout(self.timeout)
            self.sock.connect((self.host, self.port))
            return True
        except Exception as e:
            self.last_state = {"error": f"连接失败: {e}"}
            return False

    def close(self):
        if self.sock:
            try:
                self.sock.close()
            except Exception:
                pass
            self.sock = None

    def send(self, msg: Dict) -> bool:
        if not self.sock:
            return False
        try:
            data = json.dumps(msg, ensure_ascii=False) + "\n"
            self.sock.sendall(data.encode("utf-8"))
            return True
        except Exception as e:
            self.last_state = {"error": f"发送失败: {e}"}
            return False

    def receive(self, timeout: float = 5.0) -> Optional[Dict]:
        """读取一行 JSON 响应"""
        if not self.sock:
            return None
        self.sock.settimeout(timeout)
        start = time.time()
        while "\n" not in self.recv_buf:
            if time.time() - start > timeout:
                return None
            try:
                chunk = self.sock.recv(4096)
                if not chunk:
                    return None
                self.recv_buf += chunk.decode("utf-8", errors="replace")
            except socket.timeout:
                return None
            except Exception as e:
                return {"error": f"接收异常: {e}"}

        line, self.recv_buf = self.recv_buf.split("\n", 1)
        line = line.strip()
        if not line:
            return None
        try:
            obj = json.loads(line)
            if isinstance(obj, dict):
                if obj.get("type") in ("auth", "state") and "state" in obj:
                    state = obj["state"]
                    if isinstance(state, dict):
                        self.last_state = state
                        if "events" in state and isinstance(state["events"], list):
                            # 只追加新事件（简单去重：基于最后 N 条）
                            for ev in state["events"]:
                                if ev not in self.all_events:
                                    self.all_events.append(ev)
                return obj
            return {"raw": obj}
        except json.JSONDecodeError:
            return {"raw_text": line}

    def drain_states(self, duration: float = 1.0) -> List[Dict]:
        """持续接收状态更新，持续指定秒数"""
        states = []
        deadline = time.time() + duration
        while time.time() < deadline:
            remaining = deadline - time.time()
            if remaining <= 0:
                break
            msg = self.receive(timeout=min(remaining, 0.5))
            if msg is None:
                continue
            states.append(msg)
        return states


class CLIGameTester:
    """
    CLI 游戏测试执行器
    直接对接基于 TCP + JSON 的实时游戏服务器
    """

    def __init__(self):
        self.results: List[CLIGameResult] = []

    def load_cases(self, path: str) -> List[Dict]:
        with open(path, "r", encoding="utf-8") as f:
            return yaml.safe_load(f) or []

    def run_file(self, path: str) -> List[CLIGameResult]:
        cases = self.load_cases(path)
        self.results = []
        for case in cases:
            self.run_case(case)
        return self.results

    def run_case(self, case: Dict) -> CLIGameResult:
        name = case.get("name", "未命名游戏用例")
        host = case.get("host", "127.0.0.1")
        port = case.get("port", 9310)
        username = case.get("username", "test_user")
        password = case.get("password", "test_pass")
        register_if_needed = case.get("register_if_needed", False)
        steps = case.get("steps", [])
        assertions = case.get("assertions", [])

        result = CLIGameResult(
            name=name,
            host=host,
            port=port,
            username=username,
            total_steps=len(steps),
        )

        start_time = time.time()
        conn = GameConnection(host, port)

        if not conn.connect():
            result.status = "error"
            result.message = f"无法连接到游戏网关 {host}:{port}，请确认服务器已启动"
            result.duration = round(time.time() - start_time, 3)
            self.results.append(result)
            return result

        try:
            # Step 1: 登录（或注册+登录）
            login_ok = self._do_login(conn, username, password, register_if_needed)
            if not login_ok:
                result.status = "failed"
                result.message = f"登录失败: {conn.last_state.get('error', '未知错误')}"
                result.duration = round(time.time() - start_time, 3)
                self.results.append(result)
                return result

            # Step 2: 执行 steps
            for step in steps:
                ok, msg = self._execute_step(conn, step)
                result.steps_executed += 1
                if not ok:
                    result.status = "failed"
                    result.message = f"步骤失败: {msg}"
                    break

            # Step 3: 收集最终状态
            if conn.last_state:
                result.final_state = conn.last_state
                result.events_captured = conn.all_events[-20:]  # 最近 20 条

            # Step 4: 断言
            if result.status != "failed":
                failed = []
                for a in assertions:
                    ok, msg = self._check_assertion(conn, a)
                    if not ok:
                        failed.append(msg)
                result.failed_assertions = failed
                if failed:
                    result.status = "failed"
                    result.message = "; ".join(failed)
                else:
                    result.status = "passed"
                    result.message = f"执行 {result.steps_executed} 步，断言全部通过"

        except Exception as e:
            result.status = "error"
            result.message = f"执行异常: {e}"
        finally:
            conn.close()
            result.duration = round(time.time() - start_time, 3)

        self.results.append(result)
        return result

    def _do_login(self, conn: GameConnection, username: str, password: str, register_if_needed: bool) -> bool:
        """尝试登录，失败则尝试注册再登录"""
        conn.send({"type": "login", "username": username, "password": password})
        reply = conn.receive(timeout=3.0)
        if reply and reply.get("ok"):
            return True

        if register_if_needed:
            conn.send({"type": "register", "username": username, "password": password, "confirm": password})
            reply = conn.receive(timeout=3.0)
            if reply and reply.get("ok"):
                # 注册成功后再次登录
                conn.send({"type": "login", "username": username, "password": password})
                reply = conn.receive(timeout=3.0)
                return bool(reply and reply.get("ok"))

        return False

    def _execute_step(self, conn: GameConnection, step: Dict) -> (bool, str):
        """执行单步操作"""
        step_type = step.get("type", "")

        if step_type == "login":
            # 已在 _do_login 处理，这里跳过或重新登录
            return True, "ok"

        if step_type == "wait":
            seconds = step.get("seconds", 1)
            conn.drain_states(duration=seconds)
            return True, f"等待 {seconds}s"

        if step_type == "move":
            direction = step.get("dir", "right")
            conn.send({"type": "move", "dir": direction})
            conn.drain_states(duration=0.5)
            return True, f"移动 {direction}"

        if step_type == "attack":
            conn.send({"type": "attack"})
            conn.drain_states(duration=0.5)
            return True, "攻击"

        if step_type == "boss_attack":
            conn.send({"type": "boss_attack"})
            conn.drain_states(duration=0.5)
            return True, "挑战首领"

        if step_type == "heal":
            conn.send({"type": "heal"})
            conn.drain_states(duration=0.5)
            return True, "治疗"

        if step_type == "shop":
            item = step.get("item", "potion")
            conn.send({"type": "shop", "item": item})
            conn.drain_states(duration=0.5)
            return True, f"购买 {item}"

        if step_type == "switch_map":
            map_id = step.get("map_id", "green")
            conn.send({"type": "switch_map", "map_id": map_id})
            conn.drain_states(duration=1.0)
            return True, f"切换地图 {map_id}"

        if step_type == "logout":
            conn.send({"type": "logout"})
            return True, "退出"

        if step_type == "raw":
            # 发送原始 JSON
            raw = {k: v for k, v in step.items() if k != "type"}
            conn.send(raw)
            conn.drain_states(duration=0.5)
            return True, "原始指令"

        return False, f"未知步骤类型: {step_type}"

    def _check_assertion(self, conn: GameConnection, a: Dict) -> (bool, str):
        """检查断言"""
        a_type = a.get("type", "")
        state = conn.last_state or {}

        if a_type == "state_path":
            path = a.get("path", "")
            keys = path.split(".")
            val = state
            for k in keys:
                if isinstance(val, dict):
                    val = val.get(k)
                else:
                    val = None
                    break

            if "expected" in a:
                expected = a["expected"]
                # 布尔值兼容
                if expected is True and val is True:
                    return True, ""
                if expected is False and val is False:
                    return True, ""
                if val == expected:
                    return True, ""
                return False, f"{path} 期望 {expected}，实际 {val}"

            if "expected_above" in a:
                try:
                    if float(val) > float(a["expected_above"]):
                        return True, ""
                    return False, f"{path} 期望大于 {a['expected_above']}，实际 {val}"
                except (TypeError, ValueError):
                    return False, f"{path} 无法比较: {val}"

            if "expected_below" in a:
                try:
                    if float(val) < float(a["expected_below"]):
                        return True, ""
                    return False, f"{path} 期望小于 {a['expected_below']}，实际 {val}"
                except (TypeError, ValueError):
                    return False, f"{path} 无法比较: {val}"

            if a.get("expected_is_not_null"):
                if val is None or val == "":
                    return False, f"{path} 值为空"
                return True, ""

            return True, ""

        if a_type == "event_contains":
            text = a.get("text", "")
            for ev in conn.all_events:
                if text in ev:
                    return True, ""
            return False, f"事件列表中未找到包含 '{text}' 的条目"

        if a_type == "hp_above":
            hp = state.get("self", {}).get("hp", 0)
            threshold = a.get("threshold", 0)
            if hp > threshold:
                return True, ""
            return False, f"HP 期望大于 {threshold}，实际 {hp}"

        if a_type == "hp_below":
            hp = state.get("self", {}).get("hp", 0)
            threshold = a.get("threshold", 9999)
            if hp < threshold:
                return True, ""
            return False, f"HP 期望小于 {threshold}，实际 {hp}"

        if a_type == "alive":
            alive = state.get("self", {}).get("alive", False)
            expected = a.get("expected", True)
            if alive == expected:
                return True, ""
            return False, f"存活状态期望 {expected}，实际 {alive}"

        return True, ""

    def generate_report_data(self) -> Dict:
        """生成前端报告所需数据"""
        total = len(self.results)
        passed = sum(1 for r in self.results if r.status == "passed")
        failed = sum(1 for r in self.results if r.status == "failed")
        error = sum(1 for r in self.results if r.status == "error")
        duration = sum(r.duration for r in self.results)

        rows = []
        for r in self.results:
            rows.append({
                "name": r.name,
                "status": r.status,
                "host": f"{r.host}:{r.port}",
                "username": r.username,
                "duration": r.duration,
                "steps": f"{r.steps_executed}/{r.total_steps}",
                "message": r.message,
                "events": r.events_captured,
                "final_state": r.final_state,
            })

        return {
            "type": "cli_game",
            "total": total,
            "passed": passed,
            "failed": failed,
            "error": error,
            "pass_rate": f"{(passed / total * 100):.1f}%" if total else "0%",
            "duration": round(duration, 2),
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "rows": rows,
        }
