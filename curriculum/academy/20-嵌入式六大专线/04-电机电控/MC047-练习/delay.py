from fractions import Fraction as F
from itertools import product
from math import comb


def replay(k, first, previous, n, delayed):
    x = first
    old = previous
    values = [x]
    for _ in range(n):
        sensed = old if delayed else x
        old, x = x, x - k*sensed
        values.append(x)
    return values


def basis(n, k):
    if n < 0:
        return F(0)
    return sum(comb(n-j, j)*(-k)**j for j in range(n//2+1))


def reference(k, x, previous, n, delayed):
    if not delayed:
        return x*(1-k)**n
    return basis(n,k)*x-k*basis(n-1,k)*previous


def check(actual, expected):
    if actual != expected:
        raise AssertionError((actual, expected))


if __name__ == '__main__':
    check(replay(F(1,2),1,1,5,False), [1,F(1,2),F(1,4),F(1,8),F(1,16),F(1,32)])
    check(replay(F(1,2),1,1,5,True), [1,F(1,2),0,-F(1,4),-F(1,4),-F(1,8)])
    check(replay(F(1,2),1,0,3,True), [1,1,F(1,2),0])
    check(replay(F(1),1,1,6,True), [1,0,-1,-1,0,1,1])
    check(replay(F(3,2),1,1,4,True), [1,-F(1,2),-2,-F(5,4),F(7,4)])
    count = 0
    for k, x, prev, late in product(map(lambda i:F(i,8),range(-4,21)),range(-3,4),range(-3,4),(False,True)):
        for n, value in enumerate(replay(k,x,prev,20,late)):
            check(value,reference(k,x,prev,n,late))
            count += 1
    print('fixed trajectories passed; exact independent values:',count)
