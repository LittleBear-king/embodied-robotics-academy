from dataclasses import dataclass, replace


@dataclass(frozen=True)
class View:
    format_tag: str | None
    kind: str
    identifier: int
    raw_dlc: int | None
    certified_prefix: int | None
    storage: bytes


@dataclass(frozen=True)
class Layout:
    arbitration_bits: int
    control_bits: int
    payload_bits: int
    frame_bits: int
    logical_first_payload: int | None


@dataclass(frozen=True)
class Finding:
    category: str
    catalog_key: tuple | None = None
    referenced_data_length: int | None = None
    captured_prefix: bytes | None = None
    layout: Layout | None = None


def nominal_layout(format_tag, payload_len):
    # Widths only. No on-wire values, serialization, CRC, or padding model.
    arbitration = {'standard': 12, 'extended': 32}[format_tag]
    control = 6
    data = 8 * payload_len
    prefix = 1 + arbitration + control
    return Layout(arbitration, control, data, prefix + data + 16 + 2 + 7,
                  prefix if payload_len else None)


def inspect(summary):
    identifier_width = {'standard': 11, 'extended': 29}.get(summary.format_tag)
    if identifier_width is None:
        return Finding('format_unproved_or_unsupported')
    if type(summary.identifier) is not int or not 0 <= summary.identifier < 1 << identifier_width:
        return Finding('identifier_outside_width')
    key = summary.format_tag, summary.identifier
    if summary.kind not in ('data', 'remote'):
        return Finding('unsupported_frame_kind', key)
    dlc = summary.raw_dlc
    if dlc is None:
        return Finding('length_code_unproved', key)
    if type(dlc) is not int or not 0 <= dlc <= 8:
        return Finding('length_outside_classroom_profile', key)
    captured = summary.certified_prefix
    if captured is None:
        return Finding('capture_scope_unproved', key, dlc)
    if type(captured) is not int or not 0 <= captured <= len(summary.storage):
        return Finding('capture_scope_storage_conflict', key, dlc)
    if summary.kind == 'remote':
        if captured != 0:
            return Finding('remote_data_scope_conflict', key, dlc)
        return Finding('remote_no_data_field', key, dlc, b'', nominal_layout(summary.format_tag, 0))
    if captured > dlc:
        return Finding('capture_exceeds_data_declaration', key, dlc)
    payload = summary.storage[:captured]
    if captured < dlc:
        return Finding('truncated_data', key, dlc, payload)
    return Finding('complete_data', key, dlc, payload, nominal_layout(summary.format_tag, dlc))


def field(result, offset, width):
    if result.category != 'complete_data':
        return 'no_complete_data_scope', None
    if type(offset) is not int or type(width) is not int or offset < 0 or width <= 0:
        return 'invalid_field_range', None
    if offset + width > len(result.captured_prefix):
        return 'field_exceeds_effective_bytes', None
    return 'bounded_field', result.captured_prefix[offset:offset + width]


