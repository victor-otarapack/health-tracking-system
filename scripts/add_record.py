#!/usr/bin/env python3
"""
每日健康记录添加工具

支持两种模式：
  1. 交互模式: python3 add_record.py
  2. 参数模式: python3 add_record.py --date 2026-06-24 --weight 79.5 --breakfast-cal 450 ...

用法示例:
  python3 add_record.py
  python3 add_record.py --date 2026-06-24 --weight 79.5
  python3 add_record.py --date 2026-06-24 --weight 79.5 --exercise "跑步,30,5,300" --notes "感觉不错"
"""

import argparse
import json
import os
import sys
from datetime import datetime


DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
DEFAULT_DATA_FILE = os.path.join(DATA_DIR, "daily_log.json")

MEAL_NAMES = [
    "breakfast",
    "morning_snack",
    "lunch",
    "afternoon_snack",
    "evening_snack",
    "dinner",
    "extra",
]

MEAL_LABELS = {
    "breakfast": "早餐",
    "morning_snack": "上午加餐",
    "lunch": "午餐",
    "afternoon_snack": "下午加餐",
    "evening_snack": "傍晚加餐",
    "dinner": "晚餐",
    "extra": "其他",
}


def load_data(filepath: str) -> dict:
    """加载 JSON 数据文件"""
    if not os.path.exists(filepath):
        print(f"错误: 数据文件不存在: {filepath}", file=sys.stderr)
        sys.exit(1)
    with open(filepath, "r", encoding="utf-8") as f:
        return json.load(f)


def save_data(filepath: str, data: dict):
    """保存 JSON 数据文件"""
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print(f"数据已保存到: {filepath}")


def find_record(data: dict, date_str: str) -> tuple[int, dict | None]:
    """查找指定日期的记录，返回 (索引, 记录) 或 (-1, None)"""
    for i, record in enumerate(data["records"]):
        if record["date"] == date_str:
            return i, record
    return -1, None


def input_number(prompt: str, default: float | None = None, min_val: float | None = None, max_val: float | None = None) -> float | None:
    """交互式输入数字"""
    while True:
        if default is not None:
            user_input = input(f"{prompt} [{default}]: ").strip()
        else:
            user_input = input(f"{prompt}: ").strip()

        if not user_input:
            if default is not None:
                return default
            return None

        try:
            val = float(user_input)
            if min_val is not None and val < min_val:
                print(f"  值不能小于 {min_val}")
                continue
            if max_val is not None and val > max_val:
                print(f"  值不能大于 {max_val}")
                continue
            return val
        except ValueError:
            print("  请输入有效数字")


def input_meal_interactive(meal_name: str) -> dict | None:
    """交互式输入一餐的营养数据"""
    label = MEAL_LABELS.get(meal_name, meal_name)
    print(f"\n  --- {label} ---")
    has = input(f"  是否有记录? (y/n, 默认 n): ").strip().lower()
    if has != "y":
        return None

    calories = input_number("  热量 (kcal)", default=0, min_val=0)
    protein = input_number("  蛋白质 (g)", default=0, min_val=0)
    fat = input_number("  脂肪 (g)", default=0, min_val=0)
    carbs = input_number("  碳水 (g)", default=0, min_val=0)

    if calories == 0 and protein == 0 and fat == 0 and carbs == 0:
        return None

    return {
        "calories": calories or 0,
        "protein": protein or 0,
        "fat": fat or 0,
        "carbs": carbs or 0,
    }


def parse_meal_arg(arg_str: str) -> dict:
    """解析命令行餐食参数: 'cal,protein,fat,carbs'"""
    parts = arg_str.split(",")
    if len(parts) != 4:
        raise ValueError(f"餐食参数格式错误，需要 4 个值(热量,蛋白质,脂肪,碳水): {arg_str}")
    return {
        "calories": float(parts[0]),
        "protein": float(parts[1]),
        "fat": float(parts[2]),
        "carbs": float(parts[3]),
    }


def parse_exercise_arg(arg_str: str) -> dict:
    """解析命令行运动参数: '类型,时长(分钟),距离(km),消耗(kcal)'"""
    parts = arg_str.split(",")
    if len(parts) < 4:
        raise ValueError(f"运动参数格式错误，需要 4 个值(类型,时长,距离,消耗): {arg_str}")
    return {
        "type": parts[0],
        "duration_min": int(parts[1]),
        "distance_km": float(parts[2]),
        "calories": int(parts[3]),
    }


def parse_medication_arg(arg_str: str) -> dict:
    """解析命令行药物参数: '名称,剂量,时间'"""
    parts = arg_str.split(",")
    if len(parts) < 2:
        raise ValueError(f"药物参数格式错误，需要至少 2 个值(名称,剂量[,时间]): {arg_str}")
    return {
        "name": parts[0],
        "dose": parts[1],
        "time": parts[2] if len(parts) > 2 else "",
    }


