---
name: health-tracking-system
description: Use when setting up a personal health/nutrition tracking system with AI-assisted food logging, daily JSON data storage, automated report generation, and interactive visual dashboards. Triggers: user wants to track calories, macros, weight, body fat, exercise, medications; needs AI to convert natural language food descriptions into structured nutrition data; wants weekly/monthly health reports and charts.
---

# Health Tracking System

## Overview

A complete AI-assisted personal health tracking system. The user describes meals in natural language (e.g., "lunch: 100g chicken breast, 200g broccoli, 1 bowl rice"), and the AI assistant converts it to structured JSON with estimated nutrition values. The system tracks calories, macronutrients, weight, body fat, exercise, and medications. Python scripts handle data entry and report generation; HTML dashboards provide interactive visualization.

**Core principle:** One JSON file (`daily_log.json`) is the single source of truth. All other tools read from it. Never duplicate data.

## System Architecture

```
project/
├── data/
│   ├── daily_log.json          ← Single source of truth
│   └── reports/                ← Auto-generated weekly/monthly reports
├── scripts/
│   ├── add_record.py           ← CLI for adding daily records
│   └── report_generator.py     ← Generate weekly/monthly reports
├── src/
│   ├── dashboard.html          ← Chart.js visualization dashboard
│   ├── calorie-calculator.html ← BMR/TDEE calculator
│   ├── entry.html              ← Web-based data entry
│   └── meal-planner.html       ← Meal planning tool
├── docs/
│   └── health-standard.md      ← User profile, targets, health history
└── templates/                  ← Copy these to get started
    ├── daily_log_template.json
    └── health-standard-template.md
```

## Quick Start — Setup for a New User

### Step 1: Initialize the project

```
mkdir health-tracker
cd health-tracker
mkdir data data/reports scripts src docs
```

### Step 2: Copy templates

Copy `templates/daily_log_template.json` to `data/daily_log.json` and customize:
- `user` section: name, gender, age, height
- `targets` section: your calorie and macro goals
- Delete the sample records — start fresh

Copy `templates/health-standard-template.md` to `docs/health-standard.md` and fill in your profile.

### Step 3: Copy tool files

Copy everything from `scripts/` and `src/` into your project.

### Step 4: Tell the AI assistant the rules

Add this to your project's memory/context:

```
所有饮食/药物/运动/体重数据，只记录到 data/daily_log.json。
禁止将健康数据（热量、蛋白质、脂肪等数值）写入 .md 文件。
每次录入后自动计算 total_calories/total_protein/total_fat/total_carbs。
目标: calories 1700-1900, protein ≥115g, fat ≤52g, carbs ≤210g。
```

## Daily Workflow (AI-Assisted)

The entire workflow is conversation-driven — the user tells the AI what they ate, and the AI handles everything:

### Recording meals (natural language)

**User:** "午餐：鸡胸肉100g，西兰花200g，米饭一碗"

**AI assistant:**
1. Reads `data/daily_log.json` to check if today's record exists
2. Estimates nutrition for each food item based on standard nutrition databases
3. Creates/updates the lunch entry in the JSON
4. Recalculates daily totals
5. Reports current progress vs targets

### Recording supplements

**User:** "吃了鱼油2粒，多维片1片"

**AI assistant:** Adds to `medications` array in today's record.

### Recording weight & exercise

**User:** "体重79.5，晨跑20分钟3公里"

**AI assistant:** Updates `weight_kg` and adds to `exercise` array.

### Generating reports

```bash
# Weekly report
python3 scripts/report_generator.py --mode weekly

# Monthly report
python3 scripts/report_generator.py --mode monthly
```

### Using the CLI directly

```bash
# Add a record via command line
python3 scripts/add_record.py --date 2026-06-29 --weight 79.5 \
  --breakfast "450,15,14,65" --lunch "550,35,22,45" --dinner "620,40,18,50"

# Add exercise
python3 scripts/add_record.py --date 2026-06-29 \
  --exercise "跑步,30,5,300" --notes "感觉不错"

# Add medication
python3 scripts/add_record.py --date 2026-06-29 \
  --medication "二甲双胍,2片,随早餐"
```

## Data Structure

### daily_log.json format

