# Exams Overview

This course includes **three practical exams** throughout the semester. All exams are hands-on practical exercises, not multiple-choice or theoretical questions.

## 📅 Exam Schedule

| **Exam**   | **Week** | **Session** | **Coverage**    | **Duration** | **Submission**   | **Weight** |
| ---------- | -------- | ----------- | --------------- | ------------ | ---------------- | ---------- |
| **Exam 1** | Week 6   | Session 2   | Modules 1, 3, 4 | 90 minutes   | ZIP file, Canvas | 15%        |
| **Exam 2** | Week 11  | Session 2   | Modules 4-6     | 90 minutes   | ZIP file, Canvas | 15%        |
| **Exam 3** | Week 16  | Session 2   | Modules 7-9     | 100 minutes  | Files, Canvas    | 15%        |

Exams 1 and 2 are **90 minutes**; Exam 3 is **100 minutes**, 90 of work plus 10 to review or recover from a setback. All three are taken inside a 2-hour class session; the time left over is deliberate slack, not exam time.

**Total Exam Weight**: 45% of final grade

> Each exam's full statement, exercises and rubric are published in the corresponding **Canvas assignment**, not in this repository. The details below are a preview so you know what to prepare for.

---

## 🎯 Exam Format

### What to Expect

All exams follow a similar structure:

1. **Problem Description**: Real-world scenario or application
2. **Requirements**: What you need to implement/test
3. **Deliverables**: Code, tests, documentation
4. **Evaluation Criteria**: How you'll be graded

### Exam Environment

- **In-person**: All exams are taken in the classroom
- **Open resources**: You may use:
  - Course materials
  - Official documentation
  - Your own notes
  - Internet for documentation lookup
  - GitHub Copilot (if configured)
- **No collaboration**: Individual work only
- **Your machine**: Use your own laptop with pre-configured environment

### What You Can Bring

✅ **Allowed**:

- Your laptop with development environment set up
- Course materials (digital or printed)
- Your own notes and code from exercises
- Access to official documentation websites

❌ **Not Allowed**:

- Communication with other students
- Using someone else's solutions
- Asking for help during the exam
- Sharing code or answers

---

## 📋 Exam Details

### Exam 1: Git, Static Testing & Black Box Testing

**Week 6, Session 2 — 90 minutes — 3 exercises, 100 points**

**Coverage**:

- Git: branching, merge conflicts, Conventional Commits (25%)
- Static testing: pre-commit and linter configuration, fixing findings (30%)
- Black box test design: EP, BVA, decision tables, state transition (45%)

**Sample Tasks**:

- Build a local repository, produce a merge conflict and resolve it
- Write commit messages with the correct Conventional Commits type
- Configure `.pre-commit-config.yaml` and a linter config
- Take a module from a failing lint score to a clean one, without silencing checks
- Design equivalence partitions, boundary values, a decision table and state transition test cases from a written specification

**Note**: in Exam 1 you **design and document** tests; you do not write automated tests. Choose Python **or** JavaScript and use it throughout. You deliver a ZIP file on Canvas, not a repository URL.

---

### Exam 2: White Box Testing & TDD

**Week 11, Session 2 — 90 minutes — 2 exercises, 100 points**

**Coverage**:

- White box testing: coverage, mocks and finding defects (55%)
- TDD: implementing a new rule test by test (45%)

**Sample Tasks**:

- Map the decisions of a module and reach 100% statement and branch coverage
- Replace an external service with mocks and check how it is called
- Find defects that full coverage alone does not reveal, and mark them as known failures
- Implement a rule with TDD, one red `test:` commit and one green `feat:` commit per requirement

---

### Exam 3: Data-Driven, System & Performance Testing

**Week 16, Session 2 — 100 minutes — 3 exercises, 100 points**

**Coverage**:

- System testing: BDD scenarios, Page Object Model and E2E tests with Selenium or Playwright (45%)
- Data-driven testing: a parameterized test that reads its cases from a CSV file (25%)
- Performance testing with JMeter, against a server that runs on your own machine (30%)

**Sample Tasks**:

- Write a `.feature` file with a `Scenario Outline` and automate it with Behave or Cucumber-js
- Keep every locator in page objects and use explicit waits instead of fixed sleeps
- Generate one test case per row of a data file and add rows of your own
- Build a JMeter plan with a CSV Data Set Config and assertions, run it from the command line and compare a baseline run with a load run against an SLA

---

## 🎓 Preparation Tips

### Before the Exam

1. **Review all module materials** - Theory and exercises
2. **Practice exercises** - Complete all practice problems
3. **Set up your environment** - Ensure all tools work
4. **Review homework solutions** - Understand your mistakes
5. **Create a cheat sheet** - Quick reference for commands/syntax
6. **Sleep well** - Be rested and alert

