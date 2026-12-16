"""Exact fictional layered paper examples; no scene or sensor inputs."""
from fractions import Fraction as F
from itertools import product

def prefix(layers, background):
    color, transmission = F(0), F(1)
    for q, c in layers:
        color += transmission * (1-q) * c
        transmission *= q
    return color + transmission * background, transmission

def transfer(layers, background):
    color = background
    for q, c in reversed(layers):
        color = c + q*(color-c)
    return color

def need(condition, message):
    if not condition:
        raise ValueError(message)

def main():
    values = [F(0), F(1,2), F(1)]
    layers = list(product(values, repeat=2))
    total = 0
    for size in range(5):
        for stack in product(layers, repeat=size):
            for background in values:
                color, transmission = prefix(stack, background)
                need(color == transfer(stack, background), 'independent transfer')
                need(0 <= color <= 1 and 0 <= transmission <= 1, 'physical bounds')
                need(prefix(stack, F(1))[0] - prefix(stack, F(0))[0] == transmission, 'background slope')
                total += 1
    A = ((F(1,2), F(1)), (F(1,2), F(0)))
    B = ((F(1,2), F(3,4)), (F(1,2), F(1,2)))
    zero = F(0)
    a, ta = prefix(A, zero)
    b, tb = prefix(B, zero)
    rev = tuple(transfer(tuple(reversed(s)), zero) for s in (A,B))
    cropped = tuple(transfer(s[1:], zero) for s in (A,B))
    need((a,b,ta,tb) == (F(1,2), F(1,2), F(1,4), F(1,4)), 'training twins')
    need(rev == (F(1,4),F(7,16)), 'held reverse')
    need(cropped == (F(0), F(1,4)), 'held crop')
    for q, c, bg in product(values, repeat=3):
        need(prefix(((q,c),(q,c)),bg)==prefix(((q*q,c),),bg), 'constant layer subdivision')
    need(transfer(A,zero) != sum((1-q)*c for q,c in reversed(A))*F(1,2), 'reject unordered opacity shortcut')
    need(transfer(A, zero) != transfer(tuple(reversed(A)), zero), 'reject reversed input')
    need(prefix(A, F(1))[0] != prefix(A, F(0))[0], 'reject discarded background')
    need(transfer(A, zero) != sum((1-q)*c for q,c in B), 'reject no prefix')
    print(f'cases={total}; subdivision=27; fit={a},{b}; transmission={ta},{tb}')
    print('held_reverse=' + ','.join(map(str,rev)))
    print('held_crop=' + ','.join(map(str,cropped)))

if __name__ == '__main__':
    main()
