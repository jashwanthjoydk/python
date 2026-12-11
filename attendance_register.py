"""Attendance Register - single-file, menu-driven program.

Run:  python attendance_register.py
Needs only the Python standard library.

Files created automatically in the same folder:
    students.csv    - roll number and name of each student
    attendance.csv  - date, roll_no, name, status (Present / Absent)
"""

import csv
import os
from datetime import datetime, date

DATA_FILE = "attendance.csv"
STUDENT_FILE = "students.csv"
FIELDS = ["date", "roll_no", "name", "status"]
VALID_STATUS = {"P": "Present", "A": "Absent"}
LOW_ATTENDANCE = 75.0  # % below which a student is flagged


# ---------------------------------------------------------------- data layer
def load_records(path=DATA_FILE):
    if not os.path.exists(path):
        return []
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def save_records(records, path=DATA_FILE):
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(records)


def load_students(path=STUDENT_FILE):
    if not os.path.exists(path):
        return {}
    with open(path, newline="", encoding="utf-8") as f:
        return {r["roll_no"]: r["name"] for r in csv.DictReader(f)}


def save_students(students, path=STUDENT_FILE):
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["roll_no", "name"])
        for roll in sorted(students):
            writer.writerow([roll, students[roll]])


def valid_date(text):
    try:
        return datetime.strptime(text.strip(), "%Y-%m-%d").strftime("%Y-%m-%d")
    except ValueError:
        return None


def valid_month(text):
    try:
        return datetime.strptime(text.strip(), "%Y-%m").strftime("%Y-%m")
    except ValueError:
        return None


def set_attendance(records, day, roll_no, name, status):
    """Add or update one student's attendance for a date."""
    for r in records:
        if r["date"] == day and r["roll_no"] == roll_no:
            r["status"] = status
            r["name"] = name
            return
    records.append({"date": day, "roll_no": roll_no,
                    "name": name, "status": status})


def filter_records(records, day=None, roll_no=None):
    result = [
        r for r in records
        if (day is None or r["date"] == day)
        and (roll_no is None or r["roll_no"].lower() == roll_no.lower())
    ]
    return sorted(result, key=lambda r: (r["date"], r["roll_no"]))


def monthly_summary(records, month):
    stats = {}
    for r in records:
        if not r["date"].startswith(month):
            continue
        s = stats.setdefault(r["roll_no"], {"roll_no": r["roll_no"],
                                            "name": r["name"],
                                            "present": 0, "absent": 0})
        if r["status"] == "Present":
            s["present"] += 1
        else:
            s["absent"] += 1
    summary = []
    for s in stats.values():
        s["total"] = s["present"] + s["absent"]
        s["percent"] = round(100 * s["present"] / s["total"], 1)
        summary.append(s)
    return sorted(summary, key=lambda s: s["roll_no"])


def export_summary(summary, month):
    path = f"summary_{month}.csv"
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["roll_no", "name", "present", "absent",
                         "total", "percent"])
        for s in summary:
            writer.writerow([s["roll_no"], s["name"], s["present"],
                             s["absent"], s["total"], s["percent"]])
    return path


# ------------------------------------------------------------- user interface
def ask_date(prompt):
    while True:
        text = input(f"{prompt} (YYYY-MM-DD, Enter = today): ").strip()
        if not text:
            return date.today().strftime("%Y-%m-%d")
        d = valid_date(text)
        if d:
            return d
        print("  Invalid date. Example: 2026-12-11")


def ask_month():
    while True:
        text = input("Month (YYYY-MM, Enter = this month): ").strip()
        if not text:
            return date.today().strftime("%Y-%m")
        m = valid_month(text)
        if m:
            return m
        print("  Invalid month. Example: 2026-12")


def print_table(rows):
    if not rows:
        print("  No records found.")
        return
    print(f"  {'Date':<12}{'Roll No':<12}{'Name':<22}{'Status'}")
    print("  " + "-" * 54)
    for r in rows:
        print(f"  {r['date']:<12}{r['roll_no']:<12}{r['name']:<22}{r['status']}")
    print(f"\n  Total records: {len(rows)}")


def add_student(students):
    roll = input("Roll number: ").strip().upper()
    name = input("Student name: ").strip().title()
    if not roll or not name:
        print("  Roll number and name cannot be empty.")
        return
    if roll in students:
        print("  That roll number already exists.")
        return
    students[roll] = name
    save_students(students)
    print(f"  Added {name} ({roll}).")


def mark_attendance(records, students):
    if not students:
        print("  No students yet. Add a student first (option 1).")
        return
    day = ask_date("Date")
    print(f"\n  Marking attendance for {day}")
    print("  (P = Present, A = Absent, S = Skip, Q = Quit)\n")
    for roll in sorted(students):
        name = students[roll]
        while True:
            choice = input(f"  {roll} - {name}: ").strip().upper()
            if choice in VALID_STATUS:
                set_attendance(records, day, roll, name, VALID_STATUS[choice])
                break
            if choice == "S":
                break
            if choice == "Q":
                save_records(records)
                print("  Saved. Stopped early.")
                return
            print("  Enter P, A, S or Q.")
    save_records(records)
    print("\n  Attendance saved.")


def view_records(records):
    print("\n  1. All records\n  2. By date\n  3. By student")
    choice = input("  Choose: ").strip()
    if choice == "2":
        print_table(filter_records(records, day=ask_date("Date")))
    elif choice == "3":
        roll = input("  Roll number: ").strip()
        rows = filter_records(records, roll_no=roll)
        print_table(rows)
        if rows:
            present = sum(1 for r in rows if r["status"] == "Present")
            print(f"  Attendance: {present}/{len(rows)} "
                  f"({100 * present / len(rows):.1f}%)")
    else:
        print_table(filter_records(records))


def show_summary(records, export=False):
    month = ask_month()
    summary = monthly_summary(records, month)
    if not summary:
        print(f"  No records for {month}.")
        return
    print(f"\n  Monthly summary for {month}")
    print(f"  {'Roll No':<12}{'Name':<22}{'Present':>8}{'Absent':>8}{'%':>8}")
    print("  " + "-" * 58)
    for s in summary:
        flag = "  <- low" if s["percent"] < LOW_ATTENDANCE else ""
        print(f"  {s['roll_no']:<12}{s['name']:<22}{s['present']:>8}"
              f"{s['absent']:>8}{s['percent']:>8.1f}{flag}")
    avg = sum(s["percent"] for s in summary) / len(summary)
    print(f"\n  Class average: {avg:.1f}%   "
          f"(students below {LOW_ATTENDANCE:.0f}% are flagged)")
    if export:
        print(f"  Exported to {export_summary(summary, month)}")


MENU = """
==============================
      ATTENDANCE REGISTER
==============================
 1. Add student
 2. Mark attendance
 3. View records
 4. Monthly summary
 5. Export monthly summary (CSV)
 6. Exit
"""


def main():
    while True:
        records = load_records()
        students = load_students()
        print(MENU)
        choice = input("Enter your choice (1-6): ").strip()
        if choice == "1":
            add_student(students)
        elif choice == "2":
            mark_attendance(records, students)
        elif choice == "3":
            view_records(records)
        elif choice == "4":
            show_summary(records)
        elif choice == "5":
            show_summary(records, export=True)
        elif choice == "6":
            print("Goodbye!")
            break
        else:
            print("  Please enter a number from 1 to 6.")


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\nGoodbye!")
