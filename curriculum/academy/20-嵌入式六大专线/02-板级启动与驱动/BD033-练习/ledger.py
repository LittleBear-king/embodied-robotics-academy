"""Paper ownership only. No kernel, external I/O, resources or delays."""
NAMES = "ABC"


def validate(count, failure):
    if type(count) is not int or not 0 <= count <= len(NAMES):
        raise ValueError("invalid paper prefix")
    if failure not in (None, *NAMES):
        raise ValueError("invalid paper release outcome")


def unwind(count, failure=None):
    validate(count, failure)
    remaining = list(NAMES[:count])
    attempts, done = [], []
    while remaining:
        top = remaining[-1]
        attempts.append(top)
        if top == failure:
            break
        done.append(remaining.pop())
    return tuple(attempts), tuple(done), tuple(remaining)


def terminal(count, published, failure=None):
    validate(count, failure)
    if type(published) is not bool or (published and count != len(NAMES)):
        raise ValueError("inconsistent paper completion")
    if published:
        return "established", (), (), tuple(NAMES)
    attempts, done, outstanding = unwind(count, failure)
    return ("failed-open" if outstanding else "failed-clean"), attempts, done, outstanding
