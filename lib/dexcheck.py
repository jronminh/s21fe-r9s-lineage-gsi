"""dexcheck.py ORIGINAL NEW ADDED: the rewritten dex must keep every reference of the original and add exactly ADDED."""
import collections, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import dexlib as D
def refs(p):
    return collections.Counter((str(c), k, str({'t': d.T, 'f': d.F, 'm': d.M, 's': d.S}[k][i])) for d in D.load(p) for c, k, i, _ in d.walk())
a, b = refs(sys.argv[1]), refs(sys.argv[2]); lost, added = a - b, b - a
print('references', sum(a.values()), 'lost', sum(lost.values()), 'added', sum(added.values()))
for x in added.elements(): print('  +', *x[:1], x[2])
assert a and not lost and sum(added.values()) == int(sys.argv[3])
