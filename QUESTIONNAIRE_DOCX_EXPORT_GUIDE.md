# Questionnaire DOCX Export Feature

## Overview
Added functionality to export exam questionnaires as Microsoft Word (DOCX) documents in addition to the existing PDF export option.

## Features

### What's Included in DOCX Export
The exported Word document contains:

1. **Header Section**
   - Exam title (large, bold, centered)
   - "Questionnaire" subtitle
   - Formatted metadata table with:
     - Exam Title
     - Created By (Instructor name)
     - Created Date
     - Passing Score
     - Description

2. **Instructions Section**
   - Numbered list of instructions for candidates
   - Includes passing score requirement

3. **Exam Specification Section** (if template exists)
   - Template name
   - Question Distribution table showing:
     - Topic
     - Bloom Level
     - Question Count
     - Total Points

4. **Questions Section**
   - All sample questions from the question bank
   - Proper formatting for different question types:
     - **Multiple Choice**: Options listed as (A), (B), (C), (D)
     - **True/False**: Options listed as (A) True, (B) False
     - **Short Answer**: Blank lines for student responses
     - **Long Answer**: More blank lines for detailed responses

5. **Footer**
   - Generation timestamp
   - Professional formatting

## How to Use

### Exporting a Questionnaire as DOCX

1. Navigate to **Instructor Portal → Generate Exam** (or view your recently generated exams)
2. Find the exam you want to export
3. Click the **three-dot menu (⋯)** in the Actions column
4. Select **"Export Questionnaire (DOCX)"**
5. The Word document will be downloaded automatically

### Available Export Formats

From the exam actions menu, you now have:
- **Print Questionnaire (PDF)** - PDF format (existing feature)
- **Export Questionnaire (DOCX)** - Word format (new feature)
- **Print Answer Key (PDF)** - Answer key in PDF format
- **View Answer Key** - View in browser
- **Delete** - Remove the exam

## Technical Details

### Implementation

**File Changes:**
- `exams/views.py`: Added `export_exam_questionnaire_docx()` function
- `exams/urls.py`: Added URL route for DOCX export
- `templates/exams/generate_exam.html`: Added menu option for DOCX export

**Dependencies:**
- `python-docx` (already in requirements.txt)

### Function Signature

```python
@login_required
def export_exam_questionnaire_docx(request, exam_id):
    """Export questionnaire as a Word document (DOCX format)"""
```

### File Naming Convention

Generated files follow the pattern:
```
{EXAM_TITLE}_Questionnaire_{YYYYMMDD}.docx
```

Example: `Final_Exam_Questionnaire_20251201.docx`

## Advantages of DOCX Format

1. **Editability**: Instructors can further customize the document
2. **Compatibility**: Opens in Microsoft Word, Google Docs, LibreOffice, etc.
3. **Professional Formatting**: Maintains professional appearance with styles and tables
4. **Easy Sharing**: Can be easily shared and printed
5. **Accessibility**: Better for users who prefer Word documents

## Supported Question Types

✅ Multiple Choice (MCQ)
✅ True/False (TF)
✅ Short Answer (SA)
✅ Long Answer (LA)

## User Experience

- One-click export from the exam management interface
- Professional formatting with proper styling
- Includes all necessary metadata and instructions
- Maintains exam specification and question distribution information
- Generated files are ready to print or further edit

## Security

- Only exam creators (instructors) can export their exams
- `@login_required` decorator ensures authentication
- Exam ownership verification with `created_by=request.user`
- File names are sanitized to prevent path traversal attacks

## Performance

- Efficient document generation using python-docx
- Minimal memory footprint using BytesIO buffer
- Fast generation even for large questionnaires

## Future Enhancements

Potential improvements could include:
- Customizable document templates
- Branding/logo insertion
- Custom instructions per exam
- Answer key inclusion option
- Export statistics alongside questions
- Batch export multiple exams

## Troubleshooting

**Issue**: "Export Questionnaire (DOCX)" option not appearing
- **Solution**: Ensure you're viewing exams you created (not other instructors' exams)
- Refresh the page (Ctrl+F5 or Cmd+Shift+R)

**Issue**: Downloaded file won't open
- **Solution**: Ensure you have a program to open .docx files (Word, Google Docs, LibreOffice)
- Try re-downloading the file

**Issue**: Formatting looks incorrect in Word
- **Solution**: This is usually due to missing fonts or display differences between systems
- The content is preserved correctly; try saving in different Word format if needed

## Support

For issues or feature requests related to DOCX export, please report:
- File location: `exams/views.py` - `export_exam_questionnaire_docx()` function
- Template location: `templates/exams/generate_exam.html`

## Changelog

**v1.0** (2025-12-01)
- Initial DOCX export functionality
- Support for all question types
- Professional formatting with metadata and instructions
- URL-based export without page reload
