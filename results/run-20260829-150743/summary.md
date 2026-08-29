# Parallel fix run

- **Candidates:** 3
- **Suites green:** 2/3
- **Unique patches:** 3

## [PASS] 1. Direct bug fixes

- **Hypothesis:** Each function has a small arithmetic or logic error. Fixing the specific bug in each function body will make the tests pass with minimal change.
- **Approach:** Edit geometry.py: change circle_area to use pi*r*r, rectangle_perimeter to 2*(w+h), triangle_area to base*height/2. Edit text_utils.py: use text.split() for word_count, reverse word order properly, strip spaces and lower-case for palindrome. Edit stats.py: complete the even-length median case. Edit inventory.py: implement remove_item to decrement quantity and drop zero entries, implement total_value as sum of qty*price, item_count as len(items).
- **Turns used:** 3
- **Patch fingerprint:** `ae4ca5ba9ef4`
- **Diff size:** 84 lines → `candidate-1.diff`

```diff
diff --git a/geometry.py b/geometry.py
index 49b41c3..606d405 100644
--- a/geometry.py
+++ b/geometry.py
@@ -5,14 +5,14 @@ import math
 
 def circle_area(radius):
     """Area of a circle."""
-    return 2 * math.pi * radius
+    return math.pi * radius * radius
 
 
 def rectangle_perimeter(width, height):
     """Perimeter of a rectangle."""
-    return width * height
+    return 2 * (width + height)
 
 
 def triangle_area(base, height):
     """Area of a triangle."""
-    return base * height
+    return base * height / 2
diff --git a/inventory.py b/inventory.py
index 8b72b42..4f2b2c1 100644
--- a/inventory.py
+++ b/inventory.py
@@ -21,12 +21,18 @@ class Inventory:
         Drop the entry entirely once its quantity reaches zero. Raise KeyError if
         the name is unknown, ValueError if there is not enough stock.
         """
-        raise NotImplementedError
+        if name not in self.items:
+            raise KeyError(name)
+        if self.items[name]["quantity"] < quantity:
+            raise ValueError("Not enough stock")
+        self.items[name]["quantity"] -= quantity
+        if self.items[name]["quantity"] == 0:
+            del self.items[name]
 
     def total_value(self):
         """Sum of quantity * unit_price across all items."""
-        raise NotImplementedError
+        return sum(item["quantity"] * item["unit_price"] for item in self.items.values())
 
     def item_count(self):
         """Number of distinct item names currently held."""
-        raise NotImplementedError
+        return len(self.items)
diff --git a/stats.py b/stats.py
index 7bf15fa..10040a8 100644
--- a/stats.py
+++ b/stats.py
@@ -8,7 +8,7 @@ def mean(numbers):
     return sum(numbers) / len(numbers)
 
 
-def median(numbers)
+def median(numbers):
     """Middle value; average of the middle two when the count is even."""
     ordered = sorted(numbers)
     midpoint = len(ordered) // 2
diff --git a/text_utils.py b/text_utils.py
index c069bbf..65bf1ca 100644
--- a/text_utils.py
+++ b/text_utils.py
@@ -3,14 +3,15 @@
 
 def word_count(text):
     """Number of whitespace-separated words."""
-    return len(text)
+    return len(text.split())
 
 
 def reverse_words(text):
     """Reverse the ORDER of the words, not the characters."""
-    return text[::-1]
+    return " ".join(text.split()[::-1])
 
 
 def is_palindrome(text):
     """True if text reads the same backwards, ignoring case and spaces."""
-    return text == text[::-1]
+    cleaned = text.lower().replace(" ", "")
+    return cleaned == cleaned[::-1]
```

## [PASS] 2. Idiomatic Python rewrite

- **Hypothesis:** The current implementations are non-standard. Rewriting with Python idioms (split, Counter, proper math) is more maintainable and matches expected behavior.
- **Approach:** Rewrite geometry.py using math.pi correctly and standard formulas. Rewrite text_utils.py using str.split() for word operations, str.strip().split() for palindrome. Rewrite stats.py using collections.Counter.most_common(1) for mode and proper sorted indexing for median. Rewrite inventory.py using dict comprehension and sum() for total_value, len() for item_count, and manual dict manipulation for remove_item.
- **Turns used:** 5
- **Patch fingerprint:** `bf39f95b6c38`
- **Diff size:** 87 lines → `candidate-2.diff`

