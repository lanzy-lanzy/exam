# Quick Start Guide - Course Enrollment

## For Instructors

### Step 1: Create a Course
1. Navigate to **Courses** in the sidebar
2. Enter course title in the form
3. Click **Create Course**

### Step 2: Generate Class Code
1. Find your course in the list
2. Enter TTL in minutes (0 = no expiry)
3. Click **Generate Class Code**
4. **Share the 8-character code with your students**

### Step 3: Manage Enrollments
1. Click **Manage Enrollments** on your course
2. View pending requests in the table
3. Click **Approve** or **Reject** for each student
4. Approved students can now access course exams

### Step 4: Link Exams to Course (Optional)
1. When creating an exam, select the course
2. Only approved students can access these exams
3. Students still need exam tokens to start

---

## For Students

### Step 1: Register (If You Haven't Already)
1. Go to the registration page
2. Create your account (username, email, password)
3. You can log in immediately - no approval needed!

### Step 2: Get Class Code
- Ask your instructor for the 8-character class code
- Example: `ABC12345`

### Step 3: Join Course
1. Navigate to **Join Course** in the sidebar
2. Enter the class code (case-insensitive)
3. Click **Join Course**
4. Your enrollment request is submitted

### Step 4: Wait for Approval
1. Navigate to **My Enrollments** to check status
2. Status will show:
   - **⏳ Pending**: Waiting for instructor approval
   - **✓ Approved**: You can access course exams
   - **✗ Rejected**: Contact instructor

### Step 5: Access Exams
1. Once approved, you'll receive exam tokens from instructor
2. Enter the token to access the exam
3. Both enrollment approval AND valid token are required

---

## Common Questions

### Instructor FAQs

**Q: How long should I set the TTL?**
A: Use 0 for permanent codes, or set minutes for temporary access (e.g., 1440 = 24 hours)

**Q: Can I regenerate a class code?**
A: Yes, click "Regenerate" to create a new code. Old code becomes invalid.

**Q: What happens if I reject an enrollment?**
A: Student can see rejection status but cannot access course exams.

**Q: Can I approve a rejected enrollment later?**
A: Currently no, student would need to request enrollment again.

### Student FAQs

**Q: My class code isn't working**
A: Check that:
- Code is entered correctly (8 characters)
- Code hasn't expired
- You're using the latest code from instructor

**Q: How long does approval take?**
A: Depends on instructor. Check "My Enrollments" for status updates.

**Q: I have a token but can't access the exam**
A: You need BOTH:
- Approved enrollment in the course
- Valid exam token

**Q: Can I join multiple courses?**
A: Yes, use different class codes for each course.

---

## Quick Reference

### URLs
- **Instructor Courses**: `/exams/courses/`
- **Join Course**: `/exams/join-course/`
- **My Enrollments**: `/exams/my-enrollments/`

### Class Code Format
- **Length**: 8 characters
- **Characters**: Uppercase letters (A-Z) and digits (0-9)
- **Example**: `XY7K9M2P`
- **Case**: Insensitive (xy7k9m2p works too)

### Status Meanings
- **Pending**: Request submitted, waiting for instructor
- **Approved**: Can access course exams (with token)
- **Rejected**: Cannot access course exams

---

## Troubleshooting

### "Invalid class code"
- Double-check the code with instructor
- Ensure no extra spaces
- Try copying and pasting

### "This class code has expired"
- Ask instructor for new code
- Instructor needs to regenerate

### "You must be enrolled in this course"
- Check enrollment status in "My Enrollments"
- Wait for instructor approval
- Contact instructor if rejected

### "Your enrollment is pending"
- Wait for instructor to approve
- Check back later
- Contact instructor if urgent

---

## Best Practices

### For Instructors
✅ Generate codes with appropriate TTL
✅ Review enrollment requests promptly
✅ Communicate approval status to students
✅ Link exams to courses for better organization
✅ Keep track of which students are approved

### For Students
✅ Request enrollment early
✅ Check enrollment status regularly
✅ Keep class codes confidential
✅ Contact instructor if issues arise
✅ Ensure enrollment is approved before exam day

---

## Support

For detailed documentation, see:
- [COURSE_ENROLLMENT_GUIDE.md](COURSE_ENROLLMENT_GUIDE.md) - Complete feature guide
- [README.md](README.md) - Main project documentation
- [IMPLEMENTATION_SUMMARY.md](IMPLEMENTATION_SUMMARY.md) - Technical details
