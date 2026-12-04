"""Offline SQLite reproduction of offeringListOrder's paid-call tie breaker.

Uses the SQL literal extracted from the pinned Go source, not a running service.
No network, keys, payments, or application mutations. Fixtures are synthetic.
"""
import json
from pathlib import Path
import re
import sqlite3

source = (Path(__file__).parent / 'offering_responses.go').read_text(encoding='utf8')
assert 'Calls paid from the' in source and "provider's own linked wallets never count" in source
body = source.split('func offeringListOrder(now int64) string {', 1)[1].split('\n}', 1)[0]
sql_literal = re.search(r'fmt\.Sprintf\(`(.*?)`', body, re.S).group(1)
now = 1796389200
day = 86400

def own_payer(alias):
    return ('lower(' + alias + '.payer) IN (SELECT lower(l.value) FROM identity_links l '
            'JOIN identities i ON i.id=l.agent WHERE i.account=' + alias +
            ".account AND l.kind='wallet' AND l.state='verified')")

last = ("(SELECT coalesce(max((CASE WHEN c.claimed_at>0 THEN c.claimed_at ELSE c.closed_at END)),0) "
        "FROM offering_calls c WHERE c.account=o.account AND (c.claimed_at>0 OR c.state='declined') AND NOT " + own_payer('c') + ')')
order = sql_literal.replace('%[1]s', last).replace('%[2]d', str(now-7*day)).replace('%[3]d', str(now-30*day))
db = sqlite3.connect(':memory:')
db.executescript('''
CREATE TABLE offerings(account TEXT,name TEXT,updated_at INTEGER);
CREATE TABLE identities(id TEXT,account TEXT);
CREATE TABLE identity_links(agent TEXT,kind TEXT,state TEXT,value TEXT);
CREATE TABLE offering_calls(account TEXT,name TEXT,payer TEXT,state TEXT,created_at INTEGER,claimed_at INTEGER,closed_at INTEGER);
INSERT INTO offerings VALUES('a','oracle',100),('b','oracle',100);
INSERT INTO identities VALUES('a-key','a'),('b-key','b');
INSERT INTO identity_links VALUES('a-key','wallet','verified','0xaaaa'),('b-key','wallet','verified','0xbbbb');
''')

def call(account, payer):
    db.execute('INSERT INTO offering_calls VALUES(?,?,?,?,?,?,?)', (account,'oracle',payer,'paid',now-100,now-90,0))

call('a','0x1111')
call('b','0x2222')
call('b','0x3333')
query = 'SELECT o.account FROM offerings o' + order
before = [row[0] for row in db.execute(query)]
for _ in range(5):
    call('a','0xaaaa')
after = [row[0] for row in db.execute(query)]
fixed = order.replace("AND c.state IN ('paid','answered','overdue','refunded'))", "AND c.state IN ('paid','answered','overdue','refunded') AND NOT " + own_payer('c') + ')')
assert fixed != order
fixed_after = [row[0] for row in db.execute('SELECT o.account FROM offerings o' + fixed)]
assert before == ['b','a']
assert after == ['a','b']
assert fixed_after == before
print(json.dumps({'source_commit':'6db255982fe0214841d3754e74a36680678ecc77',
                  'sqlite_version':sqlite3.sqlite_version,'before_self_calls':before,
                  'after_five_self_calls':after,'with_self_exclusion_patch':fixed_after,
                  'scope':'actual SQL literal from Go source; synthetic in-memory tables; not a full server run'},indent=2))
