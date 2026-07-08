"""
seed_problems.py — One-time script to load the Problem Hub data into Firestore.

WHAT THIS DOES:
Writes ~56 curated DSA problems into a top-level Firestore collection called
"problems". Each problem is one document, tagged with phase/topic/difficulty
and a real LeetCode link, so the dashboard's Problem Hub screen can read and
group them.

HOW TO RUN:
1. Place this file in your `backend` folder (next to main.py and
   serviceAccountKey.json) — it reuses the same service account credentials
   your backend already uses.
2. Activate your virtual environment, same as when running the backend:
       .venv\\Scripts\\activate          (Windows)
3. Run it:
       python seed_problems.py
4. It's safe to re-run — each problem has a fixed, predictable document ID
   (derived from its title), so running this again just overwrites the same
   documents with the same data rather than creating duplicates.

This is meant to be run ONCE (or again later if you edit the PROBLEMS list
below to add/update problems) — it is NOT part of the running app itself.
"""

import re
import firebase_admin
from firebase_admin import credentials, firestore

# ── Setup (same pattern as main.py) ──
cred = credentials.Certificate("serviceAccountKey.json")
firebase_admin.initialize_app(cred)
db = firestore.client()


def slugify(title: str) -> str:
    """Turns a problem title into a safe, predictable Firestore document ID."""
    s = title.lower()
    s = re.sub(r"[^a-z0-9]+", "-", s)
    return s.strip("-")


