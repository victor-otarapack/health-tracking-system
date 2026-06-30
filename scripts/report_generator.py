#!/usr/bin/env python3
"""
健康减脂周报/月报生成器

用法:
    python3 report_generator.py --mode weekly
    python3 report_generator.py --mode monthly
    python3 report_generator.py --mode weekly --data /path/to/data.json
"""

import argparse
import json
import os
import sys
from collections import defaultdict
from datetime import datetime, timedelta
from typing import Any


DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
DEFAULT_DATA_FILE = os.path.join(DATA_DIR, "daily_log.json")
REPORTS_DIR = os.path.join(DATA_DIR, "reports")


def load_data(filepath: str) -> dict:
    """加载 JSON 数据文件"""
    if not os.path.exists(filepath):
        print(f"错误: 数据文件不存在: {filepath}", file=sys.stderr)
        sys.exit(1)
    with open(filepath, "r", encoding="utf-8") as f:
        return json.load(f)


def parse_date(date_str: str) -> datetime:
    """解析日期字符串为 datetime 对象"""
    return datetime.strptime(date_str, "%Y-%m-%d")


def ensure_reports_dir():
    """确保报告输出目录存在"""
    os.makedirs(REPORTS_DIR, exist_ok=True)


def safe_div(a: float, b: float, default: float = 0.0) -> float:
    """安全除法"""
    return a / b if b != 0 else default


def get_week_range(data: dict) -> tuple[datetime, datetime, list[dict]]:
    """获取本周（最近7天）的日期范围和记录"""
    all_dates = sorted([r["date"] for r in data["records"]])
    if not all_dates:
        return None, None, []

    end_date = parse_date(all_dates[-1])
    start_date = end_date - timedelta(days=6)
    week_records = [r for r in data["records"] if start_date <= parse_date(r["date"]) <= end_date]
    week_records.sort(key=lambda r: r["date"])
    return start_date, end_date, week_records


def get_month_range(data: dict) -> tuple[datetime, datetime, list[dict]]:
    """获取本月（最近30天）的日期范围和记录"""
    all_dates = sorted([r["date"] for r in data["records"]])
    if not all_dates:
        return None, None, []

    end_date = parse_date(all_dates[-1])
    start_date = end_date - timedelta(days=29)
    month_records = [r for r in data["records"] if start_date <= parse_date(r["date"]) <= end_date]
    month_records.sort(key=lambda r: r["date"])
    return start_date, end_date, month_records


