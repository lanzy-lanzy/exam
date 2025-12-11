# Token Generation User Guide

## Quick Start Guide for Instructors

### Accessing Token Generation
1. Log in to EXAMTOS as an instructor
2. Navigate to **Exams** → **Generate Tokens** from the sidebar
3. You'll see three methods for generating tokens

---

## Method 1: Generate by Course (Recommended for Course-Based Exams)

### When to Use
- You want to give an exam to all students in a specific course
- Students are enrolled through the course enrollment system
- You need to generate tokens for approved enrollments only

### Steps
1. **Select an exam** from the dropdown at the top
2. **Set token expiration** (default: 24 hours)
3. Click the **"By Course"** tab (green section)
4. **Select a course** from the dropdown
5. Click **"Generate Tokens for Course"**

### What Happens
- System finds all students with **approved enrollment** in the selected course
- Generates or updates tokens for each approved student
- Shows success message with count of tokens created/updated

### Example
```
Course: "Introduction to Criminology"
Approved Enrollments: 25 students
Result: 25 tokens generated
```

---

## Method 2: Generate by Class Code (Recommended for Section-Based Exams)

### When to Use
- You want to give an exam to all students in a specific class section
- Students have class codes assigned (e.g., "CS101-A", "MATH201-B")
- You need to generate tokens for a specific section

### Steps
1. **Select an exam** from the dropdown at the top
2. **Set token expiration** (default: 24 hours)
3. Click the **"By Class Code"** tab (purple section)
4. **Select a class code** from the dropdown
5. Click **"Generate Tokens for Class Code"**

### What Happens
- System finds all approved students with the selected class code
- Generates or updates tokens for each student
- Shows success message with count of tokens created/updated

### Example
```
Class Code: "CRIM101-A"
Students with this code: 30 students
Result: 30 tokens generated
```

---

## Method 3: Manual Selection (Recommended for Custom Groups)

### When to Use
- You want to select specific individual students
- You need to generate tokens for a custom group
- You want fine-grained control over who receives tokens

### Steps
1. **Select an exam** from the dropdown at the top
2. **Set token expiration** (default: 24 hours)
3. Click the **"Manual Selection"** tab (orange section)
4. **Use filters and search** to find students:
   - Filter by course
   - Filter by class code
   - Search by name or email
5. **Select students** using:
   - Individual checkboxes
   - "Select All" button
   - "Select Visible" button (after filtering)
   - "Invert" button
6. Click **"Generate Tokens for Selected"**

### What Happens
- System generates or updates tokens for each selected student
- Shows success message with count of tokens created/updated

### Example
```
Total students: 100
Filtered by course "Criminology": 30 students
Selected: 15 students
Result: 15 tokens generated
```

---

## Common Features

### Token Expiration
- Default: 24 hours
- Range: 1 to 720 hours (30 days)
- Tokens expire automatically after the set time
- Students cannot use expired tokens

### Existing Tokens Warning
- If students already have tokens for the selected exam, you'll see a yellow warning
- Generating new tokens will **update** existing ones (not create duplicates)
- The `is_used` flag is reset, allowing students to use the updated token

### Success Messages
- **Created**: New tokens generated for students
- **Updated**: Existing tokens refreshed with new expiration time
- **Mixed**: Some tokens created, some updated

---

## Tips and Best Practices

### 1. Choose the Right Method
- **By Course**: Best for regular course exams
- **By Class Code**: Best for section-specific exams
- **Manual Selection**: Best for makeup exams or special cases

### 2. Check Enrollments First
- For "By Course" method, ensure students are enrolled and approved
- For "By Class Code" method, verify students have correct class codes assigned

### 3. Set Appropriate Expiration
- Short exams: 24-48 hours
- Flexible scheduling: 3-7 days
- Long-term access: Up to 30 days

### 4. Verify Before Generating
- Check the existing tokens warning
- Review the student count in success messages
- Visit "View All Tokens" to see the complete list

### 5. Update Tokens When Needed
- If you need to extend expiration, just regenerate tokens
- The system will update existing tokens automatically
- Students can use the same token with the new expiration

---

## Troubleshooting

### "No students found in the selected course"
- **Cause**: No approved enrollments in the course
- **Solution**: Approve student enrollments first

### "No students found with class code"
- **Cause**: No students have that class code assigned
- **Solution**: Assign class codes to students in their profiles

### "Please select at least one student"
- **Cause**: No students selected in manual mode
- **Solution**: Check at least one student checkbox

### Tokens not appearing
- **Cause**: Form validation failed
- **Solution**: Ensure exam is selected and expiration is set

---

## Viewing Generated Tokens

After generating tokens, click **"View All Tokens"** to:
- See all tokens you've generated
- Filter by exam
- Copy tokens to share with students
- Delete individual tokens if needed
- Perform bulk operations

---

## Security Notes

- Tokens are UUID-based (highly secure)
- Each student gets a unique token per exam
- Tokens cannot be reused after exam submission
- Expired tokens are automatically rejected
- Only approved students can receive tokens

