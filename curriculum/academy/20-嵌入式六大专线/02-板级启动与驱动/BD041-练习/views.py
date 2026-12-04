"""Paper representation exercise. Never opens a device or sends bits."""

def expand(address, direction):
    if type(address) is not int or not 0 <= address < 128 or type(direction) is not int or direction not in (0, 1):
        raise ValueError("invalid classroom seven-bit value or direction")
    return 2*address + direction


def recover(octet):
    if type(octet) is not int or not 0 <= octet < 256:
        raise ValueError("invalid classroom octet")
    return divmod(octet, 2)


def pair(write_view, read_view):
    left, writedir = recover(write_view)
    right, readdir = recover(read_view)
    if left != right:
        return None, "identities-differ"
    return left, "consistent" if (writedir, readdir) == (0, 1) else "roles-differ"