def generate_weekly_report(data: dict) -> str:
    """生成周报 Markdown"""
    user = data["user"]
    targets = data["targets"]
    start_date, end_date, records = get_week_range(data)

    if not records:
        return "# 健康减脂周报\n\n暂无本周记录数据。\n"

    lines = []
    lines.append("# 健康减脂周报")
    lines.append("")
    lines.append(f"**用户**: {user['name']} | **性别**: {user['gender']} | **年龄**: {user['age']} | **身高**: {user['height_cm']}cm")
    lines.append("")
    lines.append(f"**周期**: {start_date.strftime('%Y-%m-%d')} ~ {end_date.strftime('%Y-%m-%d')}")
    lines.append(f"**记录天数**: {len(records)} 天")
    lines.append("")

    # 1. 体重变化
    lines.append("## 一、本周体重变化")
    lines.append("")
    weights = [(r["date"], r.get("weight_kg")) for r in records if r.get("weight_kg")]
    if len(weights) >= 2:
        start_weight = weights[0][1]
        end_weight = weights[-1][1]
        change = end_weight - start_weight
        arrow = "↓" if change < 0 else ("↑" if change > 0 else "→")
        lines.append(f"| 指标 | 数值 |")
        lines.append(f"|------|------|")
        lines.append(f"| 起始体重 | {start_weight:.1f} kg |")
        lines.append(f"| 结束体重 | {end_weight:.1f} kg |")
        lines.append(f"| 变化量 | {change:+.1f} kg {arrow} |")
    elif weights:
        lines.append(f"- 体重: {weights[0][1]:.1f} kg（仅一天记录）")
    else:
        lines.append("- 本周无体重记录")
    lines.append("")

    body_fats = [(r["date"], r.get("body_fat_pct")) for r in records if r.get("body_fat_pct")]
    if len(body_fats) >= 2:
        start_bf = body_fats[0][1]
        end_bf = body_fats[-1][1]
        bf_change = end_bf - start_bf
        lines.append(f"- 体脂率: {start_bf:.1f}% → {end_bf:.1f}% ({bf_change:+.1f}%)")
    elif body_fats:
        lines.append(f"- 体脂率: {body_fats[0][1]:.1f}%")
    lines.append("")

    # 2. 日均热量摄入 vs 目标
    lines.append("## 二、日均热量摄入")
    lines.append("")
    daily_calories = [r.get("total_calories", 0) for r in records]
    avg_calories = sum(daily_calories) / len(daily_calories) if daily_calories else 0
    cal_min = targets["calories_min"]
    cal_max = targets["calories_max"]
    compliant_days = sum(1 for c in daily_calories if cal_min <= c <= cal_max)

    lines.append(f"| 指标 | 数值 |")
    lines.append(f"|------|------|")
    lines.append(f"| 日均热量摄入 | {avg_calories:.0f} kcal |")
    lines.append(f"| 目标范围 | {cal_min} ~ {cal_max} kcal |")
    lines.append(f"| 达标天数 | {compliant_days}/{len(daily_calories)} ({safe_div(compliant_days, len(daily_calories))*100:.0f}%) |")

    if avg_calories < cal_min:
        lines.append(f"| 状态 | ⚠️ 低于目标下限 |")
    elif avg_calories > cal_max:
        lines.append(f"| 状态 | ⚠️ 超过目标上限 |")
    else:
        lines.append(f"| 状态 | ✅ 在目标范围内 |")
    lines.append("")

    # 3. 营养素达成率
    lines.append("## 三、营养素日均达成率")
    lines.append("")
    nutrients = {
        "蛋白质": ("total_protein", targets["protein_g"], "g"),
        "脂肪": ("total_fat", targets["fat_g"], "g"),
        "碳水": ("total_carbs", targets["carbs_g"], "g"),
    }
    lines.append(f"| 营养素 | 日均摄入 | 目标 | 达成率 |")
    lines.append(f"|--------|---------|------|--------|")
    for name, (key, target, unit) in nutrients.items():
        vals = [r.get(key, 0) for r in records if r.get(key) is not None]
        avg_val = sum(vals) / len(vals) if vals else 0
        rate = safe_div(avg_val, target) * 100 if target else 0
        emoji = "✅" if 90 <= rate <= 110 else "⚠️"
        lines.append(f"| {name} | {avg_val:.1f}{unit} | {target}{unit} | {rate:.0f}% {emoji} |")
    lines.append("")

    # 4. 运动统计
    lines.append("## 四、运动统计")
    lines.append("")
    exercise_days = 0
    total_exercise_cal = 0
    total_duration = 0
    total_distance = 0.0
    exercise_types = defaultdict(lambda: {"count": 0, "calories": 0, "duration": 0})

    for r in records:
        exercises = r.get("exercise", [])
        if exercises:
            exercise_days += 1
            for ex in exercises:
                total_exercise_cal += ex.get("calories", 0)
                total_duration += ex.get("duration_min", 0)
                total_distance += ex.get("distance_km", 0)
                ex_type = ex.get("type", "其他")
                exercise_types[ex_type]["count"] += 1
                exercise_types[ex_type]["calories"] += ex.get("calories", 0)
                exercise_types[ex_type]["duration"] += ex.get("duration_min", 0)

    lines.append(f"- 运动天数: {exercise_days}/{len(records)} 天")
    lines.append(f"- 运动总消耗: {total_exercise_cal:.0f} kcal")
    lines.append(f"- 运动总时长: {total_duration} 分钟")
    if total_distance > 0:
        lines.append(f"- 总距离: {total_distance:.1f} km")
    lines.append("")

    if exercise_types:
        lines.append(f"| 运动类型 | 次数 | 总时长(min) | 总消耗(kcal) |")
        lines.append(f"|----------|------|------------|-------------|")
        for ex_type, stats in sorted(exercise_types.items()):
            lines.append(f"| {ex_type} | {stats['count']} | {stats['duration']} | {stats['calories']} |")
        lines.append("")

    # 5. 亮点与改进建议
    lines.append("## 五、本周亮点与改进建议")
    lines.append("")

    highlights = []
    suggestions = []

    if avg_calories and cal_min <= avg_calories <= cal_max:
        highlights.append(f"- 热量控制良好，日均 {avg_calories:.0f} kcal 在目标范围内")
    elif avg_calories and avg_calories < cal_min:
        suggestions.append(f"- 热量摄入偏低（日均 {avg_calories:.0f} kcal），注意保证基础代谢需求")
    elif avg_calories:
        suggestions.append(f"- 热量摄入偏高（日均 {avg_calories:.0f} kcal），可适当减少高热量食物")

    if weights and len(weights) >= 2 and weights[-1][1] < weights[0][1]:
        highlights.append(f"- 体重下降 {abs(weights[0][1] - weights[-1][1]):.1f} kg，趋势向好")

    if exercise_days >= 5:
        highlights.append(f"- 运动习惯保持良好，{exercise_days}/{len(records)} 天有运动")
    elif exercise_days >= 3:
        highlights.append(f"- 运动习惯不错，继续保持")
    else:
        suggestions.append(f"- 建议增加运动频率，当前 {exercise_days}/{len(records)} 天")

    # 营养素建议
    for name, (key, target, unit) in nutrients.items():
        vals = [r.get(key, 0) for r in records if r.get(key) is not None]
        avg_val = sum(vals) / len(vals) if vals else 0
        rate = safe_div(avg_val, target) * 100 if target else 0
        if rate < 80:
            suggestions.append(f"- {name}摄入不足（达成率 {rate:.0f}%），建议增加富含{name}的食物")
        elif rate > 120:
            suggestions.append(f"- {name}摄入偏高（达成率 {rate:.0f}%），可适当调整")

    if highlights:
        lines.append("### 亮点")
        for h in highlights:
            lines.append(h)
        lines.append("")

    if suggestions:
        lines.append("### 改进建议")
        for s in suggestions:
            lines.append(s)
        lines.append("")

    if not highlights and not suggestions:
        lines.append("数据不足，暂无具体建议。")
        lines.append("")

    # 6. 下周目标
    lines.append("## 六、下周目标建议")
    lines.append("")
    lines.append(f"- 日均热量: {cal_min} ~ {cal_max} kcal")
    lines.append(f"- 蛋白质: ≥ {targets['protein_g']}g")
    lines.append(f"- 脂肪: ≤ {targets['fat_g']}g")
    lines.append(f"- 碳水: ≤ {targets['carbs_g']}g")
    lines.append(f"- 运动: 每周 ≥ 5 次，每次 ≥ 30 分钟")
    if weights:
        lines.append(f"- 目标体重: {weights[-1][1] - 0.5:.1f} kg（减 0.5kg）")
    lines.append("")

    lines.append("---")
    lines.append(f"*报告生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*")
    lines.append("")

    return "\n".join(lines)