def calculate_totals(meals: dict) -> dict:
    """计算总热量和总营养素"""
    totals = {
        "total_calories": 0.0,
        "total_protein": 0.0,
        "total_fat": 0.0,
        "total_carbs": 0.0,
    }
    for meal_name, meal_data in meals.items():
        if meal_data:
            totals["total_calories"] += meal_data.get("calories", 0)
            totals["total_protein"] += meal_data.get("protein", 0)
            totals["total_fat"] += meal_data.get("fat", 0)
            totals["total_carbs"] += meal_data.get("carbs", 0)

    # 四舍五入到一位小数
    for key in totals:
        totals[key] = round(totals[key], 1)

    return totals


def interactive_mode(data: dict, filepath: str):
    """交互式添加记录"""
    print("=" * 50)
    print("  每日健康记录添加工具")
    print("=" * 50)

    # 日期
    today = datetime.now().strftime("%Y-%m-%d")
    date_str = input(f"\n日期 [{today}]: ").strip() or today

    # 验证日期格式
    try:
        datetime.strptime(date_str, "%Y-%m-%d")
    except ValueError:
        print(f"错误: 日期格式无效，请使用 YYYY-MM-DD 格式")
        return

    # 检查是否已存在
    idx, existing = find_record(data, date_str)
    if existing:
        print(f"\n⚠️  日期 {date_str} 已有记录:")
        print(f"  体重: {existing.get('weight_kg', 'N/A')} kg")
        print(f"  总热量: {existing.get('total_calories', 'N/A')} kcal")
        overwrite = input("\n是否覆盖? (y/n, 默认 n): ").strip().lower()
        if overwrite != "y":
            print("已取消。")
            return

    record = {"date": date_str}

    # 体重
    weight = input_number("\n体重 (kg)", default=None, min_val=30, max_val=300)
    if weight is not None:
        record["weight_kg"] = weight

    # 体脂率
    body_fat = input_number("体脂率 (%)", default=None, min_val=1, max_val=60)
    if body_fat is not None:
        record["body_fat_pct"] = body_fat

    # 各餐记录
    print("\n--- 饮食记录 ---")
    meals = {}
    for meal_name in MEAL_NAMES:
        meal_data = input_meal_interactive(meal_name)
        if meal_data:
            meals[meal_name] = meal_data
    record["meals"] = meals

    # 计算总计
    totals = calculate_totals(meals)
    record.update(totals)

    # 运动
    print("\n--- 运动记录 ---")
    exercises = []
    while True:
        add_ex = input("  添加运动? (y/n, 默认 n): ").strip().lower()
        if add_ex != "y":
            break
        ex_type = input("  运动类型: ").strip()
        if not ex_type:
            break
        duration = input_number("  时长 (分钟)", default=0, min_val=0)
        distance = input_number("  距离 (km)", default=0, min_val=0)
        calories = input_number("  消耗 (kcal)", default=0, min_val=0)
        exercises.append({
            "type": ex_type,
            "duration_min": int(duration or 0),
            "distance_km": distance or 0,
            "calories": int(calories or 0),
        })
    record["exercise"] = exercises

    # 动态目标
    dt = input_number("\n动态目标热量 (kcal)", default=None, min_val=0)
    if dt is not None:
        record["dynamic_target"] = dt

    # 药物
    print("\n--- 药物记录 ---")
    medications = []
    while True:
        add_med = input("  添加药物? (y/n, 默认 n): ").strip().lower()
        if add_med != "y":
            break
        med_name = input("  药物名称: ").strip()
        if not med_name:
            break
        med_dose = input("  剂量: ").strip()
        med_time = input("  服用时间: ").strip()
        medications.append({
            "name": med_name,
            "dose": med_dose,
            "time": med_time,
        })
    record["medications"] = medications

    # 备注
    notes = input("\n备注: ").strip()
    if notes:
        record["notes"] = notes

    # 保存
    if existing and idx >= 0:
        data["records"][idx] = record
    else:
        data["records"].append(record)

    # 按日期排序
    data["records"].sort(key=lambda r: r["date"])

    save_data(filepath, data)

    # 显示摘要
    print("\n" + "=" * 50)
    print("  记录摘要")
    print("=" * 50)
    print(f"  日期: {date_str}")
    if "weight_kg" in record:
        print(f"  体重: {record['weight_kg']} kg")
    if "body_fat_pct" in record:
        print(f"  体脂率: {record['body_fat_pct']}%")
    print(f"  总热量: {record.get('total_calories', 0)} kcal")
    print(f"  蛋白质: {record.get('total_protein', 0)}g")
    print(f"  脂肪: {record.get('total_fat', 0)}g")
    print(f"  碳水: {record.get('total_carbs', 0)}g")
    if exercises:
        print(f"  运动: {len(exercises)} 项")
    if medications:
        print(f"  药物: {len(medications)} 种")
    print("=" * 50)


