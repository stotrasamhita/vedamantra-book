r"""R0 avagraha breaks: one optional break before the run, none inside or after (user, 2026-12-08):
\-ऽ, \-ऽऽ, \-ऽऽऽ. A run that starts a line or follows a space keeps no break."""
import re, sys, collections
p = sys.argv[1]
b = open(p, 'rb').read(); s = b.decode('utf-8')
A = 'ऽ[॒॑᳚]*'
pat = re.compile(r'(\\-)?(' + A + r'(?:(?:\\-)?' + A + r')*)(\\-)?')
C = collections.Counter()
def f(m):
    run = m.group(2).replace('\\-', '')
    prev = s[m.start() - 1] if m.start() else '\n'
    lead = '' if prev in ' \t\r\n' else '\\-'
    new = lead + run
    if new != m.group(0): C[(m.group(0).count('ऽ'), m.group(0)[:2] == '\\-', m.group(0).endswith('\\-'), '\\-' in m.group(2))] += 1
    return new
t = pat.sub(f, s)
print(sum(C.values()), 'changed', dict(C))
if len(sys.argv) > 2: open(p, 'wb').write(t.encode('utf-8'))
