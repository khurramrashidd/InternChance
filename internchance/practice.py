"""Practice questions.

* Aptitude: made by small generators, so there is no end to them and every answer is computed.
* DSA and CS core: a fixed bank in English, because real tests use the English terms.

A question id is enough to rebuild the question, so answers are checked on the server and nothing
has to be stored: "a:<kind>:<seed>" or "b:<number>"."""

from __future__ import annotations

import hashlib
import random
import re
from datetime import date

from .content import tr

SECTIONS = {"aptitude": ("Aptitude", "एप्टीट्यूड", "ایپٹی ٹیوڈ"), "dsa": ("DSA", "DSA", "DSA"), "cs": ("CS core", "CS कोर", "CS کور")}


def _rs(n: float) -> str:
    return f"₹{n:,.0f}"


def _num(x: float) -> str:
    return f"{x:,.2f}".rstrip("0").rstrip(".") if isinstance(x, float) else f"{x:,}"


# Each generator returns (question, right answer, wrong answers, explanation).
def percent(r):
    base, p = r.choice([400, 600, 800, 1200, 1500, 2000]), r.choice([5, 10, 15, 20, 25, 30])
    ans = base * p // 100
    return ((f"What is {p}% of {base}?", f"{base} का {p}% कितना है?", f"{base} کا {p}% کتنا ہے؟"), _num(ans),
            [_num(ans + base // 20), _num(ans * 2), _num(abs(base - ans))], (f"{base} × {p}/100 = {ans}",) * 3)


def discount(r):
    price, d = r.choice([800, 1000, 1500, 2000, 2500]), r.choice([10, 20, 25, 30, 40])
    ans = price * (100 - d) // 100
    return ((f"A bag costs {_rs(price)}. With {d}% off, what do you pay?", f"एक बैग {_rs(price)} का है। {d}% छूट पर कितना देंगे?", f"ایک بیگ {_rs(price)} کا ہے۔ {d}% رعایت پر کتنا دیں گے؟"),
            _rs(ans), [_rs(price * d // 100), _rs(ans + price // 10), _rs(price - d)], (f"{price} × {100 - d}/100 = {ans}",) * 3)


def profit(r):
    cp, p = r.choice([200, 400, 500, 800, 1000]), r.choice([10, 15, 20, 25, 30])
    sp = cp * (100 + p) // 100
    return ((f"Bought for {_rs(cp)}, sold for {_rs(sp)}. What is the profit percent?", f"{_rs(cp)} में ख़रीदा, {_rs(sp)} में बेचा। लाभ प्रतिशत?", f"{_rs(cp)} میں خریدا، {_rs(sp)} میں بیچا۔ منافع فیصد؟"),
            f"{p}%", [f"{p + 5}%", f"{p - 5}%", f"{p * 2}%"], (f"({sp} - {cp}) / {cp} × 100 = {p}%",) * 3)


def interest(r):
    p, rate, t = r.choice([2000, 4000, 5000, 8000, 10000]), r.choice([4, 5, 6, 8, 10]), r.choice([2, 3, 4])
    ans = p * rate * t // 100
    return ((f"Simple interest on {_rs(p)} at {rate}% a year for {t} years?", f"{_rs(p)} पर {rate}% सालाना से {t} साल का साधारण ब्याज?", f"{_rs(p)} پر {rate}% سالانہ سے {t} سال کا سادہ سود؟"),
            _rs(ans), [_rs(ans + p * rate // 100), _rs(ans * 2), _rs(p + ans)], (f"P × R × T / 100 = {p} × {rate} × {t} / 100 = {ans}",) * 3)


def average(r):
    xs = [r.randint(10, 60) for _ in range(4)]
    xs.append((5 - sum(xs) % 5) % 5 + 10)
    ans = sum(xs) // 5
    s = ", ".join(map(str, xs))
    return ((f"Find the average of {s}.", f"{s} का औसत निकालिए।", f"{s} کا اوسط نکالیں۔"), str(ans), [str(ans + 2), str(ans - 3), str(ans + 5)],
            (f"{sum(xs)} / 5 = {ans}",) * 3)


def ratio(r):
    a, b = r.choice([(2, 3), (3, 5), (1, 4), (3, 4), (2, 5)])
    k = r.choice([100, 120, 150, 200])
    total, ans = (a + b) * k, b * k
    return ((f"Share {_rs(total)} in the ratio {a}:{b}. What is the bigger share?", f"{_rs(total)} को {a}:{b} में बाँटिए। बड़ा हिस्सा?", f"{_rs(total)} کو {a}:{b} میں بانٹیں۔ بڑا حصہ؟"),
            _rs(ans), [_rs(a * k), _rs(total // 2), _rs(ans + k)], (f"{total} × {b}/{a + b} = {ans}",) * 3)


def work(r):
    a, b, ans = r.choice([(6, 3, 2), (12, 6, 4), (10, 15, 6), (20, 30, 12), (12, 4, 3), (18, 9, 6), (24, 8, 6)])
    return ((f"A does a job in {a} days, B in {b} days. How many days together?", f"A एक काम {a} दिन में, B {b} दिन में करता है। साथ में कितने दिन?", f"A ایک کام {a} دن میں، B {b} دن میں کرتا ہے۔ ساتھ میں کتنے دن؟"),
            str(ans), [str(ans + 1), str(ans + 3), str((a + b) // 2 if (a + b) // 2 not in (ans, ans + 1, ans + 3) else ans + 5)], (f"1/{a} + 1/{b} = 1/{ans}",) * 3)


def speed(r):
    v, t = r.choice([40, 45, 50, 60, 72, 80]), r.choice([2, 3, 4, 5])
    ans = v * t
    return ((f"A bus runs at {v} km/h for {t} hours. How far does it go?", f"एक बस {v} किमी/घंटा से {t} घंटे चलती है। कितनी दूरी?", f"ایک بس {v} کلومیٹر فی گھنٹہ سے {t} گھنٹے چلتی ہے۔ کتنا فاصلہ؟"),
            f"{ans} km", [f"{ans + v} km", f"{ans - 20} km", f"{v + t} km"], (f"{v} × {t} = {ans} km",) * 3)


def train(r):
    ms, length = r.choice([(10, 36), (15, 54), (20, 72), (25, 90)]), r.choice([100, 150, 200, 300])
    v, kmh = ms
    length = length // v * v or v * 10
    ans = length // v
    return ((f"A {length} m train runs at {kmh} km/h. How many seconds to pass a pole?", f"{length} मीटर की ट्रेन {kmh} किमी/घंटा पर है। खंभा पार करने में कितने सेकंड?", f"{length} میٹر کی ٹرین {kmh} کلومیٹر فی گھنٹہ پر ہے۔ کھمبا پار کرنے میں کتنے سیکنڈ؟"),
            str(ans), [str(ans + 3), str(ans * 2), str(ans + 7)], (f"{kmh} km/h = {v} m/s; {length} / {v} = {ans}",) * 3)


def series(r):
    a, d = r.randint(2, 9), r.randint(3, 9)
    kind = r.choice(["ap", "sq", "gp"])
    if kind == "ap":
        xs, ans, why = [a + d * i for i in range(4)], a + 4 * d, f"+{d}"
    elif kind == "sq":
        xs, ans, why = [(a + i) ** 2 for i in range(4)], (a + 4) ** 2, f"{a}², {a + 1}², {a + 2}², ..."
    else:
        xs, ans, why = [a * 2**i for i in range(4)], a * 16, "×2"
    s = ", ".join(map(str, xs))
    return ((f"What comes next: {s}, ?", f"आगे क्या आएगा: {s}, ?", f"آگے کیا آئے گا: {s}, ?"), str(ans), [str(ans + 2), str(ans - 1), str(ans + d + 3)], (why,) * 3)


def probability(r):
    red, blue = r.choice([(3, 5), (2, 6), (4, 6), (3, 7), (5, 5), (1, 4)])
    t = red + blue
    from math import gcd

    def f(a):
        g = gcd(a, t)
        return f"{a // g}/{t // g}"
    wrong = [w for w in (f(blue), f"1/{t}", f"{red}/{blue}", f"{red + 1}/{t + 1}", f"1/{red + 1}", "2/3") if w != f(red)]
    return ((f"A bag has {red} red and {blue} blue balls. Chance of picking a red one?", f"थैले में {red} लाल और {blue} नीली गेंदें हैं। लाल निकलने की संभावना?", f"تھیلے میں {red} لال اور {blue} نیلی گیندیں ہیں۔ لال نکلنے کا امکان؟"),
            f(red), list(dict.fromkeys(wrong))[:3], (f"{red} / {t} = {f(red)}",) * 3)


def coding(r):
    word, k = r.choice(["CODE", "DATA", "WORK", "TEAM", "GOAL", "PLAN"]), r.choice([1, 2, 3])
    enc = lambda w, n: "".join(chr((ord(c) - 65 + n) % 26 + 65) for c in w)  # noqa: E731
    ex = "CAT"
    return ((f"If {ex} is written as {enc(ex, k)}, how is {word} written?", f"अगर {ex} को {enc(ex, k)} लिखते हैं, तो {word} कैसे लिखेंगे?", f"اگر {ex} کو {enc(ex, k)} لکھتے ہیں، تو {word} کیسے لکھیں گے؟"),
            enc(word, k), [enc(word, k + 1), enc(word, -k), enc(word[::-1], k)], (f"+{k}",) * 3)


KINDS = {f.__name__: f for f in (percent, discount, profit, interest, average, ratio, work, speed, train, series, probability, coding)}

# section, question, options (the first is right), explanation
BANK = [
    ("dsa", "What is the worst-case time of binary search on n sorted items?", ["O(log n)", "O(n)", "O(n log n)", "O(1)"], "Each step halves the range."),
    ("dsa", "Which structure works first in, first out?", ["Queue", "Stack", "Tree", "Heap"], "A queue serves the oldest item first."),
    ("dsa", "Average time to look up a key in a hash table?", ["O(1)", "O(log n)", "O(n)", "O(n²)"], "A good hash spreads keys evenly."),
    ("dsa", "Which traversal of a binary search tree gives sorted order?", ["Inorder", "Preorder", "Postorder", "Level order"], "Left, node, right visits keys in order."),
    ("dsa", "Worst-case time of quicksort?", ["O(n²)", "O(n log n)", "O(n)", "O(log n)"], "Bad pivots split off one item at a time."),
    ("dsa", "Which algorithm finds shortest paths with non-negative weights?", ["Dijkstra", "Kruskal", "Depth-first search", "Prim"], "Kruskal and Prim build spanning trees."),
    ("dsa", "Which structure does breadth-first search use?", ["Queue", "Stack", "Priority queue", "Set only"], "It explores level by level."),
    ("dsa", "Inserting at the head of a singly linked list takes:", ["O(1)", "O(n)", "O(log n)", "O(n log n)"], "Only one pointer changes."),
    ("dsa", "Merge sort needs how much extra space for an array?", ["O(n)", "O(1)", "O(log n)", "O(n²)"], "Merging needs a helper array."),
    ("dsa", "The minimum in a min-heap is at the:", ["Root", "Last leaf", "Left child of root", "Middle"], "Every parent is at most its children."),
    ("dsa", "Which technique suits 'longest substring without repeats'?", ["Sliding window", "Backtracking", "Divide and conquer", "Bit masking"], "Grow and shrink one window in O(n)."),
    ("dsa", "Dynamic programming needs overlapping subproblems and:", ["Optimal substructure", "Sorted input", "A tree", "Random access"], "Best answers are built from best sub-answers."),
    ("dsa", "Height of a balanced binary tree with n nodes is about:", ["log n", "n", "n/2", "√n"], "Each level doubles the nodes."),
    ("dsa", "Which structure checks balanced brackets?", ["Stack", "Queue", "Graph", "Heap"], "The last opened bracket must close first."),
    ("dsa", "How can you detect a cycle in a linked list with O(1) space?", ["Slow and fast pointers", "Sorting", "A hash set", "Recursion"], "Floyd's method: the two meet inside a cycle."),
    ("dsa", "Two pointers on a sorted array can find a pair with a given sum in:", ["O(n)", "O(n²)", "O(log n)", "O(1)"], "Each pointer moves at most n steps."),
    ("cs", "Which SQL clause filters groups?", ["HAVING", "WHERE", "ORDER BY", "LIMIT"], "WHERE filters rows before grouping."),
    ("cs", "Which join keeps all rows of the left table?", ["LEFT JOIN", "INNER JOIN", "CROSS JOIN", "SELF JOIN"], "Missing matches become NULL."),
    ("cs", "What does the I in ACID stand for?", ["Isolation", "Integrity", "Indexing", "Inheritance"], "Atomicity, consistency, isolation, durability."),
    ("cs", "Third normal form removes:", ["Transitive dependency", "Primary keys", "All joins", "Indexes"], "Non-key columns depend only on the key."),
    ("cs", "Which is NOT needed for a deadlock?", ["Pre-emption", "Mutual exclusion", "Hold and wait", "Circular wait"], "Deadlock needs NO pre-emption."),
    ("cs", "Threads of one process share:", ["Heap memory", "Stack", "Registers", "Program counter"], "Each thread has its own stack and registers."),
    ("cs", "Moving pages between RAM and disk constantly is called:", ["Thrashing", "Caching", "Spooling", "Polling"], "The system spends its time swapping."),
    ("cs", "Which protocol turns a domain name into an IP address?", ["DNS", "DHCP", "ARP", "SMTP"], "DHCP gives addresses; ARP finds MAC addresses."),
    ("cs", "TCP differs from UDP because it is:", ["Reliable and ordered", "Always faster", "Connectionless", "Only for video"], "TCP acknowledges and orders segments."),
    ("cs", "HTTP status 404 means:", ["Not found", "Server error", "Unauthorised", "Moved"], "5xx codes are server errors."),
    ("cs", "Hiding data behind methods is called:", ["Encapsulation", "Polymorphism", "Inheritance", "Compilation"], "Callers use the methods, not the fields."),
    ("cs", "Same method name, different parameters, same class:", ["Overloading", "Overriding", "Hiding", "Casting"], "Overriding happens in a child class."),
    ("cs", "Which Git command brings remote changes and merges them?", ["git pull", "git fetch", "git push", "git init"], "Fetch downloads without merging."),
    ("cs", "Which HTTP method should not change data?", ["GET", "POST", "PATCH", "DELETE"], "GET is safe by design."),
    ("cs", "An index makes reads faster but:", ["Slows down writes", "Deletes old rows", "Removes duplicates", "Encrypts data"], "Every write must update the index."),
    ("cs", "At which layer does a router mainly work?", ["Network", "Transport", "Data link", "Application"], "Routers forward IP packets."),
]


def _three(right: str, wrong: list[str]) -> list[str]:
    """Exactly three different, non-negative wrong options."""
    out = [w for w in dict.fromkeys(wrong) if w != right and "-" not in w and w.strip("₹ %km") != "0"]
    m = re.search(r"\d[\d,]*", right)
    step = 1
    while len(out) < 3 and m:
        w = right[: m.start()] + _num(int(m.group().replace(",", "")) + 4 * step) + right[m.end():]
        step += 1
        if w != right and w not in out:
            out.append(w)
    return out[:3]


def question(qid: str, lang: str = "en") -> dict | None:
    """Rebuild a question from its id. Includes the answer, so public() must be used for the browser."""
    try:
        source, a, *rest = qid.split(":")
        if source == "a":
            q, right, wrong, exp = KINDS[a](random.Random(f"{a}:{int(rest[0])}"))
            section, q, exp = "aptitude", tr(q, lang), tr(exp, lang)
            wrong = _three(right, wrong)
        elif source == "b":
            section, q, opts, exp = BANK[int(a)]
            right, wrong = opts[0], opts[1:]
        else:
            return None
    except (KeyError, IndexError, ValueError):
        return None
    options = [right, *wrong]
    random.Random("order:" + qid).shuffle(options)
    return {"id": qid, "section": section, "q": q, "opts": options, "ans": options.index(right), "exp": exp}


def public(q: dict) -> dict:
    return {k: q[k] for k in ("id", "section", "q", "opts")}


def pick(section: str, n: int, seed: str) -> list[str]:
    r = random.Random(f"{section}:{seed}")
    if section == "aptitude":
        kinds = list(KINDS) * (n // len(KINDS) + 1)
        head = kinds[: len(KINDS)]
        r.shuffle(head)
        return [f"a:{k}:{r.randint(1, 99999)}" for k in (head + kinds[len(KINDS):])[:n]]
    pool = [i for i, b in enumerate(BANK) if b[0] == section]
    return [f"b:{i}" for i in r.sample(pool, min(n, len(pool)))]


def daily(day: date | None = None) -> list[str]:
    """Five questions, the same for everyone on one day: 2 aptitude, 2 DSA, 1 CS core."""
    seed = (day or date.today()).isoformat()
    return pick("aptitude", 2, seed) + pick("dsa", 2, seed) + pick("cs", 1, seed)


def grade(ids: list[str], answers: dict[str, str], lang: str = "en") -> dict:
    rows, by = [], {}
    for qid in ids[:40]:
        q = question(qid, lang)
        if not q:
            continue
        raw = str(answers.get(qid, ""))
        chosen = int(raw) if raw.isdigit() and int(raw) < len(q["opts"]) else None
        ok = chosen == q["ans"]
        got = by.setdefault(q["section"], [0, 0])
        got[0] += ok
        got[1] += 1
        rows.append({**q, "chosen": chosen, "ok": ok})
    right = sum(r["ok"] for r in rows)
    return {"rows": rows, "right": right, "total": len(rows), "percent": round(100 * right / len(rows)) if rows else 0, "sections": by}


def seed_of(text: str) -> str:
    return hashlib.sha1(text.encode()).hexdigest()[:10]
