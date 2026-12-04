from dataclasses import dataclass, replace
from collections import Counter

UP = 'station-to-collector'
DOWN = 'collector-to-station'
POLICY = {
    'state': (UP, 'sensor'),
    'command-category': (DOWN, 'planner'),
    'diagnostic': (UP, 'service'),
}


@dataclass(frozen=True)
class Entry:
    version: str
    scope: str
    symbolic_id: str
    direction: str
    role: str
    category: str
    meaning: str
    view: str

    @property
    def key(self):
        return self.version, self.scope, self.symbolic_id, self.direction, self.role


@dataclass(frozen=True)
class Context:
    version: str | None
    scope: str | None
    symbolic_id: str | None
    direction: str | None
    role: str | None
    verified: bool = True


BOOK = (
    Entry('v1', 'pack', 'K07', UP, 'sensor', 'state', 'workcell.occupied', 'short'),
    Entry('v1', 'pack', 'K11', DOWN, 'planner', 'command-category', 'review.proposal', 'short'),
    Entry('v1', 'pack', 'K24', UP, 'service', 'diagnostic', 'trace.gap_count', 'brief'),
    Entry('v1', 'pack', 'K25', UP, 'service', 'diagnostic', 'trace.gap_count', 'extended'),
    Entry('v1', 'check', 'K07', DOWN, 'planner', 'command-category', 'observe.proposal', 'short'),
    Entry('v2', 'pack', 'K07', UP, 'service', 'diagnostic', 'collector.self_check', 'short'),
    Entry('v2', 'pack', 'K08', UP, 'sensor', 'state', 'workcell.occupied', 'short'),
    Entry('v1', 'pack', 'K32', UP, 'sensor', 'state', 'run.summary', 'short'),
    Entry('v1', 'pack', 'K32', DOWN, 'planner', 'command-category', 'review.prepare_proposal', 'short'),
)


def row_error(row):
    if not all((*row.key, row.category, row.meaning, row.view)):
        return 'incomplete_definition'
    if POLICY.get(row.category) != (row.direction, row.role):
        return 'category_direction_role_conflict'
    return None


def audit(book):
    findings = [(problem, row.key) for row in book if (problem := row_error(row))]
    duplicates = Counter(row.key for row in book)
    findings.extend(('duplicate_exact_key', key) for key, n in duplicates.items() if n > 1)
    return tuple(sorted(findings))


def resolve(book, context):
    if not context.verified:
        return 'unverified_context', None
    if not all((context.version, context.scope, context.symbolic_id, context.direction, context.role)):
        return 'incomplete_context', None
    candidates = book
    for field, failure in (
        ('version', 'unknown_version'),
        ('scope', 'unknown_scope_for_version'),
        ('symbolic_id', 'unassigned_in_scope'),
        ('direction', 'direction_mismatch'),
        ('role', 'role_mismatch'),
    ):
        candidates = tuple(row for row in candidates if getattr(row, field) == getattr(context, field))
        if not candidates:
            return failure, None
    if len(candidates) != 1:
        return 'ambiguous_definition', None
    row = candidates[0]
    if row_error(row):
        return 'invalid_definition', None
    return 'known_definition', row


def reverse(book, *, version, scope, direction, role, meaning, view=None):
    required = version, scope, direction, role, meaning
    if not all(required):
        return 'incomplete_context', ()
    variants = tuple(sorted(
        (row for row in book
         if required == (row.version, row.scope, row.direction, row.role, row.meaning)
         and (view is None or view == row.view)),
        key=lambda row: (row.symbolic_id, row.view),
    ))
    if not variants:
        return 'no_catalogued_match', ()
    if any(row_error(row) for row in variants):
        return 'invalid_definition', ()
    exact_keys = Counter(row.key for row in book)
    if any(exact_keys[row.key] > 1 for row in variants):
        return 'ambiguous_definition', ()
    return ('single_reference' if len(variants) == 1 else 'multiple_references'), variants


