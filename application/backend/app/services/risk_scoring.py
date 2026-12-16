"""Chấm điểm các tín hiệu do Backend xác định. Không thay đổi tài khoản."""
from dataclasses import dataclass


# Trọng số demo giữ nguyên từ bot_detection và event_service.
BOT_POINTS = {
    "high_request_rate": 40,
    "repeated_course": 30,
    "regular_interval": 30,
    "burst_limit": 30,
}
GATEWAY_POINTS = {"allowed": 0, "detected": 50, "blocked": 80}
RULE_BONUS = {"sqli": 10, "xss": 10, "bot": 10}


@dataclass
class RiskResult:
    score: int
    severity: str
    reasons: list[dict]
    recommendation: str


def severity_for(score: int) -> str:
    if score >= 70:
        return "high"
    if score >= 40:
        return "medium"
    return "low"


def _calculate(reasons: list[dict], advice: str) -> RiskResult:
    # Giữ điểm gốc trong từng lý do để Admin kiểm tra được cách tính.
    score = min(100, sum(reason["points"] for reason in reasons))
    return RiskResult(score, severity_for(score), reasons, advice)


def score_registration(signals: list[dict]) -> RiskResult:
    """Chỉ tính một lần cho mỗi luật trong cùng một lần đánh giá."""
    unique = {}
    for signal in signals:
        rule = signal["rule"]
        unique[rule] = dict(rule=rule, points=BOT_POINTS[rule], detail=signal["detail"])
    return _calculate(list(unique.values()),
                      "Đối chiếu lịch sử đăng ký trước khi xử lý tài khoản.")


def score_gateway(action: str, kind: str) -> RiskResult:
    """Chấm điểm log đã xảy ra, không tự chặn lại yêu cầu tại Backend."""
    reasons = [dict(rule=action, points=GATEWAY_POINTS[action], detail="Hành động Gateway")]
    if kind in RULE_BONUS:
        reasons.append(dict(rule=kind, points=RULE_BONUS[kind], detail="Phân loại từ rule_id"))
    if kind == "rate_limit":
        advice = "Kiểm tra nguồn trả 429 và khả năng nhiều sinh viên dùng chung IP."
    elif kind in ("sqli", "xss"):
        advice = "Đối chiếu mã luật và request_id với Audit Log để kiểm tra cảnh báo nhầm."
    elif kind == "bot":
        advice = "Đối chiếu với lịch sử đăng ký. Không khóa tài khoản chỉ dựa trên IP."
    elif action == "allowed":
        advice = "Theo dõi nếu có thêm tín hiệu bất thường."
    else:
        advice = "Đối chiếu với log Gateway để xác định nguyên nhân."
    return _calculate(reasons, advice)
