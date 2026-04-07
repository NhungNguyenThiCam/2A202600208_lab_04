from agent import graph

# Test cases
test_cases = [
    "Xin chào! Tôi đang muốn đi du lịch nhưng chưa biết đi đâu.",
    "Tìm giúp tôi chuyến bay từ Hà Nội đi Đà Nẵng",
    "Tôi ở Hà Nội, muốn đi Phú Quốc 2 đêm, budget 5 triệu. Tư vấn giúp!",
    "Tôi muốn đặt khách sạn",
    "Giải giúp tôi bài tập lập trình Python về linked list"
]

for i, user_input in enumerate(test_cases, 1):
    print(f"\n{'='*60}")
    print(f"Test Case {i}: {user_input}")
    print('='*60)

    try:
        result = graph.invoke({"messages": [("human", user_input)]})
        final = result["messages"][-1]
        print(f"Response: {final.content}")
    except Exception as e:
        print(f"Error: {e}")