```diff
diff --git a/geometry.py b/geometry.py
index 49b41c3..b2169d7 100644
--- a/geometry.py
+++ b/geometry.py
@@ -5,14 +5,14 @@ import math
 
 def circle_area(radius):
     """Area of a circle."""
-    return 2 * math.pi * radius
+    return math.pi * radius ** 2
 
 
 def rectangle_perimeter(width, height):
     """Perimeter of a rectangle."""
-    return width * height
+    return 2 * (width + height)
 
 
 def triangle_area(base, height):
     """Area of a triangle."""
-    return base * height
+    return 0.5 * base * height
diff --git a/inventory.py b/inventory.py
index 8b72b42..1de728a 100644
--- a/inventory.py
+++ b/inventory.py
@@ -21,12 +21,20 @@ class Inventory:
         Drop the entry entirely once its quantity reaches zero. Raise KeyError if
         the name is unknown, ValueError if there is not enough stock.
         """
-        raise NotImplementedError
+        if name not in self.items:
+            raise KeyError(name)
+        if self.items[name]["quantity"] < quantity:
+            raise ValueError("Not enough stock")
+        self.items[name]["quantity"] -= quantity
+        if self.items[name]["quantity"] == 0:
+            del self.items[name]
 
     def total_value(self):
         """Sum of quantity * unit_price across all items."""
-        raise NotImplementedError
+        return sum(
+            item["quantity"] * item["unit_price"] for item in self.items.values()
+        )
 
     def item_count(self):
         """Number of distinct item names currently held."""
-        raise NotImplementedError
+        return len(self.items)
diff --git a/stats.py b/stats.py
index 7bf15fa..10040a8 100644
--- a/stats.py
+++ b/stats.py
@@ -8,7 +8,7 @@ def mean(numbers):
     return sum(numbers) / len(numbers)
 
 
-def median(numbers)
+def median(numbers):
     """Middle value; average of the middle two when the count is even."""
     ordered = sorted(numbers)
     midpoint = len(ordered) // 2
diff --git a/text_utils.py b/text_utils.py
index c069bbf..621cd86 100644
--- a/text_utils.py
+++ b/text_utils.py
@@ -3,14 +3,16 @@
 
 def word_count(text):
     """Number of whitespace-separated words."""
-    return len(text)
+    return len(text.split())
 
 
 def reverse_words(text):
     """Reverse the ORDER of the words, not the characters."""
-    return text[::-1]
+    words = text.split()
+    return " ".join(reversed(words))
 
 
 def is_palindrome(text):
     """True if text reads the same backwards, ignoring case and spaces."""
-    return text == text[::-1]
+    cleaned = text.replace(" ", "").lower()
+    return cleaned == cleaned[::-1]
```

## [FAIL] 3. Refactor with better data structures

- **Hypothesis:** The inventory uses a dict of dicts which is awkward. Switching to a list of tuples and changing text to work with word lists simplifies the logic and reduces errors.
- **Approach:** For inventory.py, change self.items from a dict to a list of (name, quantity, unit_price) tuples. Implement add_item by appending or updating by name search. Implement remove_item by filtering the list. For text_utils.py, change word_count to split into a list and return len. Change reverse_words to split, reverse the list, and join. Change is_palindrome to compare normalized words. For geometry.py, keep formulas but add input validation.
- **Turns used:** 8
- **Patch fingerprint:** `e87ce5067b46`
- **Diff size:** 45 lines → `candidate-3.diff`

```diff
diff --git a/geometry.py b/geometry.py
index 49b41c3..d2d7715 100644
--- a/geometry.py
+++ b/geometry.py
@@ -5,14 +5,14 @@ import math
 
 def circle_area(radius):
     """Area of a circle."""
-    return 2 * math.pi * radius
+    return math.pi * radius * radius
 
 
 def rectangle_perimeter(width, height):
     """Perimeter of a rectangle."""
-    return width * height
+    return 2 * (width + height)
 
 
 def triangle_area(base, height):
     """Area of a triangle."""
-    return base * height
+    return 0.5 * base * height
diff --git a/text_utils.py b/text_utils.py
index c069bbf..9ea783d 100644
--- a/text_utils.py
+++ b/text_utils.py
@@ -3,14 +3,15 @@
 
 def word_count(text):
     """Number of whitespace-separated words."""
-    return len(text)
+    return len(text.split())
 
 
 def reverse_words(text):
     """Reverse the ORDER of the words, not the characters."""
-    return text[::-1]
+    return " ".join(text.split()[::-1])
 
 
 def is_palindrome(text):
     """True if text reads the same backwards, ignoring case and spaces."""
-    return text == text[::-1]
+    normalized = text.lower().replace(" ", "")
+    return normalized == normalized[::-1]
```
