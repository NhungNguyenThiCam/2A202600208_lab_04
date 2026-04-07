from langchain_core.tools import tool
import logging
import ast
import operator

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# =============================================================
# MOCK DATA — Dữ liệu giả lập hệ thống du lịch
# Lưu ý: Giá cả có logic (VD: cuối tuần đắt hơn, hạng cao hơn đắt hơn)
# =============================================================

FLIGHTS_DB = {
    ("Hà Nội", "Đà Nẵng"): [
        {"airline": "Vietnam Airlines", "departure": "06:00", "arrival": "07:20", "price": 1_450_000, "class": "economy"},
        {"airline": "Vietnam Airlines", "departure": "14:00", "arrival": "15:20", "price": 2_800_000, "class": "business"},
        {"airline": "VietJet Air",      "departure": "08:30", "arrival": "09:50", "price": 890_000,   "class": "economy"},
        {"airline": "Bamboo Airways",   "departure": "11:00", "arrival": "12:20", "price": 1_200_000, "class": "economy"},
    ],
    ("Hà Nội", "Phú Quốc"): [
        {"airline": "Vietnam Airlines", "departure": "07:00", "arrival": "09:15", "price": 2_100_000, "class": "economy"},
        {"airline": "VietJet Air",      "departure": "10:00", "arrival": "12:15", "price": 1_350_000, "class": "economy"},
        {"airline": "VietJet Air",      "departure": "16:00", "arrival": "18:15", "price": 1_100_000, "class": "economy"},
    ],
    ("Hà Nội", "Hồ Chí Minh"): [
        {"airline": "Vietnam Airlines", "departure": "06:00", "arrival": "08:10", "price": 1_600_000, "class": "economy"},
        {"airline": "VietJet Air",      "departure": "07:30", "arrival": "09:40", "price": 950_000,   "class": "economy"},
        {"airline": "Bamboo Airways",   "departure": "12:00", "arrival": "14:10", "price": 1_300_000, "class": "economy"},
        {"airline": "Vietnam Airlines", "departure": "18:00", "arrival": "20:10", "price": 3_200_000, "class": "business"},
    ],
    ("Hồ Chí Minh", "Đà Nẵng"): [
        {"airline": "Vietnam Airlines", "departure": "09:00", "arrival": "10:20", "price": 1_300_000, "class": "economy"},
        {"airline": "VietJet Air",      "departure": "13:00", "arrival": "14:20", "price": 780_000,   "class": "economy"},
    ],
    ("Hồ Chí Minh", "Phú Quốc"): [
        {"airline": "Vietnam Airlines", "departure": "08:00", "arrival": "09:00", "price": 1_100_000, "class": "economy"},
        {"airline": "VietJet Air",      "departure": "15:00", "arrival": "16:00", "price": 650_000,   "class": "economy"},
    ],
}

HOTELS_DB = {
    "Đà Nẵng": [
        {"name": "Mường Thanh Luxury",   "stars": 5, "price_per_night": 1_800_000, "area": "Mỹ Khê",    "rating": 4.5},
        {"name": "Sala Danang Beach",    "stars": 4, "price_per_night": 1_200_000, "area": "Mỹ Khê",    "rating": 4.3},
        {"name": "Fivitel Danang",       "stars": 3, "price_per_night": 650_000,   "area": "Sơn Trà",   "rating": 4.1},
        {"name": "Memory Hostel",        "stars": 2, "price_per_night": 250_000,   "area": "Hải Châu",  "rating": 4.6},
        {"name": "Christina's Homestay", "stars": 2, "price_per_night": 350_000,   "area": "An Thượng", "rating": 4.7},
    ],
    "Phú Quốc": [
        {"name": "Vinpearl Resort",   "stars": 5, "price_per_night": 3_500_000, "area": "Bãi Dài",    "rating": 4.4},
        {"name": "Sol by Meliá",      "stars": 4, "price_per_night": 1_500_000, "area": "Bãi Trường", "rating": 4.2},
        {"name": "Lahana Resort",     "stars": 3, "price_per_night": 800_000,   "area": "Dương Đông", "rating": 4.0},
        {"name": "9Station Hostel",   "stars": 2, "price_per_night": 200_000,   "area": "Dương Đông", "rating": 4.5},
    ],
    "Hồ Chí Minh": [
        {"name": "Rex Hotel",          "stars": 5, "price_per_night": 2_800_000, "area": "Quận 1", "rating": 4.3},
        {"name": "Liberty Central",    "stars": 4, "price_per_night": 1_400_000, "area": "Quận 1", "rating": 4.1},
        {"name": "Cochin Zen Hotel",   "stars": 3, "price_per_night": 550_000,   "area": "Quận 3", "rating": 4.4},
        {"name": "The Common Room",    "stars": 2, "price_per_night": 180_000,   "area": "Quận 1", "rating": 4.6},
    ],
}


