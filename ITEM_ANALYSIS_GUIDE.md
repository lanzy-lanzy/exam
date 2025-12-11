# Item Analysis Feature Guide

## Overview
The Item Analysis feature provides detailed statistical analysis of exam questions, helping instructors identify which questions are effective and which students answered correctly or incorrectly.

## Features

### 1. **Question Performance Metrics**
- **Difficulty Index**: Percentage of students who answered correctly
  - Easy: ≥80% correct
  - Moderate: 60-79% correct
  - Difficult: <60% correct

- **Discrimination Index**: Measures how well a question differentiates between high and low performers
  - ≥30%: Excellent discrimination
  - 20-29%: Good discrimination
  - 10-19%: Fair discrimination
  - <10%: Poor discrimination

### 2. **Student-Level Analysis**
For each question, you can see:
- **Students who answered correctly** with their names and answers
- **Students who answered incorrectly** with their names and answers
- Points awarded for each student
- Answer choices selected (for MCQ questions)

### 3. **Choice Distribution (MCQ)**
For multiple-choice questions:
- Count and percentage for each choice
- Visual indication of correct answer
- Identification of most selected distractor

### 4. **Export Options**
- **CSV**: Spreadsheet format for further analysis
- **JSON**: Structured data for programmatic use
- **PDF Report**: Professional formatted report with charts

## How to Access

### Method 1: From Submissions Page
1. Log in as an instructor
2. Navigate to **Assessment > Submissions** in the sidebar
3. Click on an exam to view all submissions
4. Click the **"Item Analysis"** button in the header

### Method 2: Direct URL
- Navigate to: `/exams/analysis/<exam_id>/`
- Replace `<exam_id>` with your exam's ID

### Method 3: From Sidebar
1. Click **Assessment > Item Analysis** in the sidebar
2. This takes you to the submissions list
3. Select an exam to view its item analysis

## View Modes

### Cards View (Default)
- Detailed card for each question
- Shows full question text
- Response summary with visual indicators
- Choice distribution for MCQ
- Lists of students who answered correctly/incorrectly
- Expandable sections for better readability

### Table View
- Compact tabular format
- Quick overview of all questions
- Sortable columns
- Ideal for comparing multiple questions
- "View Details" button for each question

Toggle between views using the buttons in the header.

## Understanding the Data

### Response Summary
```
Correct Answers: 15 (75%)
Incorrect Answers: 5
Unanswered: 0
```

### Choice Distribution Example (MCQ)
```
A. Option 1    →  3 students (15%)
B. Option 2    →  15 students (75%) ✓ Correct
C. Option 3    →  2 students (10%)
D. Option 4    →  0 students (0%)
```

### Student Performance Lists
**Correct Answers:**
- John Doe (Answer: B, 5 pts)
- Jane Smith (Answer: B, 5 pts)
- ...

**Incorrect Answers:**
- Bob Johnson (Answer: A, 0 pts)
- Alice Williams (Answer: C, 0 pts)
- ...

## Use Cases

### 1. Identify Problematic Questions
Questions with:
- Very low difficulty index (<40%) may be too hard or poorly worded
- Very high difficulty index (>95%) may be too easy
- Low discrimination index may not effectively differentiate student ability

### 2. Review Distractors (MCQ)
- Check if all distractors are being selected
- Identify if one distractor is too attractive
- Ensure correct answer is not too obvious

### 3. Student Remediation
- Identify students who struggled with specific topics
- Target review sessions based on common mistakes
- Provide personalized feedback

### 4. Exam Improvement
- Refine questions for future exams
- Balance difficulty across topics
- Ensure fair assessment

## Export Formats

### CSV Export
- Includes all metrics in spreadsheet format
- Choice distribution data
- Easy to import into Excel or Google Sheets
- Suitable for statistical analysis

### JSON Export
- Structured data format
- Includes complete analysis data
- Suitable for programmatic processing
- Can be imported into other systems

### PDF Report
- Professional formatted document
- Includes charts and visualizations
- Summary statistics
- Question-by-question breakdown
- Ready to share with stakeholders

## Requirements

### For Item Analysis to Work:
1. **Exam must have completed attempts**
   - At least one student must have submitted the exam
   - Incomplete attempts are not included

2. **Questions must be graded**
   - MCQ and True/False are auto-graded
   - Short/Long answer must be manually graded

3. **Sufficient sample size**
   - Discrimination index requires at least 10 attempts
   - More attempts = more reliable statistics

## Tips for Best Results

1. **Wait for all submissions** before running analysis
2. **Grade all subjective questions** first
3. **Review outliers** - questions with unusual statistics
4. **Compare across exams** to track question quality over time
5. **Use discrimination index** to identify questions that need revision

## Technical Details

### Routes
- Item Analysis View: `exams:item_analysis`
- CSV Export: `exams:export_item_analysis?format=csv`
- JSON Export: `exams:export_item_analysis?format=json`
- PDF Export: `exams:export_item_analysis_pdf`

### Permissions
- Only exam creators can view item analysis
- Instructors can only see analysis for their own exams
- Students cannot access item analysis

### Performance
- Analysis is computed on-demand
- Large exams (>100 attempts) may take a few seconds
- Export operations are optimized for large datasets

## Troubleshooting

### "No Analysis Data Available"
- Ensure exam has completed attempts
- Check that attempts are marked as submitted
- Verify questions are properly graded

### Missing Discrimination Index
- Requires at least 10 completed attempts
- Shows "N/A" for smaller sample sizes

### Export Not Working
- Check browser popup blocker
- Ensure sufficient permissions
- Try different export format

## Future Enhancements

Planned features:
- Real-time analysis updates
- Comparative analysis across multiple exams
- Question bank integration
- Automated question quality scoring
- Student performance trends

## Support

For issues or questions:
1. Check this guide first
2. Review exam submission data
3. Verify all attempts are properly submitted
4. Contact system administrator if problems persist
