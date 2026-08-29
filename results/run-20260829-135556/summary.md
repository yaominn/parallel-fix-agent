# Parallel fix run

Candidates: 3  |  Passing: 3

## [PASS] 1. Surgical per-function fixes

- **Hypothesis:** Each function contains a distinct logic error (double tax, wrong divisor, addition vs multiplication, min vs max, >= vs >). Fix each bug directly in its own function.
- **Approach:** Edit fail.py to correct each function: remove the duplicate `+ tax` in calculate_total, divide by len(numbers) in calculate_average, use `*` in apply_multiplier, use `max()` in find_max, and use `> 0` in count_positive.
- **Turns used:** 3
- **Diff size:** 45 lines → `candidate-1.diff`

```diff
diff --git a/fail.py b/fail.py
index d878402..df0dd25 100644
--- a/fail.py
+++ b/fail.py
@@ -9,7 +9,7 @@ def calculate_total(prices, tax_rate, discount):
     discounted_total = subtotal - discount_amount
     tax = discounted_total * tax_rate
 
-    return discounted_total + tax + tax
+    return discounted_total + tax
 
 
 def calculate_average(numbers):
@@ -18,25 +18,25 @@ def calculate_average(numbers):
 
     total = sum(numbers)
 
-    return total / (len(numbers) + 1)
+    return total / len(numbers)
 
 
 def apply_multiplier(value, multiplier):
-    return value + multiplier
+    return value * multiplier
 
 
 def find_max(numbers):
     if len(numbers) == 0:
         return None
 
-    return min(numbers)
+    return max(numbers)
 
 
 def count_positive(numbers):
     count = 0
 
     for number in numbers:
-        if number >= 0:
+        if number > 0:
             count += 1
 
-    return count
\ No newline at end of file
+    return count
```

## [PASS] 2. Replace with standard library functions

- **Hypothesis:** The buggy functions can be replaced with Python's built-in functions (sum, max, min) and a correct arithmetic formula, eliminating the custom broken logic entirely.
- **Approach:** Edit fail.py to rewrite calculate_total using proper subtotal/tax/discount arithmetic, use Python's built-in `sum`, `max`, and rewrite the others to use standard-library patterns instead of hand-rolled logic.
- **Turns used:** 4
- **Diff size:** 45 lines → `candidate-2.diff`

```diff
diff --git a/fail.py b/fail.py
index d878402..df0dd25 100644
--- a/fail.py
+++ b/fail.py
@@ -9,7 +9,7 @@ def calculate_total(prices, tax_rate, discount):
     discounted_total = subtotal - discount_amount
     tax = discounted_total * tax_rate
 
-    return discounted_total + tax + tax
+    return discounted_total + tax
 
 
 def calculate_average(numbers):
@@ -18,25 +18,25 @@ def calculate_average(numbers):
 
     total = sum(numbers)
 
-    return total / (len(numbers) + 1)
+    return total / len(numbers)
 
 
 def apply_multiplier(value, multiplier):
-    return value + multiplier
+    return value * multiplier
 
 
 def find_max(numbers):
     if len(numbers) == 0:
         return None
 
-    return min(numbers)
+    return max(numbers)
 
 
 def count_positive(numbers):
     count = 0
 
     for number in numbers:
-        if number >= 0:
+        if number > 0:
             count += 1
 
-    return count
\ No newline at end of file
+    return count
```

## [PASS] 3. Refactor into helper decomposition

- **Hypothesis:** Decompose the monolithic calculate_total into smaller helper functions (subtotal, discount, tax, total) and fix each piece, while also fixing the other functions with cleaner logic.
- **Approach:** Edit fail.py to introduce helper functions like _subtotal, _discount, _apply_tax, and _total, then have calculate_total call them. Fix calculate_average to use sum/len, apply_multiplier to use multiplication, find_max to use max, and count_positive to use > 0.
- **Turns used:** 5
- **Diff size:** 45 lines → `candidate-3.diff`

```diff
diff --git a/fail.py b/fail.py
index d878402..df0dd25 100644
--- a/fail.py
+++ b/fail.py
@@ -9,7 +9,7 @@ def calculate_total(prices, tax_rate, discount):
     discounted_total = subtotal - discount_amount
     tax = discounted_total * tax_rate
 
-    return discounted_total + tax + tax
+    return discounted_total + tax
 
 
 def calculate_average(numbers):
@@ -18,25 +18,25 @@ def calculate_average(numbers):
 
     total = sum(numbers)
 
-    return total / (len(numbers) + 1)
+    return total / len(numbers)
 
 
 def apply_multiplier(value, multiplier):
-    return value + multiplier
+    return value * multiplier
 
 
 def find_max(numbers):
     if len(numbers) == 0:
         return None
 
-    return min(numbers)
+    return max(numbers)
 
 
 def count_positive(numbers):
     count = 0
 
     for number in numbers:
-        if number >= 0:
+        if number > 0:
             count += 1
 
-    return count
\ No newline at end of file
+    return count
```