@tool
def search_flights(origin: str, destination: str) -> str:
    """
    Tìm kiếm các chuyến bay giữa hai thành phố.
    Tham số:
    - origin: thành phố khởi hành (VD: 'Hà Nội', 'Hồ Chí Minh')
    - destination: thành phố đến (VD: 'Đà Nẵng', 'Phú Quốc')
    Trả về danh sách chuyến bay với hãng, giờ bay, giá vé.
    Nếu không tìm thấy tuyến bay, trả về thông báo không có chuyến.
    """
    logger.info(f"Searching flights from {origin} to {destination}")
    try:
        # Tra cứu chiều đi
        flights = FLIGHTS_DB.get((origin, destination))

        # Nếu không có, thử chiều ngược lại
        if not flights:
            flights = FLIGHTS_DB.get((destination, origin))
            if flights:
                # Đổi chiều để thông báo đúng
                origin, destination = destination, origin

        if not flights:
            return f"Không tìm thấy chuyến bay từ {origin} đến {destination}."

        result = f"✈️ Chuyến bay từ {origin} → {destination}:\n"
        result += "-" * 50 + "\n"
        for i, f in enumerate(flights, 1):
            price_fmt = f"{f['price']:,}".replace(",", ".")
            result += (
                f"{i}. {f['airline']} | {f['departure']} → {f['arrival']} | "
                f"Hạng: {f['class']} | Giá: {price_fmt}đ\n"
            )
        logger.info(f"Found {len(flights)} flights from {origin} to {destination}")
        return result
    except Exception as e:
        logger.error(f"Error in search_flights: {e}")
        return f"Lỗi khi tìm chuyến bay: {str(e)}"


@tool
def search_hotels(city: str, max_price_per_night: int = 99_999_999) -> str:
    """
    Tìm kiếm khách sạn tại một thành phố, có thể lọc theo giá tối đa mỗi đêm.
    Tham số:
    - city: tên thành phố (VD: 'Đà Nẵng', 'Phú Quốc', 'Hồ Chí Minh')
    - max_price_per_night: giá tối đa mỗi đêm (VNĐ), mặc định không giới hạn
    Trả về danh sách khách sạn phù hợp với tên, số sao, giá, khu vực, rating.
    """
    logger.info(f"Searching hotels in {city} with max price {max_price_per_night}")
    try:
        hotels = HOTELS_DB.get(city)
        if not hotels:
            return f"Không tìm thấy dữ liệu khách sạn tại {city}."

        # Lọc theo giá tối đa
        filtered = [h for h in hotels if h["price_per_night"] <= max_price_per_night]

        if not filtered:
            max_fmt = f"{max_price_per_night:,}".replace(",", ".")
            return (
                f"Không tìm thấy khách sạn tại {city} với giá dưới {max_fmt}đ/đêm. "
                f"Hãy thử tăng ngân sách."
            )

        # Sắp xếp theo rating giảm dần
        filtered.sort(key=lambda h: h["rating"], reverse=True)

        max_fmt = f"{max_price_per_night:,}".replace(",", ".")
        result = f"🏨 Khách sạn tại {city} (giá ≤ {max_fmt}đ/đêm):\n"
        result += "-" * 50 + "\n"
        for i, h in enumerate(filtered, 1):
            price_fmt = f"{h['price_per_night']:,}".replace(",", ".")
            stars = "⭐" * h["stars"]
            result += (
                f"{i}. {h['name']} {stars}\n"
                f"   Khu vực: {h['area']} | Giá: {price_fmt}đ/đêm | Rating: {h['rating']}/5\n"
            )
        logger.info(f"Found {len(filtered)} hotels in {city}")
        return result
    except Exception as e:
        logger.error(f"Error in search_hotels: {e}")
        return f"Lỗi khi tìm khách sạn: {str(e)}"

