# Item Analysis - Quick Reference

## ✅ Implementation Status

The Item Analysis feature is **fully implemented** and accessible through the instructor dashboard.

## 🎯 What It Does

Provides detailed statistical analysis of exam questions to help instructors:
- Identify which students answered each question correctly/incorrectly
- Measure question difficulty and discrimination
- Analyze choice distribution for MCQ questions
- Export comprehensive reports

## 🚀 How to Access

### Option 1: From Sidebar
1. Click **Assessment > Item Analysis** (or **Assessment > Submissions**)
2. Select an exam
3. Click **"Item Analysis"** button

### Option 2: Direct URL
```
/exams/analysis/<exam_id>/
```

## 📊 Key Features

### For Each Question You Can See:

1. **Performance Metrics**
   - Difficulty Index (% who got it correct)
   - Discrimination Index (how well it separates high/low performers)
   - Difficulty Level (Easy/Moderate/Difficult)

2. **Student Lists**
   - ✅ Students who answered **correctly** (with their answers)
   - ❌ Students who answered **incorrectly** (with their answers)
   - Points awarded to each student

3. **Choice Analysis (MCQ)**
   - How many students selected each option
   - Percentage for each choice
   - Visual indicators for correct answers

4. **Question Details**
   - Full question text
   - Topic and Bloom level
   - Question type
   - Response summary

## 📈 View Modes

### Cards View (Default)
- Detailed cards with full information
- Student lists visible
- Choice distribution charts
- Best for detailed review

### Table View
- Compact overview
- Quick comparison
- Sortable columns
- Best for scanning multiple questions

## 💾 Export Options

1. **CSV** - Spreadsheet format for Excel/Google Sheets
2. **JSON** - Structured data for programming
3. **PDF Report** - Professional formatted document with charts

## 🔍 Understanding the Metrics

### Difficulty Index
```
≥80%  = Easy (green)
60-79% = Moderate (yellow)
<60%  = Difficult (red)
```

### Discrimination Index
```
≥30%  = Excellent discrimination
20-29% = Good discrimination
10-19% = Fair discrimination
<10%  = Poor discrimination
N/A   = Not enough data (<10 attempts)
```

## 📋 Example Use Cases

### 1. Identify Struggling Students
```
Question 5: "What is photosynthesis?"
❌ Incorrect Answers:
   - John Doe (Answer: B)
   - Jane Smith (Answer: C)
   - Bob Johnson (Answer: A)
```
→ These students need remediation on this topic

### 2. Review Question Quality
```
Question 12: Difficulty 95%, Discrimination 5%
```
→ Too easy, doesn't differentiate student ability

### 3. Analyze Distractors
```
A. Option 1 → 2 students (10%)
B. Option 2 → 18 students (90%) ✓ Correct
C. Option 3 → 0 students (0%)
D. Option 4 → 0 students (0%)
```
→ Distractors C and D are not effective

## ⚙️ Requirements

- ✅ Exam must have at least one completed attempt
- ✅ Questions should be graded (MCQ auto-graded)
- ✅ Only exam creator can view analysis
- ⚠️ Discrimination index needs 10+ attempts

## 🎨 UI Features

- Color-coded difficulty indicators
- Visual badges for correct/incorrect
- Expandable student lists
- Responsive design (mobile-friendly)
- Search and filter capabilities
- Export dropdown menu

## 🔗 Related Features

- **Submissions List** - View all student attempts
- **View Submission** - Grade individual attempts
- **Export Results** - Export all exam results
- **Analytics Dashboard** - Overall exam statistics

## 📝 Notes

- Analysis is computed in real-time
- Data updates automatically when new attempts are submitted
- Large exams may take a few seconds to analyze
- All exports include timestamp in filename

## 🎓 Best Practices

1. Wait for all submissions before analyzing
2. Grade subjective questions first
3. Review questions with unusual statistics
4. Use data to improve future exams
5. Export reports for documentation

## 🔐 Security

- Only instructors can access
- Only for exams they created
- Students cannot see item analysis
- No PII in exports (only names/usernames)

## 📍 Current Status

✅ **Fully Functional**
- Routes configured
- Views implemented
- Templates created
- Export functions working
- Sidebar navigation added

## 🎯 Quick Test

To verify it's working:
```bash
python test_item_analysis_route.py
```

This will check:
- URL routing
- Database access
- Exam availability
- Attempt data

---

**Last Updated**: November 10, 2025
**Feature Status**: Production Ready ✅
