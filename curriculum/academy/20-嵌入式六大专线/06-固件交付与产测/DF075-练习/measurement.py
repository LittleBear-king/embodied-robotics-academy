"""Small exact arithmetic teaching model, no instruments or measurements."""
from fractions import Fraction


def mean(xs):
    return Fraction(sum(xs), len(xs))


def sums_of_squares(cube):
    """Balanced 2 artifact x 2 setup x 2 repeat only."""
    if (len(cube) != 2 or any(len(row) != 2 for row in cube)
            or any(len(cell) != 2 for row in cube for cell in row)
            or any(type(y) is not int for row in cube for cell in row for y in cell)):
        raise ValueError("expected a complete integer 2x2x2 cube")
    xs = tuple(y for row in cube for cell in row for y in cell)
    grand = mean(xs)
    cm = tuple(tuple(mean(cell) for cell in row) for row in cube)
    pm = tuple(mean(row) for row in cm)
    sm = tuple(mean(col) for col in zip(*cm))
    part = 4 * sum((m-grand)**2 for m in pm)
    setup = 4 * sum((m-grand)**2 for m in sm)
    interact = 2 * sum((cm[i][j] - pm[i] - sm[j] + grand)**2
                       for i in range(2) for j in range(2))
    repeat = sum((y-cm[i][j])**2 for i in range(2) for j in range(2)
                 for y in cube[i][j])
    return part, setup, interact, repeat, sum((y-grand)**2 for y in xs)


def risk(truth, limit, offset, errors):
    """Count false decisions for one fixed truth and equally likely error tickets."""
    if not errors or any(type(x) is not int for x in (truth, limit, offset, *errors)):
        raise ValueError("expected integer conditional model and nonempty tickets")
    good = truth <= limit
    wrong = sum((truth + offset + error <= limit) != good for error in errors)
    return wrong, len(errors), "false_reject" if good else "false_accept"