### During the Exam

1. **Read everything first** - Understand all requirements before coding
2. **Start with what you know** - Don't get stuck on one problem
3. **Manage your time** - follow the time budget in the exam statement; it is shorter than you think
4. **Test your code** - Make sure it runs before submitting
5. **Comment your code** - Explain your thinking
6. **Submit early** - Don't wait until the last second

### Common Mistakes to Avoid

- ❌ Not reading instructions carefully
- ❌ Spending too much time on one problem
- ❌ Not testing your code before submission
- ❌ Zipping the wrong folder, or leaving out a hidden folder such as `.git/` when the exam asks for it
- ❌ Not including required files or documentation
- ❌ Leaving code in broken state

---

## 📤 Submission Requirements

Submission differs by exam. The exact file names, folder structure and checklist are in the Canvas assignment — follow that, not a generic rule.

### Exam 1 — ZIP file on Canvas

- One folder named after you, containing one subfolder per exercise
- Zipped and uploaded to the Canvas assignment; **no repository URL**
- The Git exercise requires the hidden `.git/` folder to be inside the ZIP
- Evidence files (linter and Git output) included as specified in the statement

### Exam 2 — ZIP file on Canvas

- One folder named after you, containing one subfolder per exercise, zipped and uploaded to the Canvas assignment;
  **no repository URL**
- The TDD exercise is a local Git repository: its hidden `.git/` folder must be inside the ZIP, because the history
  is graded commit by commit
- Evidence files (coverage output and `git log`) included as specified in the statement
- No `node_modules/` in the ZIP

### Exam 3 — exercise files on Canvas

- One file per exercise, uploaded to the Canvas assignment; **no repository URL and no Git repository**
- An exercise with more than one file goes in a ZIP of its own
- Evidence files (test runs, JMeter results and report) included as specified in the statement
- No `node_modules/`, virtual environments or downloaded browsers in the ZIPs

---

## 🎯 Grading Criteria

**The authoritative rubric is the one published with each exam in Canvas**, broken down per exercise. Exam 1, for example, is graded with a per-criterion rubric inside each of its three exercises, and it does not use the breakdown below — it has no code to run and no automated tests to write.

Exams 2 and 3 work the same way: each exercise has its own criteria and points in the statement. Across them, these
are the things that earn the points:

- **Tests that check what the specification says**, with the exact expected values, not just that the code runs
- **Tests that pass when run**, with the evidence the statement asks for
- **Clean structure**: no duplicated logic, clear names, and the separation the exam asks for (for example, page
  objects in Exam 3)
- **The required files and documentation**, named and placed as the statement says

---

## 🔧 Technical Setup Checklist

Before each exam, ensure you have:

### For All Exams

- [ ] Git installed and configured (Exams 1 and 2)
- [ ] Code editor (VS Code recommended)
- [ ] Internet connection

### For Exam 1

- [ ] Pylint (Python) or ESLint (JavaScript) installed and runnable from the command line
- [ ] A tool that can create a ZIP **including hidden folders** like `.git/`
- [ ] Practice resolving a merge conflict from the command line

You do **not** need to install or run pre-commit for Exam 1: the configuration file is graded by inspection.

### For Exam 2

- [ ] pytest and Jest installed
- [ ] Coverage tools configured
- [ ] Familiar with TDD workflow

### For Exam 3

- [ ] Selenium or Playwright set up
- [ ] JMeter 5.6 installed, with Java
- [ ] Python 3: the Exam 3 server needs it even if you work in JavaScript
- [ ] Behave (Python) or Cucumber (JS) configured
- [ ] WebDriver downloaded

---

## ❓ Frequently Asked Questions

**Q: Can I use Google during the exam?**
A: Yes, for looking up documentation and syntax. No copying solutions.

**Q: What if my code doesn't work perfectly?**
A: Partial credit is given. Show your work and reasoning.

**Q: Can I ask questions during the exam?**
A: Only clarifying questions about requirements. No technical help.

**Q: What if I finish early?**
A: Review your work, improve code quality, add comments, enhance tests.

**Q: What happens if I miss an exam?**
A: Make-up exams only for documented emergencies. Contact instructor ASAP.

**Q: Can I use old homework code?**
A: Yes, if it's your own work and helps solve the exam problems.

**Q: How much is each question worth?**
A: Point distribution is specified in each exam. Budget time accordingly.

---

## 📚 Additional Resources

Exam specifications and practice materials will be provided closer to exam dates.

---

**Good luck on your exams!** Remember: these are practical assessments of real-world skills. Focus on demonstrating what you've learned. 🎯
