# Item Analysis - Complete Flow Diagram

## 🎯 Feature Overview

The Item Analysis feature allows instructors to identify which students answered specific questions correctly or incorrectly, along with detailed statistical analysis.

## 📍 Navigation Flow

```
Instructor Dashboard
    │
    ├─► Sidebar: Assessment Section
    │       │
    │       ├─► Submissions (exam_submissions_list)
    │       │       │
    │       │       └─► Select Exam → All Submissions (all_exam_submissions)
    │       │                              │
    │       │                              └─► Click "Item Analysis" Button
    │       │                                          │
    │       │                                          ▼
    │       └─► Item Analysis ◄─────────────── Item Analysis Page
    │                                                  │
    │                                                  ├─► View Mode Toggle
    │                                                  │   ├─► Cards View (default)
    │                                                  │   └─► Table View
    │                                                  │
    │                                                  └─► Export Options
    │                                                      ├─► CSV
    │                                                      ├─► JSON
    │                                                      └─► PDF Report
    │
    └─► Direct URL: /exams/analysis/<exam_id>/
```

## 🔄 User Journey

### Step 1: Access Item Analysis
```
[Instructor Dashboard]
        ↓
[Click "Assessment" in Sidebar]
        ↓
[Click "Submissions" or "Item Analysis"]
        ↓
[View List of Exams with Submissions]
        ↓
[Click on Specific Exam]
        ↓
[Click "Item Analysis" Button]
        ↓
[Item Analysis Page Loads]
```

### Step 2: View Analysis Data
```
[Item Analysis Page]
        ↓
[See Summary Statistics]
    - Total Attempts
    - Number of Questions
    - Analysis Date
        ↓
[View Legend]
    - Difficulty Index Colors
    - Discrimination Index Ranges
    - Choice Analysis Indicators
        ↓
[Browse Questions]
    - Cards View: Detailed cards
    - Table View: Compact table
```

### Step 3: Analyze Specific Question
```
[Question Card/Row]
        ↓
[View Question Details]
    - Question Text
    - Topic & Bloom Level
    - Question Type
        ↓
[Check Performance Metrics]
    - Difficulty Index: 75% (Moderate)
    - Discrimination Index: 25% (Good)
        ↓
[Review Response Summary]
    - Correct: 15 students
    - Incorrect: 5 students
    - Unanswered: 0 students
        ↓
[Analyze Choice Distribution] (MCQ only)
    - A: 3 students (15%)
    - B: 15 students (75%) ✓
    - C: 2 students (10%)
    - D: 0 students (0%)
        ↓
[View Student Lists]
    ✅ Correct Answers:
       - John Doe (Answer: B, 5 pts)
       - Jane Smith (Answer: B, 5 pts)
       ...
    
    ❌ Incorrect Answers:
       - Bob Johnson (Answer: A, 0 pts)
       - Alice Williams (Answer: C, 0 pts)
       ...
```

### Step 4: Export Data (Optional)
```
[Click "Export Analysis" Button]
        ↓
[Select Export Format]
    ├─► CSV → Download Spreadsheet
    ├─► JSON → Download JSON File
    └─► PDF Report → Download PDF Document
```

## 📊 Data Structure

### For Each Question, You Get:

```
Question 1: "What is the capital of France?"
├─ Metadata
│  ├─ Order: 1
│  ├─ Topic: Geography
│  ├─ Bloom Level: Remember
│  └─ Type: MCQ
│
├─ Performance Metrics
│  ├─ Total Attempts: 20
│  ├─ Correct Count: 15
│  ├─ Incorrect Count: 5
│  ├─ Unanswered: 0
│  ├─ Difficulty Index: 75% (Moderate)
│  └─ Discrimination Index: 25% (Good)
│
├─ Choice Analysis (MCQ)
│  ├─ A. London → 3 (15%)
│  ├─ B. Paris → 15 (75%) ✓ Correct
│  ├─ C. Berlin → 2 (10%)
│  └─ D. Madrid → 0 (0%)
│
└─ Student Performance
   ├─ Correct Students (15)
   │  ├─ John Doe (Answer: B, 5 pts)
   │  ├─ Jane Smith (Answer: B, 5 pts)
   │  └─ ... (13 more)
   │
   └─ Incorrect Students (5)
      ├─ Bob Johnson (Answer: A, 0 pts)
      ├─ Alice Williams (Answer: C, 0 pts)
      └─ ... (3 more)
```

## 🎨 Visual Elements

### Header Section
```
┌─────────────────────────────────────────────────────────┐
│ 📊 Item Analysis                                        │
│ Final Exam - Introduction to Psychology                 │
│                                                          │
│ [Total: 20] [Questions: 50] [Date: Nov 10, 2025]       │
│                                                          │
│ [◀ Back] [Cards|Table] [Export ▼]                      │
└─────────────────────────────────────────────────────────┘
```

### Legend Section
```
┌─────────────────────────────────────────────────────────┐
│ Analysis Legend                                          │
│                                                          │
│ Difficulty Index:                                        │
│ 🟢 Easy (≥80%)  🟡 Moderate (60-79%)  🔴 Difficult (<60%)│
│                                                          │
│ Discrimination Index:                                    │
│ ≥30%: Excellent | 20-29%: Good | 10-19%: Fair | <10%: Poor│
└─────────────────────────────────────────────────────────┘
```