def run():
    checks = 0

    def check(label, observed, expected):
        nonlocal checks
        if observed != expected:
            raise AssertionError((label, observed, expected))
        print(f'{label}: {observed}')
        checks += 1

    standard = View('standard', 'data', 5, 4, 4, b'ABCDqrst')
    extended = replace(standard, format_tag='extended')
    remote = replace(extended, kind='remote', certified_prefix=0)
    truncated = replace(standard, certified_prefix=2)
    s = inspect(standard)
    e = inspect(extended)
    r = inspect(remote)
    t = inspect(truncated)
    check('hand-calculated standard field widths and data', s,
          Finding('complete_data', ('standard', 5), 4, b'ABCD', Layout(12, 6, 32, 76, 19)))
    check('same numeric value, data count and unrelated buffer tail in extended', e,
          Finding('complete_data', ('extended', 5), 4, b'ABCD', Layout(32, 6, 32, 96, 39)))
    check('logical difference is twenty, not just identifier width difference',
          e.layout.frame_bits - s.layout.frame_bits, 20)
    check('remote request length unrelated to present data field', r,
          Finding('remote_no_data_field', ('extended', 5), 4, b'', Layout(32, 6, 0, 64, None)))
    z = inspect(replace(standard, raw_dlc=0, certified_prefix=0))
    rz = inspect(replace(standard, kind='remote', raw_dlc=0, certified_prefix=0))
    check('zero-byte data and zero-request remote are distinguishable',
          (z.category, rz.category, z.layout, rz.layout),
          ('complete_data', 'remote_no_data_field', Layout(12, 6, 0, 44, None), Layout(12, 6, 0, 44, None)))
    check('storage tail has no effect on effective data',
          inspect(replace(standard, storage=b'ABCD____')), s)
    check('zero data may also use empty storage', inspect(replace(standard, raw_dlc=0, certified_prefix=0, storage=b'')), z)
    check('capture truncation retains prefix but does not assert complete layout', t,
          Finding('truncated_data', ('standard', 5), 4, b'AB', None))
    check('eight storage cells do not prove any captured data if metadata absent',
          inspect(replace(standard, certified_prefix=None)).category, 'capture_scope_unproved')
    check('length metadata missing is not a zero value',
          inspect(replace(standard, raw_dlc=None)).category, 'length_code_unproved')
    check('cannot infer format from a short mathematical value',
          inspect(replace(standard, format_tag=None)).category, 'format_unproved_or_unsupported')
    check('unknown family not silently reclassified',
          inspect(replace(standard, format_tag='separate-family')).category, 'format_unproved_or_unsupported')
    check('width overflow not masked into a standard identifier',
          inspect(replace(standard, identifier=2048)).category, 'identifier_outside_width')
    check('extended label with value within mathematical width',
          inspect(replace(extended, identifier=2048)).catalog_key, ('extended', 2048))
    check('reject above mathematical extended width',
          inspect(replace(extended, identifier=1 << 29)).category, 'identifier_outside_width')
    check('unsupported object type not treated as data',
          inspect(replace(standard, kind='diagnostic-object')).category, 'unsupported_frame_kind')
    check('larger raw DLC outside this profile, not a general standard conclusion',
          inspect(replace(standard, raw_dlc=9, certified_prefix=8)).category, 'length_outside_classroom_profile')
    check('reported captured count cannot exceed storage',
          inspect(replace(standard, certified_prefix=9)).category, 'capture_scope_storage_conflict')
    check('certified count larger than declaration is contradictory',
          inspect(replace(standard, certified_prefix=5)).category, 'capture_exceeds_data_declaration')
    check('remote declared data evidence is inconsistent with category',
          inspect(replace(remote, certified_prefix=1)).category, 'remote_data_scope_conflict')
    check('short storage cannot be made full by setting the expected length',
          inspect(replace(standard, storage=b'AB')).category, 'capture_scope_storage_conflict')
    check('exact end of checked field', field(s, 2, 2), ('bounded_field', b'CD'))
    check('no implicit short slice', field(s, 3, 2), ('field_exceeds_effective_bytes', None))
    check('cannot use zero-width field to retreat to padding', field(s, 4, 0), ('invalid_field_range', None))
    check('negative offset is not a Python relative index', field(s, -1, 1), ('invalid_field_range', None))
    check('no business field reads from truncated preface', field(t, 0, 1), ('no_complete_data_scope', None))
    check('remote has no data slice', field(r, 0, 1), ('no_complete_data_scope', None))
    check('complete zero payload has no positive-width field', field(z, 0, 1), ('field_exceeds_effective_bytes', None))

    verified = 0
    for model, fixed in ((standard, 44), (extended, 64)):
        for code in range(9):
            for kind in ('data', 'remote'):
                n = code if kind == 'data' else 0
                result = inspect(replace(model, kind=kind, raw_dlc=code, certified_prefix=n))
                if len(result.captured_prefix) != n or result.layout.frame_bits != fixed + 8 * n:
                    raise AssertionError((model, code, kind, result))
                verified += 1
    check('bounded Cartesian matrix over both formats, both kinds and nine codes', verified, 36)
    print(f'PASS: {checks} deterministic checks, including {verified} structure cases')


if __name__ == '__main__':
    run()