# ── Problem data ──
# phase matches the DSA Roadmap phase IDs already used in dashboard.html
# (phase1 ... phase6), so the Problem Hub screen can group by the same phases.
PROBLEMS = [
    # Phase 1: Programming Fundamentals
    {"title": "FizzBuzz", "topic": "Loops", "difficulty": "Easy", "phase": "phase1",
     "link": "https://leetcode.com/problems/fizz-buzz"},
    {"title": "Reverse Integer", "topic": "Variables", "difficulty": "Medium", "phase": "phase1",
     "link": "https://leetcode.com/problems/reverse-integer"},
    {"title": "Palindrome Number", "topic": "Data Types", "difficulty": "Easy", "phase": "phase1",
     "link": "https://leetcode.com/problems/palindrome-number"},
    {"title": "Sum of Digits", "topic": "Loops", "difficulty": "Easy", "phase": "phase1",
     "link": ""},
    {"title": "Factorial of a Number", "topic": "Recursion", "difficulty": "Easy", "phase": "phase1",
     "link": ""},
    {"title": "Power of Two", "topic": "Recursion", "difficulty": "Easy", "phase": "phase1",
     "link": "https://leetcode.com/problems/power-of-two"},

    # Phase 2: Basic DSA
    {"title": "Two Sum", "topic": "Arrays", "difficulty": "Easy", "phase": "phase2",
     "link": "https://leetcode.com/problems/two-sum"},
    {"title": "Best Time to Buy and Sell Stock", "topic": "Arrays", "difficulty": "Easy", "phase": "phase2",
     "link": "https://leetcode.com/problems/best-time-to-buy-and-sell-stock"},
    {"title": "Contains Duplicate", "topic": "Arrays", "difficulty": "Easy", "phase": "phase2",
     "link": "https://leetcode.com/problems/contains-duplicate"},
    {"title": "Maximum Subarray", "topic": "Arrays", "difficulty": "Medium", "phase": "phase2",
     "link": "https://leetcode.com/problems/maximum-subarray"},
    {"title": "Product of Array Except Self", "topic": "Arrays", "difficulty": "Medium", "phase": "phase2",
     "link": "https://leetcode.com/problems/product-of-array-except-self"},
    {"title": "Valid Anagram", "topic": "Strings", "difficulty": "Easy", "phase": "phase2",
     "link": "https://leetcode.com/problems/valid-anagram"},
    {"title": "Valid Palindrome", "topic": "Strings", "difficulty": "Easy", "phase": "phase2",
     "link": "https://leetcode.com/problems/valid-palindrome"},
    {"title": "Longest Substring Without Repeating Characters", "topic": "Strings", "difficulty": "Medium", "phase": "phase2",
     "link": "https://leetcode.com/problems/longest-substring-without-repeating-characters"},
    {"title": "Group Anagrams", "topic": "Hashing", "difficulty": "Medium", "phase": "phase2",
     "link": "https://leetcode.com/problems/group-anagrams"},
    {"title": "Two Sum II (sorted array)", "topic": "Hashing", "difficulty": "Medium", "phase": "phase2",
     "link": "https://leetcode.com/problems/two-sum-ii-input-array-is-sorted"},
    {"title": "Sort Colors", "topic": "Sorting", "difficulty": "Medium", "phase": "phase2",
     "link": "https://leetcode.com/problems/sort-colors"},
    {"title": "Merge Sorted Array", "topic": "Sorting", "difficulty": "Easy", "phase": "phase2",
     "link": "https://leetcode.com/problems/merge-sorted-array"},
    {"title": "Binary Search", "topic": "Searching", "difficulty": "Easy", "phase": "phase2",
     "link": "https://leetcode.com/problems/binary-search"},
    {"title": "Search in Rotated Sorted Array", "topic": "Searching", "difficulty": "Medium", "phase": "phase2",
     "link": "https://leetcode.com/problems/search-in-rotated-sorted-array"},

    # Phase 3: Intermediate DSA
    {"title": "Reverse Linked List", "topic": "Linked List", "difficulty": "Easy", "phase": "phase3",
     "link": "https://leetcode.com/problems/reverse-linked-list"},
    {"title": "Linked List Cycle", "topic": "Linked List", "difficulty": "Easy", "phase": "phase3",
     "link": "https://leetcode.com/problems/linked-list-cycle"},
    {"title": "Merge Two Sorted Lists", "topic": "Linked List", "difficulty": "Easy", "phase": "phase3",
     "link": "https://leetcode.com/problems/merge-two-sorted-lists"},
    {"title": "Remove Nth Node From End of List", "topic": "Linked List", "difficulty": "Medium", "phase": "phase3",
     "link": "https://leetcode.com/problems/remove-nth-node-from-end-of-list"},
    {"title": "Valid Parentheses", "topic": "Stack", "difficulty": "Easy", "phase": "phase3",
     "link": "https://leetcode.com/problems/valid-parentheses"},
    {"title": "Min Stack", "topic": "Stack", "difficulty": "Medium", "phase": "phase3",
     "link": "https://leetcode.com/problems/min-stack"},
    {"title": "Evaluate Reverse Polish Notation", "topic": "Stack", "difficulty": "Medium", "phase": "phase3",
     "link": "https://leetcode.com/problems/evaluate-reverse-polish-notation"},
    {"title": "Implement Queue using Stacks", "topic": "Queue", "difficulty": "Easy", "phase": "phase3",
     "link": "https://leetcode.com/problems/implement-queue-using-stacks"},
    {"title": "Sliding Window Maximum", "topic": "Deque", "difficulty": "Hard", "phase": "phase3",
     "link": "https://leetcode.com/problems/sliding-window-maximum"},
    {"title": "Kth Largest Element in an Array", "topic": "Priority Queue", "difficulty": "Medium", "phase": "phase3",
     "link": "https://leetcode.com/problems/kth-largest-element-in-an-array"},
    {"title": "Top K Frequent Elements", "topic": "Priority Queue", "difficulty": "Medium", "phase": "phase3",
     "link": "https://leetcode.com/problems/top-k-frequent-elements"},

    # Phase 4: Trees
    {"title": "Maximum Depth of Binary Tree", "topic": "Binary Tree", "difficulty": "Easy", "phase": "phase4",
     "link": "https://leetcode.com/problems/maximum-depth-of-binary-tree"},
    {"title": "Invert Binary Tree", "topic": "Binary Tree", "difficulty": "Easy", "phase": "phase4",
     "link": "https://leetcode.com/problems/invert-binary-tree"},
    {"title": "Diameter of Binary Tree", "topic": "Binary Tree", "difficulty": "Easy", "phase": "phase4",
     "link": "https://leetcode.com/problems/diameter-of-binary-tree"},
    {"title": "Validate Binary Search Tree", "topic": "BST", "difficulty": "Medium", "phase": "phase4",
     "link": "https://leetcode.com/problems/validate-binary-search-tree"},
    {"title": "Lowest Common Ancestor of a BST", "topic": "BST", "difficulty": "Medium", "phase": "phase4",
     "link": "https://leetcode.com/problems/lowest-common-ancestor-of-a-binary-search-tree"},
    {"title": "Binary Tree Level Order Traversal", "topic": "Traversals", "difficulty": "Medium", "phase": "phase4",
     "link": "https://leetcode.com/problems/binary-tree-level-order-traversal"},
    {"title": "Binary Tree Inorder Traversal", "topic": "Traversals", "difficulty": "Easy", "phase": "phase4",
     "link": "https://leetcode.com/problems/binary-tree-inorder-traversal"},
    {"title": "Kth Largest Element in a Stream", "topic": "Heap", "difficulty": "Easy", "phase": "phase4",
     "link": "https://leetcode.com/problems/kth-largest-element-in-a-stream"},
    {"title": "Find Median from Data Stream", "topic": "Heap", "difficulty": "Hard", "phase": "phase4",
     "link": "https://leetcode.com/problems/find-median-from-data-stream"},
    {"title": "Implement Trie (Prefix Tree)", "topic": "Trie", "difficulty": "Medium", "phase": "phase4",
     "link": "https://leetcode.com/problems/implement-trie-prefix-tree"},

    # Phase 5: Advanced DSA
    {"title": "Number of Islands", "topic": "Graphs", "difficulty": "Medium", "phase": "phase5",
     "link": "https://leetcode.com/problems/number-of-islands"},
    {"title": "Clone Graph", "topic": "Graphs", "difficulty": "Medium", "phase": "phase5",
     "link": "https://leetcode.com/problems/clone-graph"},
    {"title": "Course Schedule", "topic": "Graphs", "difficulty": "Medium", "phase": "phase5",
     "link": "https://leetcode.com/problems/course-schedule"},
    {"title": "Network Delay Time", "topic": "Graphs", "difficulty": "Medium", "phase": "phase5",
     "link": "https://leetcode.com/problems/network-delay-time"},
    {"title": "Climbing Stairs", "topic": "Dynamic Programming", "difficulty": "Easy", "phase": "phase5",
     "link": "https://leetcode.com/problems/climbing-stairs"},
    {"title": "House Robber", "topic": "Dynamic Programming", "difficulty": "Medium", "phase": "phase5",
     "link": "https://leetcode.com/problems/house-robber"},
    {"title": "Longest Increasing Subsequence", "topic": "Dynamic Programming", "difficulty": "Medium", "phase": "phase5",
     "link": "https://leetcode.com/problems/longest-increasing-subsequence"},
    {"title": "Coin Change", "topic": "Dynamic Programming", "difficulty": "Medium", "phase": "phase5",
     "link": "https://leetcode.com/problems/coin-change"},
    {"title": "Jump Game", "topic": "Greedy", "difficulty": "Medium", "phase": "phase5",
     "link": "https://leetcode.com/problems/jump-game"},
    {"title": "Gas Station", "topic": "Greedy", "difficulty": "Medium", "phase": "phase5",
     "link": "https://leetcode.com/problems/gas-station"},
    {"title": "Subsets", "topic": "Backtracking", "difficulty": "Medium", "phase": "phase5",
     "link": "https://leetcode.com/problems/subsets"},
    {"title": "Combination Sum", "topic": "Backtracking", "difficulty": "Medium", "phase": "phase5",
     "link": "https://leetcode.com/problems/combination-sum"},
    {"title": "N-Queens", "topic": "Backtracking", "difficulty": "Hard", "phase": "phase5",
     "link": "https://leetcode.com/problems/n-queens"},
    {"title": "Range Sum Query - Mutable", "topic": "Segment Tree", "difficulty": "Medium", "phase": "phase5",
     "link": "https://leetcode.com/problems/range-sum-query-mutable"},
    {"title": "Number of Provinces", "topic": "Disjoint Set", "difficulty": "Medium", "phase": "phase5",
     "link": "https://leetcode.com/problems/number-of-provinces"},

    # Phase 6: Interview Patterns
    {"title": "Minimum Window Substring", "topic": "Sliding Window", "difficulty": "Hard", "phase": "phase6",
     "link": "https://leetcode.com/problems/minimum-window-substring"},
    {"title": "3Sum", "topic": "Two Pointers", "difficulty": "Medium", "phase": "phase6",
     "link": "https://leetcode.com/problems/3sum"},
    {"title": "Container With Most Water", "topic": "Two Pointers", "difficulty": "Medium", "phase": "phase6",
     "link": "https://leetcode.com/problems/container-with-most-water"},
    {"title": "Linked List Cycle II", "topic": "Fast & Slow Pointer", "difficulty": "Medium", "phase": "phase6",
     "link": "https://leetcode.com/problems/linked-list-cycle-ii"},
    {"title": "Find the Duplicate Number", "topic": "Fast & Slow Pointer", "difficulty": "Medium", "phase": "phase6",
     "link": "https://leetcode.com/problems/find-the-duplicate-number"},
    {"title": "Find Minimum in Rotated Sorted Array", "topic": "Binary Search Pattern", "difficulty": "Medium", "phase": "phase6",
     "link": "https://leetcode.com/problems/find-minimum-in-rotated-sorted-array"},
    {"title": "Merge Intervals", "topic": "Merge Intervals", "difficulty": "Medium", "phase": "phase6",
     "link": "https://leetcode.com/problems/merge-intervals"},
    {"title": "Insert Interval", "topic": "Merge Intervals", "difficulty": "Medium", "phase": "phase6",
     "link": "https://leetcode.com/problems/insert-interval"},
    {"title": "Daily Temperatures", "topic": "Monotonic Stack", "difficulty": "Medium", "phase": "phase6",
     "link": "https://leetcode.com/problems/daily-temperatures"},
    {"title": "Largest Rectangle in Histogram", "topic": "Monotonic Stack", "difficulty": "Hard", "phase": "phase6",
     "link": "https://leetcode.com/problems/largest-rectangle-in-histogram"},
]


def main():
    print(f"Seeding {len(PROBLEMS)} problems into Firestore collection 'problems'...\n")
    batch = db.batch()
    count = 0

    for problem in PROBLEMS:
        doc_id = slugify(problem["title"])
        doc_ref = db.collection("problems").document(doc_id)
        batch.set(doc_ref, problem)
        count += 1
        print(f"  [{problem['phase']}] {problem['title']} ({problem['difficulty']}) -> problems/{doc_id}")

        if count % 400 == 0:
            batch.commit()
            batch = db.batch()

    batch.commit()
    print(f"\nDone. {count} problems written to Firestore.")


if __name__ == "__main__":
    main()
