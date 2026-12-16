"""Exact counts in a fictional paper booklet and declared abstract tokens."""

from itertools import product


def check(condition, payload):
    if not condition:
        raise RuntimeError(payload)


def validate(m, entries, questions):
    if type(m) is not int or m <= 0:
        raise ValueError("positive integer domain width required")
    if any(type(x) is not int or not 0 <= x < m for x in entries):
        raise ValueError("entry outside chapter domain")
    if any(type(l) is not int or type(u) is not int or not 0 <= l <= u <= m for l, u in questions):
        raise ValueError("invalid half-open question")


def scan(m, entries, questions):
    validate(m, entries, questions)
    answers, tokens = [], 0
    for l, u in questions:
        score = 0
        for x in entries:
            tokens += 1
            if l <= x < u:
                score += 1
        answers.append(score)
    return tuple(answers), tokens


def prefix(m, entries, questions):
    validate(m, entries, questions)
    freq = [0] * m
    setup = 0
    for x in entries:
        setup += 1
        freq[x] += 1
    cumul = [0]
    for count in freq:
        setup += 1
        cumul.append(cumul[-1] + count)
    check(cumul[0] == 0 and cumul[-1] == len(entries), "cumulative endpoints")
    check(all(a <= b for a, b in zip(cumul, cumul[1:])), "nonmonotone cumulative row")
    answers, response = [], 0
    for l, u in questions:
        answers.append(cumul[u] - cumul[l])
        response += 3
    return tuple(answers), setup, response


def compare(m, entries, questions):
    a, ta = scan(m, entries, questions)
    b, setup, query = prefix(m, entries, questions)
    check(a == b, ("answer vector", m, entries, questions, a, b))
    check(ta == len(entries) * len(questions), "scan tokens")
    check((setup, query) == (len(entries) + m, 3 * len(questions)), "prefix tokens")
    return a, ta, setup, query


def main():
    entries = (0, 3, 1, 3, 5, 0, 4, 3)
    questions = ((0, 6), (0, 1), (3, 4), (2, 2), (1, 4), (5, 6))
    correct, ta, setup, query = compare(6, entries, questions)
    check((correct, ta, setup, query) == ((8, 2, 3, 0, 4, 1), 48, 14, 18), "hand fixture")
    check(compare(6, entries, ()) == ((), 0, 14, 0), "no questions")
    check(compare(6, entries[::-1], questions)[0] == correct, "entry reversal")
    check(compare(6, entries, questions[::-1])[0] == correct[::-1], "question reversal")
    check(compare(6, entries + (4,), questions)[0] == (9, 2, 3, 0, 4, 1), "exclusive endpoint")
    check(sum(compare(6, entries, ((1, 3), (3, 4)))[0]) == correct[4], "adjacent pieces")
    wrong = (7, 3, 3, 0, 4, 1)
    check(sum(wrong) == sum(correct) and wrong != correct, "sum-only counterexample")
    print("answers: " + " ".join(map(str, correct)))
    print(f"scan={ta}; prefix setup={setup}, answers={query}; matching sum can hide wrong answers")
    errors = 0
    for bad_entries, bad_questions in ((entries, ((4, 2),)), (entries, ((5, 7),)), ((6,), questions)):
        for method in (scan, prefix):
            try:
                method(6, bad_entries, bad_questions)
            except ValueError:
                pass
            else:
                raise RuntimeError("bad fixture accepted")
        errors += 1
    q = tuple((l, u) for l in range(4) for u in range(l, 4))
    books = answers = 0
    for length in range(5):
        for book in product(range(3), repeat=length):
            compare(3, book, q)
            books += 1
            answers += len(q)
    check((books, answers) == (121, 1210) and errors == 3, "coverage")
    print(f"books={books}; paired answers={answers}; invalid fixtures rejected={errors}")


if __name__ == "__main__":
    main()
