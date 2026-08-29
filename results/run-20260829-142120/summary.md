# Parallel fix run

- **Candidates:** 3
- **Suites green:** 3/3
- **Unique patches:** 3

## [PASS] 1. Direct min/max swap in existing methods

- **Hypothesis:** The four methods (Student.highest_grade, Student.lowest_grade, GradeBook.get_highest_grade, GradeBook.get_lowest_grade) use min and max on opposite sides of their names. Swapping to the correct function in each method is the most precise, minimal-change fix.
- **Approach:** Edit student.py: change Student.highest_grade to use max() and Student.lowest_grade to use min(). Edit gradebook.py: change GradeBook.get_highest_grade to use max() and GradeBook.get_lowest_grade to use min(). No new functions or helpers are introduced; each method is fixed in isolation.
- **Turns used:** 3
- **Patch fingerprint:** `67a0d30a2c7e`
- **Diff size:** 42 lines → `candidate-1.diff`

```diff
diff --git a/gradebook.py b/gradebook.py
index d8e35f5..cc1110a 100644
--- a/gradebook.py
+++ b/gradebook.py
@@ -48,7 +48,7 @@ class GradeBook:
         if student is None or not student.grades:
             return None
 
-        return min(student.grades)  # BUG
+        return max(student.grades)
 
     def get_lowest_grade(self, student_id):
         student = self.get_student(student_id)
@@ -56,7 +56,7 @@ class GradeBook:
         if student is None or not student.grades:
             return None
 
-        return max(student.grades)  # BUG
+        return min(student.grades)
 
     def get_passing(self, student_id):
         student = self.get_student(student_id)
diff --git a/student.py b/student.py
index bd71139..cf28098 100644
--- a/student.py
+++ b/student.py
@@ -21,13 +21,13 @@ class Student:
         if not self.grades:
             return None
 
-        return min(self.grades)  # BUG
+        return max(self.grades)
 
     def lowest_grade(self):
         if not self.grades:
             return None
 
-        return max(self.grades)  # BUG
+        return min(self.grades)
 
     def grade_count(self):
         return len(self.grades)
```

## [PASS] 3. Replace min/max with sorted-based approach

- **Hypothesis:** Replace the existing min() and max() calls with a sorted() based approach that yields the same result but uses a different standard-library primitive. This changes the underlying algorithm without altering the method signatures or return behavior.
- **Approach:** In all four methods, replace min(grades) with sorted(grades)[-1] and max(grades) with sorted(grades)[0]. This uses a different standard-library approach (sorting) to achieve the same behavior, and the change is applied uniformly across student.py and gradebook.py.
- **Turns used:** 4
- **Patch fingerprint:** `893b246a7d1c`
- **Diff size:** 56 lines → `candidate-3.diff`

```diff
diff --git a/gradebook.py b/gradebook.py
index d8e35f5..b1be22e 100644
--- a/gradebook.py
+++ b/gradebook.py
@@ -48,7 +48,7 @@ class GradeBook:
         if student is None or not student.grades:
             return None
 
-        return min(student.grades)  # BUG
+        return sorted(student.grades)[-1]
 
     def get_lowest_grade(self, student_id):
         student = self.get_student(student_id)
@@ -56,7 +56,7 @@ class GradeBook:
         if student is None or not student.grades:
             return None
 
-        return max(student.grades)  # BUG
+        return sorted(student.grades)[0]
 
     def get_passing(self, student_id):
         student = self.get_student(student_id)
@@ -119,4 +119,4 @@ class GradeBook:
             for student in self.students.values()
             if student.grades
             and sum(student.grades) / len(student.grades) < 50
-        ]
\ No newline at end of file
+        ]
diff --git a/student.py b/student.py
index bd71139..3b67661 100644
--- a/student.py
+++ b/student.py
@@ -21,13 +21,13 @@ class Student:
         if not self.grades:
             return None
 
-        return min(self.grades)  # BUG
+        return sorted(self.grades)[-1]
 
     def lowest_grade(self):
         if not self.grades:
             return None
 
-        return max(self.grades)  # BUG
+        return sorted(self.grades)[0]
 
     def grade_count(self):
         return len(self.grades)
@@ -60,4 +60,4 @@ class Student:
             f"name={self.name!r}, "
             f"grades={self.grades}"
             f")"
-        )
\ No newline at end of file
+        )
```

## [PASS] 2. Introduce a shared single-pass extremes helper

- **Hypothesis:** Instead of fixing each method independently, refactor all four methods to delegate to a shared helper that computes both highest and lowest grades in a single pass. This eliminates the min/max swap entirely and makes the code more maintainable.
- **Approach:** Add a helper function (either as a module-level function or a static method on a base class) that takes a list of grades and returns both the maximum and minimum. Then refactor Student.highest_grade, Student.lowest_grade, GradeBook.get_highest_grade, and GradeBook.get_lowest_grade to call this helper, extracting the appropriate value from its return tuple.
- **Turns used:** 5
- **Patch fingerprint:** `6104a26e5717`
- **Diff size:** 78 lines → `candidate-2.diff`

```diff
diff --git a/gradebook.py b/gradebook.py
index d8e35f5..bbbaf20 100644
--- a/gradebook.py
+++ b/gradebook.py
@@ -1,4 +1,4 @@
-from student import Student
+from student import Student, _get_extremes
 
 
 class GradeBook:
@@ -48,7 +48,7 @@ class GradeBook:
         if student is None or not student.grades:
             return None
 
-        return min(student.grades)  # BUG
+        return _get_extremes(student.grades)[0]
 
     def get_lowest_grade(self, student_id):
         student = self.get_student(student_id)
@@ -56,7 +56,7 @@ class GradeBook:
         if student is None or not student.grades:
             return None
 
-        return max(student.grades)  # BUG
+        return _get_extremes(student.grades)[1]
 
     def get_passing(self, student_id):
         student = self.get_student(student_id)
@@ -119,4 +119,4 @@ class GradeBook:
             for student in self.students.values()
             if student.grades
             and sum(student.grades) / len(student.grades) < 50
-        ]
\ No newline at end of file
+        ]
diff --git a/student.py b/student.py
index bd71139..8c716e1 100644
--- a/student.py
+++ b/student.py
@@ -1,3 +1,15 @@
+def _get_extremes(grades):
+    if not grades:
+        return None, None
+    highest = lowest = grades[0]
+    for g in grades[1:]:
+        if g > highest:
+            highest = g
+        if g < lowest:
+            lowest = g
+    return highest, lowest
+
+
 class Student:
     def __init__(self, student_id, name):
         self.student_id = student_id
@@ -21,13 +33,13 @@ class Student:
         if not self.grades:
             return None
 
-        return min(self.grades)  # BUG
+        return _get_extremes(self.grades)[0]
 
     def lowest_grade(self):
         if not self.grades:
             return None
 
-        return max(self.grades)  # BUG
+        return _get_extremes(self.grades)[1]
 
     def grade_count(self):
         return len(self.grades)
@@ -60,4 +72,4 @@ class Student:
             f"name={self.name!r}, "
             f"grades={self.grades}"
             f")"
-        )
\ No newline at end of file
+        )
```