```json
{
  "user": { "name": "...", "gender": "男/女", "age": 40, "height_cm": 170 },
  "targets": {
    "calories_min": 1700, "calories_max": 1900,
    "protein_g": 115, "fat_g": 52, "carbs_g": 210,
    "fiber_g": 25, "omega3_g": 2, "sodium_mg": 2000
  },
  "records": [
    {
      "date": "2026-06-29",
      "weight_kg": 79.5,
      "body_fat_pct": 27.6,
      "meals": {
        "breakfast": { "calories": 450, "protein": 20, "fat": 14, "carbs": 55,
          "foods": [
            {"name": "燕麦片", "amount": "30g", "calories": 117, "protein": 5, "fat": 1.8, "carbs": 20}
          ]
        },
        "lunch": { ... },
        "dinner": { ... }
      },
      "total_calories": 1800,
      "total_protein": 115,
      "total_fat": 50,
      "total_carbs": 180,
      "exercise": [
        {"type": "跑步", "duration_min": 30, "distance_km": 5, "calories": 300}
      ],
      "medications": [
        {"name": "二甲双胍缓释片", "dose": "2片", "time": "随早餐"}
      ],
      "notes": "感觉良好"
    }
  ]
}
```

### Meal slots

Supported meal slots: `breakfast`, `morning_snack`, `lunch`, `afternoon_snack`, `evening_snack`, `dinner`, `late_night_snack`, `extra`

Each meal has: `calories`, `protein`, `fat`, `carbs`, and optional `foods[]` array with detailed breakdown.

## AI Nutrition Estimation Guidelines

When the user describes food in natural language, estimate nutrition using standard values:

| Food | Per 100g |
|------|----------|
| 鸡胸肉 (cooked) | 133 kcal, 25g protein, 3g fat, 0g carbs |
| 米饭 (cooked) | 130 kcal, 2.6g protein, 0.3g fat, 28.7g carbs |
| 意面 (dry) | 350 kcal, 12.5g protein, 1.5g fat, 71g carbs |
| 鸡蛋 (whole) | 140 kcal, 12g protein, 10g fat, 1g carbs |
| 蛋白 (egg white) | 50 kcal, 10g protein, 0g fat, 1g carbs |
| 西兰花 | 34 kcal, 2.8g protein, 0.4g fat, 7g carbs |
| 牛肉 (lean) | 125 kcal, 22g protein, 4g fat, 2g carbs |
| 鱼 (white fish) | 100 kcal, 20g protein, 2g fat, 0g carbs |
| 豆腐 | 76 kcal, 8g protein, 4.8g fat, 1.9g carbs |
| 牛奶 | 65 kcal, 3g protein, 3.5g fat, 4.5g carbs |

For restaurant food: add 20-30% extra fat/calories for cooking oil. Label with note like `"餐厅，油偏多"`.

## HTML Dashboards

Open these in a browser for visual data exploration:

- **`src/dashboard.html`** — Full Chart.js dashboard with weight trends, calorie tracking, macro breakdown, exercise stats
- **`src/calorie-calculator.html`** — BMR/TDEE calculator with macro distribution planner
- **`src/entry.html`** — Web-based daily record entry form
- **`src/meal-planner.html`** — Meal planning and macro allocation tool

All dashboards are standalone HTML files (load Chart.js from CDN). They read data from `data/daily_log.json` via fetch — open HTML directly in browser or serve with any static server.

## Report Generator

The report generator reads `daily_log.json` and produces Markdown reports with:

**Weekly report** (last 7 days):
- Weight changes with trend arrows
- Average daily calories vs target
- Macronutrient compliance rates
- Exercise statistics by type
- Highlights and improvement suggestions

**Monthly report** (last 30 days):
- Weekly weight averages with change tracking
- Calorie compliance rate breakdown
- Monthly macro analysis with assessment
- Exercise habits evaluation
- Next month's target planning

## Key Workflow Rules for AI Assistant

1. **All data goes to daily_log.json only.** Never write health data to .md files.
2. **Read first, edit second.** Always read the current daily_log.json before making changes.
3. **Recalculate totals.** After any meal change, update total_calories/total_protein/total_fat/total_carbs.
4. **Report progress.** After each update, tell the user: current totals vs targets, meals remaining.
5. **Warn on violations.** If fat/carbs exceed targets before dinner, suggest lighter evening options.
6. **Use standard units.** kcal for energy, g for macros, kg for weight, % for body fat.
7. **Be conservative with estimates.** For unknown foods, round up calories/fat rather than undercount.
