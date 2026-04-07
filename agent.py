from typing import Annotated
from typing_extensions import TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode, tools_condition
from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, AIMessage, ToolMessage, HumanMessage
from tools import search_flights, search_hotels, calculate_budget
from dotenv import load_dotenv
import os
import time
import json

load_dotenv()

# ─────────────────────────────────────────────
# LOGGER — hiển thị quá trình suy nghĩ của agent
# ─────────────────────────────────────────────
class AgentLogger:
    def __init__(self):
        self.step = 0
        self.turn = 0

    def new_turn(self, user_input: str):
        self.turn += 1
        self.step = 0
        print("\n" + "─" * 60)
        print(f"📥 [Turn {self.turn}] User: {user_input}")
        print("─" * 60)

    def thinking(self):
        self.step += 1
        print(f"\n🧠 [Bước {self.step}] Agent đang suy nghĩ...")

    def direct_reply(self, content):
        if isinstance(content, list):
            content = "\n".join(
                part["text"] for part in content
                if isinstance(part, dict) and part.get("type") == "text"
            )
        preview = content[:120] + "..." if len(content) > 120 else content
        print(f"   └─ 💬 Quyết định: Trả lời trực tiếp (không cần tool)")
        print(f"   └─ Nội dung: \"{preview}\"")

    def tool_call(self, tool_name: str, args: dict):
        self.step += 1
        args_str = json.dumps(args, ensure_ascii=False)
        print(f"\n🔧 [Bước {self.step}] Gọi tool: {tool_name}")
        print(f"   └─ Tham số: {args_str}")

    def tool_result(self, tool_name: str, result: str, elapsed: float):
        lines = result.strip().split("\n")
        preview = "\n      ".join(lines[:6])
        if len(lines) > 6:
            preview += f"\n      ... (+{len(lines)-6} dòng)"
        print(f"   └─ ✅ Kết quả từ {tool_name} ({elapsed:.2f}s):")
        print(f"      {preview}")

    def summary(self, messages: list):
        tool_calls_total = sum(
            1 for m in messages
            if isinstance(m, AIMessage) and m.tool_calls
        )
        tools_used = []
        for m in messages:
            if isinstance(m, ToolMessage):
                tools_used.append(m.name)

        print(f"\n📊 Tóm tắt lượt này:")
        print(f"   • Số lần LLM suy nghĩ : {self.step}")
        print(f"   • Số lần gọi tool     : {len(tools_used)}")
        if tools_used:
            print(f"   • Tools đã dùng       : {', '.join(tools_used)}")
        print("─" * 60)

logger = AgentLogger()

# ─────────────────────────────────────────────
# 1. Đọc System Prompt
# ─────────────────────────────────────────────
with open("system_prompt.txt", "r", encoding="utf-8") as f:
    SYSTEM_PROMPT = f.read()

# ─────────────────────────────────────────────
# 2. Khai báo State
# ─────────────────────────────────────────────
class AgentState(TypedDict):
    messages: Annotated[list, add_messages]

# ─────────────────────────────────────────────
# 3. Khởi tạo LLM (Gemini) và Tools
# ─────────────────────────────────────────────
tools_list = [search_flights, search_hotels, calculate_budget]

llm = ChatOpenAI(model="gpt-4o-mini")
llm_with_tools = llm.bind_tools(tools_list)

# ─────────────────────────────────────────────
# 4. Agent Node — có logging chi tiết
# ─────────────────────────────────────────────
def agent_node(state: AgentState):
    messages = state["messages"]

    # Thêm SystemMessage nếu chưa có
    if not isinstance(messages[0], SystemMessage):
        messages = [SystemMessage(content=SYSTEM_PROMPT)] + messages

    # Chặn các yêu cầu ngoài du lịch như trang phục
    last_message = messages[-1]
    if isinstance(last_message, HumanMessage):
        text = last_message.content.lower()
        if any(keyword in text for keyword in ["váy", "quần áo", "mặc gì", "mang gì", "trang phục", "dress", "skirt"]):
            return {"messages": [AIMessage(content="TravelBuddy chỉ hỗ trợ thông tin du lịch: vé, khách sạn, hành trình và ngân sách. Mình không tư vấn trang phục.")]} 

    logger.thinking()

    response = llm_with_tools.invoke(messages)

    if response.tool_calls:
        for tc in response.tool_calls:
            logger.tool_call(tc["name"], tc["args"])
    else:
        logger.direct_reply(response.content)

    return {"messages": [response]}

# ─────────────────────────────────────────────
# 5. Tool Node có logging thời gian thực thi
# ─────────────────────────────────────────────
_original_tool_node = ToolNode(tools_list)

def logged_tool_node(state: AgentState):
    last_ai = state["messages"][-1]

    # Ghi lại thời gian chạy từng tool
    start = time.time()
    result = _original_tool_node.invoke(state)
    elapsed = time.time() - start

    # Log kết quả từng tool
    for msg in result["messages"]:
        if isinstance(msg, ToolMessage):
            logger.tool_result(msg.name, msg.content, elapsed)

    return result

# ─────────────────────────────────────────────
# 6. Xây dựng Graph
# ─────────────────────────────────────────────
builder = StateGraph(AgentState)
builder.add_node("agent", agent_node)
builder.add_node("tools", logged_tool_node)

builder.add_edge(START, "agent")
builder.add_conditional_edges("agent", tools_condition)
builder.add_edge("tools", "agent")

graph = builder.compile()

# ─────────────────────────────────────────────
# 7. Chat loop
# ─────────────────────────────────────────────
if __name__ == "__main__":
    print("=" * 60)
    print("  TravelBuddy — Trợ lý Du lịch Thông minh")
    print("  Gõ 'quit' để thoát")
    print("=" * 60)

    conversation_messages = [SystemMessage(content=SYSTEM_PROMPT)]

    while True:
        user_input = input("\nBạn: ").strip()
        if not user_input:
            continue
        if user_input.lower() in ("quit", "exit", "q"):
            print("Tạm biệt! Chúc bạn có chuyến đi vui vẻ 🌟")
            break

        logger.new_turn(user_input)
        conversation_messages.append(HumanMessage(content=user_input))

        result = graph.invoke({"messages": conversation_messages})
        conversation_messages.extend(result["messages"])

        logger.summary(result["messages"])

        final = result["messages"][-1]
        content = final.content
        if isinstance(content, list):
            content = "\n".join(
                part["text"] for part in content
                if isinstance(part, dict) and part.get("type") == "text"
            )
        print(f"\n🤖 TravelBuddy:\n{content}")
