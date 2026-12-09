"""临时诊断脚本：验证主 agent 能否把患者问题路由到 call_inquiry_agent。"""
import asyncio
import uuid

from dotenv import load_dotenv
load_dotenv()

from src.agents.supervisor_agent import get_supervisor_agent
from src.agents.worker_tools import UserContext


async def main():
    print("=== 1. 创建 supervisor agent ===")
    agent = await get_supervisor_agent()
    print("    agent 创建成功, type =", type(agent).__name__)

    user_id = "1001"
    session_id = f"routing-test-{uuid.uuid4().hex[:8]}"
    thread_id = f"{user_id}:{session_id}"
    message = "我头疼发烧两天了，体温38.5度"

    print(f"\n=== 2. 调用: {message!r} ===")
    result = await agent.ainvoke(
        {"messages": [{"role": "user", "content": message}]},
        config={"configurable": {"thread_id": thread_id}},
        context=UserContext(user_id=user_id, session_id=session_id),
    )

    print("\n=== 3. 消息轨迹 ===")
    called_tools = []
    for i, m in enumerate(result["messages"]):
        kind = type(m).__name__
        content = getattr(m, "content", "")
        if isinstance(content, str) and len(content) > 200:
            content = content[:200] + "...(截断)"
        print(f"[{i}] {kind}: {content!r}")
        for tc in getattr(m, "tool_calls", None) or []:
            name = tc.get("name") if isinstance(tc, dict) else getattr(tc, "name", None)
            args = tc.get("args") if isinstance(tc, dict) else getattr(tc, "args", None)
            called_tools.append(name)
            print(f"      └─ 工具调用: {name}  args={args}")

    print("\n=== 4. 路由判定 ===")
    print("被调用工具:", called_tools)
    if "call_inquiry_agent" in called_tools:
        print("✅ 路由正确：主 agent 已将患者问题路由到 call_inquiry_agent")
    else:
        print("❌ 未路由到 call_inquiry_agent")

    final = result["messages"][-1]
    print("\n=== 5. 最终回复 ===")
    print(getattr(final, "content", final))


if __name__ == "__main__":
    asyncio.run(main())
