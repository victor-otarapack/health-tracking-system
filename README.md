# Health Tracking System

AI-assisted personal health & nutrition tracking system. Describe your meals in natural language, and the AI converts them into structured nutrition data — all stored in a single JSON file. Includes Python scripts for data entry and report generation, plus interactive HTML dashboards.

## Features

- **Natural language food logging** — Say "lunch: 100g chicken breast, 200g broccoli, 1 bowl rice" and get structured nutrition data
- **Single source of truth** — All data lives in one `daily_log.json` file
- **Automated reports** — Weekly and monthly health reports with trend analysis
- **Interactive dashboards** — Chart.js-powered visualizations for weight, calories, macros, and exercise
- **Calorie calculator** — BMR/TDEE calculator with macro distribution planner
- **Meal planner** — Plan meals and allocate macros across the day
- **Web-based entry** — HTML form for manual data entry

## Project Structure

```
health-tracking-system/
├── SKILL.md                          # AI assistant instructions (for WorkBuddy/CodeBuddy)
├── scripts/
│   ├── add_record.py                 # CLI for adding daily records
│   └── report_generator.py           # Generate weekly/monthly reports
├── src/
│   ├── dashboard.html                # Chart.js visualization dashboard
│   ├── calorie-calculator.html       # BMR/TDEE calculator
│   ├── entry.html                    # Web-based data entry
│   └── meal-planner.html             # Meal planning tool
└── templates/
    ├── daily_log_template.json       # Copy to data/daily_log.json to start
    └── health-standard-template.md   # Copy to docs/health-standard.md to start
```

## Quick Start

### 1. Set up the project

```bash
git clone https://github.com/victor-otarapack/health-tracking-system.git
cd health-tracking-system
mkdir data data/reports docs
cp templates/daily_log_template.json data/daily_log.json
cp templates/health-standard-template.md docs/health-standard.md
```

### 2. Customize your profile

Edit `data/daily_log.json`:
- Update the `user` section with your name, gender, age, height
- Set your `targets` for calories, protein, fat, carbs, fiber, etc.

Edit `docs/health-standard.md`:
- Fill in your health profile, medical history, and medications

### 3. Start tracking

**Using the CLI:**

```bash
# Add a daily record with meals
python3 scripts/add_record.py --date 2026-06-29 --weight 79.5 \
  --breakfast "450,15,14,65" --lunch "550,35,22,45" --dinner "620,40,18,50"

# Add exercise
python3 scripts/add_record.py --date 2026-06-29 \
  --exercise "running,30,5,300" --notes "felt great"

# Add medication/supplement
python3 scripts/add_record.py --date 2026-06-29 \
  --medication "metformin,2 tablets,with breakfast"
```

**Using with an AI assistant (WorkBuddy/CodeBuddy):**

Copy the `SKILL.md` file into your `.workbuddy/skills/` directory. Then just tell the AI what you ate in natural language:

> "Lunch: 100g chicken breast, 200g broccoli, 1 bowl of rice"

The AI will:
1. Estimate nutrition for each food item
2. Create/update the meal entry in `daily_log.json`
3. Recalculate daily totals
4. Report progress vs your targets

### 4. Generate reports

```bash
# Weekly report
python3 scripts/report_generator.py --mode weekly

# Monthly report
python3 scripts/report_generator.py --mode monthly
```

Reports are saved to `data/reports/` as Markdown files.

### 5. View dashboards

Open any HTML file in `src/` directly in your browser:

- **dashboard.html** — Weight trends, calorie tracking, macro breakdown, exercise stats
- **calorie-calculator.html** — Calculate your BMR/TDEE and plan macro distribution
- **entry.html** — Web form for manual daily record entry
- **meal-planner.html** — Plan meals and allocate macros across the day

> Dashboards load Chart.js from CDN. They read data from `data/daily_log.json` via fetch — serve with any static server for best results.

## Data Format

`daily_log.json` contains a `user` profile, `targets`, and an array of daily `records`:

```json
{
  "user": { "name": "...", "gender": "male", "age": 40, "height_cm": 170 },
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
          "foods": [{"name": "oatmeal", "amount": "30g", "calories": 117, "protein": 5, "fat": 1.8, "carbs": 20}]
        }
      },
      "total_calories": 1800,
      "total_protein": 115,
      "total_fat": 50,
      "total_carbs": 180,
      "exercise": [{"type": "running", "duration_min": 30, "distance_km": 5, "calories": 300}],
      "medications": [{"name": "metformin", "dose": "2 tablets", "time": "with breakfast"}],
      "notes": "feeling good"
    }
  ]
}
```

**Supported meal slots:** `breakfast`, `morning_snack`, `lunch`, `afternoon_snack`, `evening_snack`, `dinner`, `late_night_snack`, `extra`

## Requirements

- Python 3.8+ (for scripts)
- Any modern browser (for dashboards)
- Internet connection (dashboards load Chart.js from CDN)

## License

MIT
