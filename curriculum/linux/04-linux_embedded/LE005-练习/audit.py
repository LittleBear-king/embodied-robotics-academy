"""Audit a fixed synthetic GCC snapshot, not the actual filesystem."""
from pathlib import PurePosixPath

TARGET = 'aarch64-linux-gnu'
SYSROOT = '/kit/target'
GCC_PRIVATE = '/kit/gcc/aarch64'
# Policy for this snapshot, not a universal GCC policy.
ROOTS = (PurePosixPath(SYSROOT), PurePosixPath(GCC_PRIVATE))


def approved(value):
    path = PurePosixPath(value)
    return (path.is_absolute() and '..' not in path.parts
            and any(path == root or root in path.parents for root in ROOTS))


def audit(data):
    issues = []
    if data['machine'] != TARGET:
        issues.append('target mismatch')
    if data['sysroot'] != SYSROOT:
        issues.append('sysroot mismatch')
    for key, label in [('headers', 'header'), ('library_dirs', 'library')]:
        if not data[key]:
            issues.append('no ' + label + ' evidence')
        for path in data[key]:
            if not approved(path):
                issues.append(f'{label} outside approved roots: {path}')
    if not PurePosixPath(data['crt1']).is_absolute():
        issues.append('crt1 unresolved')
    elif not approved(data['crt1']):
        issues.append('crt1 outside approved roots: ' + data['crt1'])
    return issues