def generate_monthly_report(data: dict) -> str:
    """生成月报 Markdown"""
    user = data["user"]
    targets = data["targets"]
    start_date, end_date, records = get_month_range(data)

    if not records:
        return "# 健康减脂月报\n\n暂无本月记录数据。\n"

    lines = []
    lines.append("# 健康减脂月报")
    lines.append("")
    lines.append(f"**用户**: {user['name']} | **性别**: {user['gender']} | **年龄**: {user['age']} | **身高**: {user['height_cm']}cm")
    lines.append("")
    lines.append(f"**周期**: {start_date.strftime('%Y-%m-%d')} ~ {end_date.strftime('%Y-%m-%d')}")
    lines.append(f"**记录天数**: {len(records)} 天")
    lines.append("")

    # 1. 月度体重趋势（按周分组）
    lines.append("## 一、月度体重趋势")
    lines.append("")
    weights = [(r["date"], r.get("weight_kg")) for r in records if r.get("weight_kg")]

    if weights:
        # 按周分组
        weeks = defaultdict(list)
        for date_str, w in weights:
            d = parse_date(date_str)
            week_num = d.isocalendar()[1]
            weeks[week_num].append((date_str, w))

        lines.append(f"| 周期 | 平均体重 | 最低 | 最高 | 变化 |")
        lines.append(f"|------|---------|------|------|------|")
        sorted_weeks = sorted(weeks.items())
        prev_avg = None
        for i, (wn, wdata) in enumerate(sorted_weeks):
            wdata.sort()
            avg_w = sum(x[1] for x in wdata) / len(wdata)
            min_w = min(x[1] for x in wdata)
            max_w = max(x[1] for x in wdata)
            date_range = f"{wdata[0][0]} ~ {wdata[-1][0]}"
            if prev_avg is not None:
                change = avg_w - prev_avg
                change_str = f"{change:+.1f} kg"
            else:
                change_str = "—"
            lines.append(f"| {date_range} | {avg_w:.1f} kg | {min_w:.1f} kg | {max_w:.1f} kg | {change_str} |")
            prev_avg = avg_w
        lines.append("")

        # 体脂率
        body_fats = [(r["date"], r.get("body_fat_pct")) for r in records if r.get("body_fat_pct")]
        if len(body_fats) >= 2:
            bf_start = body_fats[0][1]
            bf_end = body_fats[-1][1]
            lines.append(f"- 体脂率变化: {bf_start:.1f}% → {bf_end:.1f}% ({bf_end - bf_start:+.1f}%)")
            lines.append("")
    else:
        lines.append("本月无体重记录。")
        lines.append("")

    # 2. 月度热量合规率
    lines.append("## 二、月度热量合规率")
    lines.append("")
    cal_min = targets["calories_min"]
    cal_max = targets["calories_max"]
    daily_calories = [(r["date"], r.get("total_calories", 0)) for r in records]
    compliant = sum(1 for _, c in daily_calories if cal_min <= c <= cal_max)
    below = sum(1 for _, c in daily_calories if c < cal_min)
    above = sum(1 for _, c in daily_calories if c > cal_max)
    avg_cal = sum(c for _, c in daily_calories) / len(daily_calories) if daily_calories else 0

    lines.append(f"| 指标 | 数值 |")
    lines.append(f"|------|------|")
    lines.append(f"| 日均热量 | {avg_cal:.0f} kcal |")
    lines.append(f"| 达标天数 | {compliant}/{len(daily_calories)} ({safe_div(compliant, len(daily_calories))*100:.0f}%) |")
    lines.append(f"| 低于下限 | {below} 天 |")
    lines.append(f"| 超过上限 | {above} 天 |")
    lines.append("")

    # 3. 营养素月度分析
    lines.append("## 三、营养素月度达成分析")
    lines.append("")
    nutrients = {
        "蛋白质": ("total_protein", targets["protein_g"], "g"),
        "脂肪": ("total_fat", targets["fat_g"], "g"),
        "碳水": ("total_carbs", targets["carbs_g"], "g"),
    }

    lines.append(f"| 营养素 | 日均摄入 | 目标 | 达标率 | 达标天数 | 评估 |")
    lines.append(f"|--------|---------|------|--------|---------|------|")
    for name, (key, target, unit) in nutrients.items():
        vals = [(r["date"], r.get(key, 0)) for r in records if r.get(key) is not None]
        avg_val = sum(v[1] for v in vals) / len(vals) if vals else 0
        rate = safe_div(avg_val, target) * 100 if target else 0
        compliant_days = sum(1 for _, v in vals if target * 0.9 <= v <= target * 1.1)
        if rate >= 90:
            assessment = "✅ 良好"
        elif rate >= 70:
            assessment = "⚠️ 需关注"
        else:
            assessment = "❌ 需改善"
        lines.append(f"| {name} | {avg_val:.1f}{unit} | {target}{unit} | {rate:.0f}% | {compliant_days}/{len(vals)} | {assessment} |")
    lines.append("")

    # 4. 运动统计
    lines.append("## 四、月度运动统计")
    lines.append("")
    exercise_days = 0
    total_exercise_cal = 0
    total_duration = 0
    total_distance = 0.0
    exercise_types = defaultdict(lambda: {"count": 0, "calories": 0, "duration": 0, "distance": 0})

    for r in records:
        exercises = r.get("exercise", [])
        if exercises:
            exercise_days += 1
            for ex in exercises:
                total_exercise_cal += ex.get("calories", 0)
                total_duration += ex.get("duration_min", 0)
                total_distance += ex.get("distance_km", 0)
                ex_type = ex.get("type", "其他")
                exercise_types[ex_type]["count"] += 1
                exercise_types[ex_type]["calories"] += ex.get("calories", 0)
                exercise_types[ex_type]["duration"] += ex.get("duration_min", 0)
                exercise_types[ex_type]["distance"] += ex.get("distance_km", 0)

    lines.append(f"| 指标 | 数值 |")
    lines.append(f"|------|------|")
    lines.append(f"| 运动天数 | {exercise_days}/{len(records)} 天 |")
    lines.append(f"| 运动总次数 | {sum(v['count'] for v in exercise_types.values())} 次 |")
    lines.append(f"| 运动总时长 | {total_duration} 分钟 |")
    lines.append(f"| 运动总消耗 | {total_exercise_cal:.0f} kcal |")
    if total_distance > 0:
        lines.append(f"| 总距离 | {total_distance:.1f} km |")
    lines.append("")

    if exercise_types:
        lines.append(f"| 运动类型 | 次数 | 总时长(min) | 总距离(km) | 总消耗(kcal) |")
        lines.append(f"|----------|------|------------|-----------|-------------|")
        for ex_type, stats in sorted(exercise_types.items()):
            lines.append(f"| {ex_type} | {stats['count']} | {stats['duration']} | {stats['distance']:.1f} | {stats['calories']} |")
        lines.append("")

    # 5. 关键健康指标回顾
    lines.append("## 五、关键健康指标回顾")
    lines.append("")

    # 体重趋势
    if weights and len(weights) >= 2:
        weight_change = weights[-1][1] - weights[0][1]
        lines.append(f"### 体重管理")
        lines.append(f"- 月初: {weights[0][1]:.1f} kg → 月末: {weights[-1][1]:.1f} kg")
        lines.append(f"- 月度变化: {weight_change:+.1f} kg")
        if weight_change < 0:
            lines.append(f"- 评估: ✅ 减重趋势良好")
        elif weight_change > 0:
            lines.append(f"- 评估: ⚠️ 体重有所上升，需关注")
        else:
            lines.append(f"- 评估: 体重维持不变")
        lines.append("")

    # 热量管理
    lines.append(f"### 热量管理")
    lines.append(f"- 日均摄入: {avg_cal:.0f} kcal")
    lines.append(f"- 目标范围: {cal_min} ~ {cal_max} kcal")
    lines.append(f"- 合规率: {safe_div(compliant, len(daily_calories))*100:.0f}%")
    lines.append("")

    # 运动习惯
    lines.append(f"### 运动习惯")
    lines.append(f"- 运动频率: {exercise_days}/{len(records)} 天")
    weekly_exercise_avg = safe_div(exercise_days, len(records)) * 7
    lines.append(f"- 周均运动次数: {weekly_exercise_avg:.1f} 次")
    if weekly_exercise_avg >= 5:
        lines.append(f"- 评估: ✅ 运动习惯良好")
    elif weekly_exercise_avg >= 3:
        lines.append(f"- 评估: ⚠️ 运动频率尚可，可适当增加")
    else:
        lines.append(f"- 评估: ❌ 运动频率偏低，需加强")
    lines.append("")

    # 6. 下月计划
    lines.append("## 六、下月计划")
    lines.append("")
    lines.append(f"- 热量目标: 日均 {cal_min} ~ {cal_max} kcal，月度合规率 ≥ 80%")
    lines.append(f"- 蛋白质: ≥ {targets['protein_g']}g/天")
    lines.append(f"- 运动: 每周 ≥ 5 次，累计 ≥ 150 分钟")
    if weights:
        lines.append(f"- 体重目标: 减至 {weights[-1][1] - 2.0:.1f} kg（减 2kg）")
    lines.append(f"- 记录完整度: 保持每日完整记录")
    lines.append("")

    lines.append("---")
    lines.append(f"*报告生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*")
    lines.append("")

    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description="健康减脂报告生成器")
    parser.add_argument(
        "--mode",
        required=True,
        choices=["weekly", "monthly"],
        help="报告模式: weekly (周报) 或 monthly (月报)",
    )
    parser.add_argument(
        "--data",
        default=DEFAULT_DATA_FILE,
        help=f"数据文件路径 (默认: {DEFAULT_DATA_FILE})",
    )
    parser.add_argument(
        "--output",
        default=None,
        help="输出文件路径 (默认自动生成到 data/reports/)",
    )
    args = parser.parse_args()

    data = load_data(args.data)
    ensure_reports_dir()

    if args.mode == "weekly":
        report = generate_weekly_report(data)
        prefix = "weekly_report"
    else:
        report = generate_monthly_report(data)
        prefix = "monthly_report"

    if args.output:
        output_path = args.output
    else:
        today = datetime.now().strftime("%Y%m%d")
        output_path = os.path.join(REPORTS_DIR, f"{prefix}_{today}.md")

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(report)

    print(f"报告已生成: {output_path}")


if __name__ == "__main__":
    main()