@tool
def calculate_budget(total_budget: int, expenses: str) -> str:
    """
    Tính toán ngân sách còn lại sau khi trừ các khoản chi phí.
    Tham số:
    - total_budget: tổng ngân sách ban đầu (VNĐ)
    - expenses: chuỗi mô tả các khoản chi, mỗi khoản cách nhau bởi dấu phẩy,
      định dạng 'tên_khoản:biểu_thức_số' (VD: 'vé_máy_bay:890000,khách_sạn:650000*2').
      Hỗ trợ phép tính +, -, *.
    Trả về bảng chi tiết các khoản chi và số tiền còn lại.
    Nếu vượt ngân sách, cảnh báo rõ ràng số tiền thiếu.
    """
    def safe_eval_expr(expr: str) -> int:
        allowed_ops = {
            ast.Add: operator.add,
            ast.Sub: operator.sub,
            ast.Mult: operator.mul,
            ast.Div: operator.floordiv,
            ast.FloorDiv: operator.floordiv,
            ast.USub: operator.neg,
            ast.UAdd: operator.pos,
        }

        def _eval(node):
            if isinstance(node, ast.Expression):
                return _eval(node.body)
            if isinstance(node, ast.Constant):
                if isinstance(node.value, int):
                    return node.value
                raise ValueError("Chỉ cho phép số nguyên trong biểu thức.")
            if isinstance(node, ast.BinOp):
                op = type(node.op)
                if op not in allowed_ops:
                    raise ValueError(f"Phép toán không hợp lệ: {op.__name__}")
                left = _eval(node.left)
                right = _eval(node.right)
                return allowed_ops[op](left, right)
            if isinstance(node, ast.UnaryOp):
                op = type(node.op)
                if op not in allowed_ops:
                    raise ValueError(f"Phép toán không hợp lệ: {op.__name__}")
                operand = _eval(node.operand)
                return allowed_ops[op](operand)
            raise ValueError("Biểu thức không hợp lệ.")

        node = ast.parse(expr, mode="eval")
        return _eval(node)

    logger.info(f"Calculating budget: total {total_budget}, expenses {expenses}")
    try:
        # Parse chuỗi expenses thành dict
        expense_dict = {}
        if expenses.strip():
            for item in expenses.split(","):
                item = item.strip()
                if ":" not in item:
                    return f"Lỗi định dạng: '{item}' không đúng dạng 'tên:biểu_thức'."
                parts = item.split(":", 1)
                name = parts[0].strip().replace("_", " ")
                expr = parts[1].strip()
                try:
                    amount = safe_eval_expr(expr)
                except Exception:
                    return f"Lỗi: '{expr}' không phải biểu thức số hợp lệ."
                expense_dict[name] = expense_dict.get(name, 0) + amount

        # Tính tổng chi phí
        total_expense = sum(expense_dict.values())
        remaining = total_budget - total_expense

        # Format số tiền
        def fmt(n: int) -> str:
            return f"{n:,}".replace(",", ".")

        result = "💰 Bảng chi phí:\n"
        result += "-" * 40 + "\n"
        for name, amount in expense_dict.items():
            result += f"  - {name.capitalize()}: {fmt(amount)}đ\n"
        result += "-" * 40 + "\n"
        result += f"  Tổng chi:  {fmt(total_expense)}đ\n"
        result += f"  Ngân sách: {fmt(total_budget)}đ\n"
        result += "-" * 40 + "\n"

        if remaining >= 0:
            result += f"  ✅ Còn lại:  {fmt(remaining)}đ\n"
        else:
            result += f"  ❌ Vượt ngân sách {fmt(abs(remaining))}đ! Cần điều chỉnh.\n"

        logger.info(f"Budget calculation completed: remaining {remaining}")
        return result
    except Exception as e:
        logger.error(f"Error in calculate_budget: {e}")
        return f"Lỗi khi tính ngân sách: {str(e)}"
