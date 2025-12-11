# Questionnaire Export Options Comparison

## Available Export Formats

### Before (Previous Implementation)
```
Exam Actions Menu:
├── Submissions (button)
├── Tokens (button)
└── More Actions (dropdown)
    ├── Print Questionnaire (PDF)
    ├── Print Answer Key (PDF)
    ├── View Answer Key
    └── Delete
```

### After (With DOCX Export)
```
Exam Actions Menu:
├── Submissions (button)
├── Tokens (button)
└── More Actions (dropdown)
    ├── Print Questionnaire (PDF)
    ├── Export Questionnaire (DOCX) ← NEW
    ├── Print Answer Key (PDF)
    ├── View Answer Key
    └── Delete
```

## Format Comparison Table

| Feature | PDF | DOCX | Notes |
|---------|-----|------|-------|
| **File Size** | Medium | Small | DOCX is typically more compact |
| **Editability** | No | Yes | DOCX can be edited in Word, Docs, etc. |
| **Professional Formatting** | Yes | Yes | Both include proper styling |
| **Metadata Included** | Yes | Yes | Title, author, date, etc. |
| **Specifications Table** | Yes | Yes | Question distribution included |
| **Sample Questions** | Yes | Yes | All questions included |
| **Print Quality** | Excellent | Good | PDF optimized for printing |
| **Software Requirement** | PDF reader | Word/Docs/LibreOffice |  |
| **Online Sharing** | Good | Better | DOCX more universally editable |
| **Use Case** | Final print-ready version | Editing, sharing, collaboration |

## When to Use Each Format

### Use **PDF** When:
- You want a final, print-ready version
- You need to preserve exact formatting
- You want to ensure the document can't be accidentally modified
- You're creating an archive copy
- You're printing for physical distribution

### Use **DOCX** When:
- You need to make further edits
- You want to add additional content
- You're collaborating with others
- You need to customize the template
- You want maximum compatibility with office software
- You're sharing digitally for review

## Technical Comparison

### PDF Export
```
Location: exams/views.py - print_exam_pdf()
Library: ReportLab
Format: application/pdf
Features:
  - High-quality rendering
  - Precise layout control
  - Logos and images support
  - Professional styling
Output: Static, read-only file
```

### DOCX Export
```
Location: exams/views.py - export_exam_questionnaire_docx()
Library: python-docx
Format: application/vnd.openxmlformats-officedocument.wordprocessingml.document
Features:
  - Full editability
  - Table support
  - Numbered/bulleted lists
  - Heading styles
  - Easy customization
Output: Editable, modifiable file
```

## File Naming

Both formats follow the same naming pattern:
```
{EXAM_TITLE}_Questionnaire_{YYYYMMDD}.{FORMAT}
```

Examples:
- `Final_Exam_Questionnaire_20251201.pdf`
- `Final_Exam_Questionnaire_20251201.docx`

## Download Workflow

Both exports use the same workflow:
1. Click the exam's three-dot menu
2. Select the desired format
3. File downloads automatically
4. File is saved to your Downloads folder

## Content Included in Both Formats

Both PDF and DOCX exports include:

✓ Exam title and metadata
✓ Creation date and instructor name
✓ Passing score requirement
✓ Exam description
✓ Instructions for candidates
✓ Exam specification and template info
✓ Question distribution table
✓ All sample questions
✓ Proper formatting by question type
✓ Professional styling

## Answer Key Options

For answer keys, only PDF is available:
- **Print Answer Key (PDF)**
- **View Answer Key** (browser)

DOCX format could be added for answer keys in future updates.

## Feature Request Suggestions

If you'd like to see:
- [ ] DOCX export for answer keys
- [ ] Custom DOCX templates
- [ ] Branded header/footer in DOCX
- [ ] Images/logos in DOCX export
- [ ] Batch export multiple exams

Please let your system administrator know!

## Compatibility Matrix

### PDF
- ✓ All browsers can preview
- ✓ All operating systems
- ✓ Adobe Reader, Chrome, Safari, Firefox
- ✓ Mobile friendly

### DOCX
- ✓ Microsoft Word 2007+
- ✓ Google Docs (online & offline)
- ✓ LibreOffice (free, open-source)
- ✓ Apple Pages
- ✓ Online editors (Office 365, etc.)
- ✓ Mobile apps (Word app, Docs app)

## Best Practices

1. **Always keep a backup** of your original exam in the system
2. **Use PDF** for archival and final print versions
3. **Use DOCX** when you need to make changes or share for editing
4. **Test printing** from both formats before distribution
5. **Share DOCX** with colleagues if they need to review/edit
6. **Archive PDFs** for record-keeping

## Migration Notes

If you had previously exported questionnaires using only PDF:
- All existing PDF exports remain unchanged
- New DOCX export option is now available
- Both use identical content and structure
- Choose based on your workflow needs
