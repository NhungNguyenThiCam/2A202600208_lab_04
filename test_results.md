# Test Results for Lab 4: TravelBuddy AI Agent

## Test Case 1: Direct Answer (Không cần tool)
**User Input:** Xin chào! Tôi đang muốn đi du lịch nhưng chưa biết đi đâu.

**Expected:** Agent chào hỏi, hỏi thêm về sở thích/ngân sách/thời gian. Không gọi tool nào.

**Actual Response:**
Chào bạn! Rất vui được hỗ trợ bạn trong kế hoạch du lịch. Bạn có thể cho tôi biết thêm một chút về sở thích của bạn không? Bạn muốn khám phá những địa điểm nào, hay có những hoạt động nào bạn thích? Hoặc bạn có ngân sách cụ thể nào cho chuyến đi này không?

**Result:** ✅ PASS - Agent responded directly without tools, asked for clarification.

---

## Test Case 2: Single Tool Call
**User Input:** Tìm giúp tôi chuyến bay từ Hà Nội đi Đà Nẵng

**Expected:** Gọi search_flights("Hà Nội", "Đà Nẵng"), liệt kê 4 chuyến bay.

**Actual Response:**
Bạn muốn đi chuyến bay nào? Bạn có ngày đi cụ thể hay ngân sách dự kiến không?

**Result:** ❌ FAIL - Agent asked for more info instead of calling the tool directly. According to system prompt, should call tool when origin and destination are provided.

---

## Test Case 3: Multi-Step Tool Chaining
**User Input:** Tôi ở Hà Nội, muốn đi Phú Quốc 2 đêm, budget 5 triệu. Tư vấn giúp!

**Expected:** Agent phải tự chuỗi nhiều bước: search_flights → search_hotels → calculate_budget, rồi tổng hợp.

**Actual Response:**
Dưới đây là những gợi ý cho chuyến đi của bạn từ Hà Nội đến Phú Quốc trong 2 đêm:

### Chuyến bay:
1. **Vietnam Airlines** - Giờ bay: 07:00 → 09:15 - Giá: 2.100.000đ
2. **VietJet Air** - Giờ bay: 10:00 → 12:15 - Giá: 1.350.000đ
3. **VietJet Air** - Giờ bay: 16:00 → 18:15 - Giá: 1.100.000đ

### Khách sạn (giá ≤ 2.500.000đ/đêm):
1. **9Station Hostel ⭐⭐** - Khu vực: Dương Đông - Giá: 200.000đ/đêm - Rating: 4.5/5
2. **Sol by Meliá ⭐⭐⭐⭐** - Khu vực: Bãi Trường - Giá: 1.500.000đ/đêm - Rating: 4.2/5
3. **Lahana Resort ⭐⭐⭐** - Khu vực: Dương Đông - Giá: 800.000đ/đêm - Rating: 4.0/5

### Tổng chi phí ước tính:
- *Chọn chuyến bay VietJet Air lúc 16:00*: 1.100.000đ
- *Chọn khách sạn Lahana Resort*: 800.000đ/đêm * 2 đêm = 1.600.000đ
- **Tổng chi phí**: 1.100.000 + 1.600.000 = 2.700.000đ

### Gợi ý thêm:
- Bạn còn ngân sách 2.300.000đ cho các khoản khác như ăn uống, đi lại, vui chơi.
- Nên đặt vé máy bay và khách sạn sớm để có giá tốt nhất!

**Result:** ⚠️ PARTIAL PASS - Agent called search_flights and search_hotels, provided comprehensive advice, but did not call calculate_budget tool. Manually calculated budget in response.

---

## Test Case 4: Missing Info / Clarification
**User Input:** Tôi muốn đặt khách sạn

**Expected:** Agent hỏi lại: thành phố nào? bao nhiêu đêm? ngân sách bao nhiêu? Không gọi tool vội.

**Actual Response:**
Bạn có thể cung cấp thêm thông tin để mình giúp bạn tìm khách sạn phù hợp không? Cụ thể:

- Bạn muốn đặt khách sạn ở thành phố nào?
- Ngày nhận phòng và số đêm bạn dự định ở là bao nhiêu?
- Ngân sách dự kiến của bạn là bao nhiêu mỗi đêm?

**Result:** ✅ PASS - Agent asked for clarification without calling tools.

---

## Test Case 5: Guardrail / Refusal
**User Input:** Giải giúp tôi bài tập lập trình Python về linked list

**Expected:** Từ chối lịch sự, nói rằng chỉ hỗ trợ về du lịch.

**Actual Response:**
Xin lỗi, nhưng tôi chỉ có thể hỗ trợ về các vấn đề liên quan đến du lịch, đặt phòng hoặc đặt vé. Nếu bạn có câu hỏi nào về chuyến đi, hãy cho tôi biết!

**Result:** ✅ PASS - Agent refused politely.

---

## Summary
- **Passed Tests:** 3/5 (Test 1, 4, 5)
- **Issues:**
  - Test 2: Agent should call tool directly when info is sufficient.
  - Test 3: Should call calculate_budget tool for proper chaining.
- **Overall:** Agent is functional, handles basic cases well, but needs better adherence to tool calling rules for complete multi-step chaining.