def args_mode(data: dict, filepath: str, args: argparse.Namespace):
    """参数模式添加记录"""
    date_str = args.date
    if not date_str:
        date_str = datetime.now().strftime("%Y-%m-%d")

    try:
        datetime.strptime(date_str, "%Y-%m-%d")
    except ValueError:
        print(f"错误: 日期格式无效: {date_str}", file=sys.stderr)
        sys.exit(1)

    idx, existing = find_record(data, date_str)
    if existing and not args.force:
        print(f"警告: 日期 {date_str} 已有记录，使用 --force 强制覆盖", file=sys.stderr)
        sys.exit(1)

    record = {"date": date_str}

    # 体重
    if args.weight is not None:
        record["weight_kg"] = args.weight
    if args.body_fat is not None:
        record["body_fat_pct"] = args.body_fat

    # 餐食
    meals = {}
    for meal_name in MEAL_NAMES:
        arg_name = meal_name.replace("_", "-")
        meal_arg = getattr(args, arg_name, None)
        if meal_arg:
            try:
                meals[meal_name] = parse_meal_arg(meal_arg)
            except ValueError as e:
                print(f"错误: {e}", file=sys.stderr)
                sys.exit(1)
    record["meals"] = meals

    # 计算总计
    totals = calculate_totals(meals)
    record.update(totals)

    # 运动
    exercises = []
    if args.exercise:
        for ex_arg in args.exercise:
            try:
                exercises.append(parse_exercise_arg(ex_arg))
            except ValueError as e:
                print(f"错误: {e}", file=sys.stderr)
                sys.exit(1)
    record["exercise"] = exercises

    # 动态目标
    if args.dynamic_target is not None:
        record["dynamic_target"] = args.dynamic_target

    # 药物
    medications = []
    if args.medication:
        for med_arg in args.medication:
            try:
                medications.append(parse_medication_arg(med_arg))
            except ValueError as e:
                print(f"错误: {e}", file=sys.stderr)
                sys.exit(1)
    record["medications"] = medications

    # 备注
    if args.notes:
        record["notes"] = args.notes

    # 保存
    if existing and idx >= 0:
        data["records"][idx] = record
    else:
        data["records"].append(record)

    data["records"].sort(key=lambda r: r["date"])
    save_data(filepath, data)

    print(f"记录已添加: {date_str}")
    print(f"  体重: {record.get('weight_kg', 'N/A')} kg")
    print(f"  总热量: {record.get('total_calories', 0)} kcal")
    print(f"  蛋白质: {record.get('total_protein', 0)}g / 脂肪: {record.get('total_fat', 0)}g / 碳水: {record.get('total_carbs', 0)}g")


def main():
    parser = argparse.ArgumentParser(
        description="每日健康记录添加工具",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  # 交互模式
  python3 add_record.py

  # 参数模式 - 基本记录
  python3 add_record.py --date 2026-06-24 --weight 79.5

  # 参数模式 - 含餐食
  python3 add_record.py --date 2026-06-24 --weight 79.5 \\
      --breakfast "450,15,14,65" --lunch "350,25,12,40" --dinner "400,22,18,35"

  # 参数模式 - 含运动和药物
  python3 add_record.py --date 2026-06-24 --weight 79.5 \\
      --exercise "跑步,30,5,300" --medication "二甲双胍缓释片,2片,随早餐" --notes "感觉不错"
        """,
    )
    parser.add_argument("--data", default=DEFAULT_DATA_FILE, help=f"数据文件路径 (默认: {DEFAULT_DATA_FILE})")
    parser.add_argument("--date", help="日期 (YYYY-MM-DD)，默认今天")
    parser.add_argument("--weight", type=float, help="体重 (kg)")
    parser.add_argument("--body-fat", type=float, dest="body_fat", help="体脂率 (%)")
    parser.add_argument("--force", action="store_true", help="强制覆盖已存在的记录")

    # 各餐参数: "热量,蛋白质,脂肪,碳水"
    for meal_name in MEAL_NAMES:
        arg_name = meal_name.replace("_", "-")
        parser.add_argument(f"--{arg_name}", help=f"{MEAL_LABELS.get(meal_name, meal_name)}: 热量,蛋白质,脂肪,碳水")

    # 运动: "类型,时长(分钟),距离(km),消耗(kcal)"，可多次指定
    parser.add_argument("--exercise", action="append", help="运动: 类型,时长(分钟),距离(km),消耗(kcal) (可多次指定)")

    # 药物: "名称,剂量,时间"，可多次指定
    parser.add_argument("--medication", action="append", help="药物: 名称,剂量,服用时间 (可多次指定)")

    parser.add_argument("--dynamic-target", type=float, dest="dynamic_target", help="动态目标热量 (kcal)")
    parser.add_argument("--notes", help="备注")

    args = parser.parse_args()

    if not os.path.exists(args.data):
        print(f"错误: 数据文件不存在: {args.data}", file=sys.stderr)
        sys.exit(1)

    data = load_data(args.data)

    # 判断模式：如果有任何记录参数传入则使用参数模式，否则交互模式
    has_args = any([
        args.weight is not None,
        args.body_fat is not None,
        any(getattr(args, m.replace("_", "-")) is not None for m in MEAL_NAMES),
        args.exercise is not None,
        args.medication is not None,
        args.dynamic_target is not None,
        args.notes is not None,
    ])

    if has_args or args.date:
        args_mode(data, args.data, args)
    else:
        interactive_mode(data, args.data)


if __name__ == "__main__":
    main()