### Question Card (Cards View)
```
┌─────────────────────────────────────────────────────────┐
│ Q1  Geography - Remember                                 │
│ What is the capital of France?                          │
│                                                          │
│ 🟡 75%        💎 25%                                     │
│ Moderate      Discrimination                             │
│                                                          │
│ Response Summary          Choice Distribution            │
│ ✅ Correct: 15 (75%)     A. London    → 3 (15%)        │
│ ❌ Incorrect: 5          B. Paris ✓   → 15 (75%)       │
│ ⏭️ Skipped: 0            C. Berlin    → 2 (10%)        │
│                          D. Madrid    → 0 (0%)          │
│                                                          │
│ ✅ Students with Correct Answers (15)                   │
│ ┌─────────────────────────────────────────────────────┐ │
│ │ John Doe        Answer: B    5 pts                  │ │
│ │ Jane Smith      Answer: B    5 pts                  │ │
│ │ ... (13 more)                                       │ │
│ └─────────────────────────────────────────────────────┘ │
│                                                          │
│ ❌ Students with Incorrect Answers (5)                  │
│ ┌─────────────────────────────────────────────────────┐ │
│ │ Bob Johnson     Answer: A    0 pts                  │ │
│ │ Alice Williams  Answer: C    0 pts                  │ │
│ │ ... (3 more)                                        │ │
│ └─────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────┘
```

### Table View
```
┌──────────────────────────────────────────────────────────────────────┐
│ Question │ Topic/Level │ Responses │ Difficulty │ Discrimination │ Actions │
├──────────┼─────────────┼───────────┼────────────┼────────────────┼─────────┤
│ Q1       │ Geography   │ ✅15 ❌5  │ 🟡 75%     │ 💎 25%         │ Details │
│ What is  │ Remember    │           │ Moderate   │                │         │
│ the...   │             │           │            │                │         │
├──────────┼─────────────┼───────────┼────────────┼────────────────┼─────────┤
│ Q2       │ History     │ ✅12 ❌8  │ 🟡 60%     │ 💎 30%         │ Details │
│ When did │ Remember    │           │ Moderate   │                │         │
│ World... │             │           │            │                │         │
└──────────┴─────────────┴───────────┴────────────┴────────────────┴─────────┘
```

## 🔧 Technical Implementation

### URL Routes
```python
# exams/urls.py
path('analysis/<int:exam_id>/', views.item_analysis, name='item_analysis')
path('analysis/<int:exam_id>/export/', views.export_item_analysis, name='export_item_analysis')
path('analysis/<int:exam_id>/export/pdf/', views.export_item_analysis_pdf, name='export_item_analysis_pdf')
```

### View Function
```python
@login_required
def item_analysis(request, exam_id):
    # Get exam (verify ownership)
    exam = get_object_or_404(Exam, id=exam_id, created_by=request.user)
    
    # Get completed attempts
    attempts = ExamAttempt.objects.filter(exam=exam, is_submitted=True)
    
    # Calculate metrics for each question
    for question in exam.exam_questions.all():
        # Calculate difficulty index
        # Calculate discrimination index
        # Get student lists
        # Analyze choices (MCQ)
    
    return render(request, 'exams/item_analysis.html', context)
```

### Template Structure
```html
{% extends 'accounts/instructor_base.html' %}

<!-- Header with summary stats -->
<!-- Legend section -->
<!-- View toggle (Cards/Table) -->

{% if view_mode == 'table' %}
    <!-- Table view -->
{% else %}
    <!-- Cards view (default) -->
    {% for item in analysis_data %}
        <!-- Question card -->
    {% endfor %}
{% endif %}
```

## 🎯 Key Insights You Can Get

### 1. Question Quality
```
High Difficulty + Low Discrimination = Poorly written question
Low Difficulty + High Discrimination = Too easy but good
High Difficulty + High Discrimination = Challenging and effective
```

### 2. Student Performance
```
Student consistently wrong on Topic X = Needs remediation
Student wrong on all "Apply" level = Needs practice with application
```

### 3. Distractor Effectiveness
```
All students avoid Distractor D = Not plausible, needs revision
Many students choose Distractor A = Good distractor, keep it
```

## 📈 Use Case Examples

### Example 1: Identify Struggling Students
```
Question 15: "Calculate the derivative of f(x) = x²"
❌ Incorrect: John, Jane, Bob (all answered "2x²")
→ Common misconception: multiplying instead of using power rule
→ Action: Schedule review session on derivatives
```

### Example 2: Improve Question Quality
```
Question 8: Difficulty 95%, Discrimination 3%
→ Almost everyone got it right
→ Question is too easy, doesn't differentiate ability
→ Action: Make question more challenging or remove
```

### Example 3: Review Distractors
```
Question 12: 
A. Correct answer (80%)
B. Never selected (0%)
C. Sometimes selected (15%)
D. Sometimes selected (5%)
→ Distractor B is not plausible
→ Action: Revise distractor B to be more attractive
```

## ✅ Success Criteria

Item Analysis is working correctly when:
- ✅ All questions show correct metrics
- ✅ Student lists are accurate
- ✅ Choice distribution adds up to 100%
- ✅ Exports contain all data
- ✅ View modes toggle properly
- ✅ Only exam creator can access

## 🚀 Quick Start Checklist

- [x] Routes configured in urls.py
- [x] Views implemented in views.py
- [x] Template created (item_analysis.html)
- [x] Sidebar navigation updated
- [x] Export functions working
- [x] Permissions enforced
- [x] Documentation created

---

**Status**: ✅ Fully Implemented and Ready to Use
**Last Updated**: November 10, 2025
