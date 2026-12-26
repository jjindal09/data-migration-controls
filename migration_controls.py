"""Small reproducible migration audit: source/target comparison in SQLite.
Synthetic row-level fixture; read-only queries after temp table setup.
Run python migration_controls.py or python migration_controls.py --test.
"""
import sqlite3, json, argparse, unittest
SOURCE=[("A","EUR",100),("B","EUR",100),("C","EUR",200),
        ("D","GBP",700),("E","GBP",900),("F","EUR",450)]
GOOD=list(SOURCE)
BAD=[("A","EUR",100),("A","EUR",100),("C","EUR",200),
     ("D","GBP",700),("E","GBP",900),("F","EUR",450)]
ALTERED=[("A","EUR",90),("B","EUR",110),("C","EUR",200),
         ("D","GBP",700),("E","GBP",900),("F","EUR",450)]
def audit(source,target):
    con=sqlite3.connect(":memory:")
    con.execute("CREATE TABLE source(id TEXT,currency TEXT,amount_cents INTEGER)")
    con.execute("CREATE TABLE target(id TEXT,currency TEXT,amount_cents INTEGER)")
    con.executemany("INSERT INTO source VALUES (?,?,?)",source)
    con.executemany("INSERT INTO target VALUES (?,?,?)",target)
    def qry(sql):return [list(x) for x in con.execute(sql)]
    totals_source=qry("SELECT currency, COUNT(*), SUM(amount_cents) FROM source GROUP BY currency ORDER BY currency")
    totals_target=qry("SELECT currency, COUNT(*), SUM(amount_cents) FROM target GROUP BY currency ORDER BY currency")
    missing=qry("SELECT DISTINCT s.id FROM source s WHERE NOT EXISTS (SELECT 1 FROM target t WHERE t.id=s.id)")
    extra=qry("SELECT DISTINCT t.id FROM target t WHERE NOT EXISTS (SELECT 1 FROM source s WHERE s.id=t.id)")
    duplicates=qry("SELECT id,COUNT(*) FROM target GROUP BY id HAVING COUNT(*)<>1")
    source_duplicates=qry("SELECT id,COUNT(*) FROM source GROUP BY id HAVING COUNT(*)<>1")
    differing=qry("""SELECT s.id,s.currency,s.amount_cents,t.currency,t.amount_cents
        FROM source s JOIN target t ON t.id=s.id
        WHERE s.currency<>t.currency OR s.amount_cents<>t.amount_cents ORDER BY s.id""")
    null_ids=qry("SELECT 'source',COUNT(*) FROM source WHERE id IS NULL UNION ALL SELECT 'target',COUNT(*) FROM target WHERE id IS NULL")
    result={"group_totals_source":totals_source,"group_totals_target":totals_target,
      "aggregate_reconciliation":totals_source==totals_target,"missing_keys":missing,
      "extra_keys":extra,"target_duplicate_keys":duplicates,"source_duplicate_keys":source_duplicates,
      "value_differences":differing,"null_ids":null_ids,
      "passed": totals_source==totals_target and not any([missing,extra,duplicates,source_duplicates,differing]) and all(x[1]==0 for x in null_ids)}
    con.close();return result
class Tests(unittest.TestCase):
    def test_correct(self):self.assertTrue(audit(SOURCE,GOOD)["passed"])
    def test_missing_offsetting_duplicate(self):
        r=audit(SOURCE,BAD);self.assertTrue(r["aggregate_reconciliation"]);self.assertFalse(r["passed"]);self.assertEqual(r["missing_keys"],[["B"]]);self.assertEqual(r["target_duplicate_keys"],[["A",2]])
    def test_offsetting_value_changes(self):
        r=audit(SOURCE,ALTERED);self.assertTrue(r["aggregate_reconciliation"]);self.assertFalse(r["passed"]);self.assertEqual(len(r["value_differences"]),2)
    def test_null(self):
        r=audit(SOURCE,GOOD+[(None,"EUR",100)]);self.assertFalse(r["passed"])
    def test_extra(self):
        r=audit(SOURCE,GOOD+[("Z","GBP",100)]);self.assertEqual(r["extra_keys"],[["Z"]]);self.assertFalse(r["passed"])
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--test",action="store_true");args=p.parse_args()
    if args.test:unittest.main(argv=["migration_controls"],verbosity=2)
    else:print(json.dumps({"good":audit(SOURCE,GOOD),"offset_duplicate":audit(SOURCE,BAD),"offset_amount":audit(SOURCE,ALTERED)},indent=2))