def run():
    n = 0

    def check(label, observed, expected):
        nonlocal n
        if observed != expected:
            raise AssertionError((label, observed, expected))
        print(f'{label}: {observed}')
        n += 1

    context = Context('v1', 'pack', 'K07', UP, 'sensor')
    snapshot = tuple(row for row in BOOK)
    check('frozen classroom table has no defects', audit(BOOK), ())
    check('v1 pack known state', resolve(BOOK, context), ('known_definition', BOOK[0]))
    check('same symbolic ID in different scope with other direction and role',
          resolve(BOOK, Context('v1', 'check', 'K07', DOWN, 'planner')), ('known_definition', BOOK[4]))
    check('same symbolic ID and up direction next version changes semantics',
          resolve(BOOK, Context('v2', 'pack', 'K07', UP, 'service')), ('known_definition', BOOK[5]))
    check('version two state has its own clear key',
          resolve(BOOK, Context('v2', 'pack', 'K08', UP, 'sensor')), ('known_definition', BOOK[6]))
    check('same version scope and ID has distinct up/down clauses',
          (resolve(BOOK, replace(context, symbolic_id='K32')),
           resolve(BOOK, Context('v1', 'pack', 'K32', DOWN, 'planner'))),
          (('known_definition', BOOK[7]), ('known_definition', BOOK[8])))
    check('known command category means identification only',
          resolve(BOOK, Context('v1', 'pack', 'K11', DOWN, 'planner'))[1].category, 'command-category')
    check('no automatic replacement from preferred/latest version',
          resolve(BOOK, replace(context, version='v99')), ('unknown_version', None))
    check('scope defined elsewhere still not available in version two',
          resolve(BOOK, replace(context, version='v2', scope='check')), ('unknown_scope_for_version', None))
    check('missing scope is not inferred', resolve(BOOK, replace(context, scope=None)), ('incomplete_context', None))
    check('unknown direction of otherwise unique ID is not guessed',
          resolve(BOOK, replace(context, direction=None)), ('incomplete_context', None))
    check('missing role is not inferred', resolve(BOOK, replace(context, role=None)), ('incomplete_context', None))
    check('wrong direction distinct from role failure',
          resolve(BOOK, replace(context, direction=DOWN)), ('direction_mismatch', None))
    check('wrong role, correct up direction',
          resolve(BOOK, replace(context, role='service')), ('role_mismatch', None))
    check('same field values without independent context rejected',
          resolve(BOOK, replace(context, verified=False)), ('unverified_context', None))
    unknown = replace(context, symbolic_id='K99')
    check('unassigned symbol is not interpreted as diagnostics',
          tuple(resolve(BOOK, unknown) for _ in range(2)), (('unassigned_in_scope', None),) * 2)
    check('probing an unknown symbol does not allocate or modify anything', BOOK, snapshot)
    check('input enumeration order does not matter', resolve(BOOK[::-1], context), ('known_definition', BOOK[0]))

    duplicated = BOOK + (BOOK[0],)
    changed = BOOK + (replace(BOOK[0], meaning='workcell.not_occupied'),)
    check('identical duplicated definitions must still be reviewed',
          audit(duplicated), (('duplicate_exact_key', BOOK[0].key),))
    check('same fully qualified key with different meaning conflicts',
          audit(changed), (('duplicate_exact_key', BOOK[0].key),))
    check('duplicated key cannot pick first', resolve(duplicated, context), ('ambiguous_definition', None))
    check('semantic drift on duplicate cannot pick last', resolve(changed[::-1], context), ('ambiguous_definition', None))
    bad = Entry('v1', 'pack', 'K93', UP, 'sensor', 'command-category', 'fixture.review', 'short')
    blank = replace(BOOK[0], symbolic_id='K92', meaning='')
    check('role-policy mismatch and absent field are separate audit faults',
          audit((bad, blank)), (('category_direction_role_conflict', bad.key), ('incomplete_definition', blank.key)))
    check('audit violation cannot become known mapping',
          resolve(BOOK + (bad,), replace(context, symbolic_id='K93')), ('invalid_definition', None))

    selection = dict(version='v1', scope='pack', direction=UP, role='service', meaning='trace.gap_count')
    check('reverse lookup lists both views rather than choosing',
          reverse(BOOK, **selection), ('multiple_references', (BOOK[2], BOOK[3])))
    check('explicit view narrows a reference without authorizing action',
          reverse(BOOK, **selection, view='brief'), ('single_reference', (BOOK[2],)))
    check('unknown view not substituted', reverse(BOOK, **selection, view='fuzzy'), ('no_catalogued_match', ()))
    check('similar label is not same stable meaning key',
          reverse(BOOK, **dict(selection, meaning='trace.gap')), ('no_catalogued_match', ()))
    check('reverse query cannot cross into missing scope',
          reverse(BOOK, **dict(selection, scope=None)), ('incomplete_context', ()))
    check('reverse does not approve a form with exact-key collision',
          reverse(BOOK + (BOOK[2],), **selection), ('ambiguous_definition', ()))

    for row in BOOK:
        if resolve(BOOK, Context(*row.key)) != ('known_definition', row):
            raise AssertionError(row)
    check('every declared forward scope is independently reachable', len(BOOK), 9)
    print(f'PASS: {n} deterministic checks')


if __name__ == '__main__':
    run()
