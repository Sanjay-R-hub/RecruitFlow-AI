import unittest
from datetime import date
from logic import import_csv, overdue, metrics, validate
from db import connect, init_db, insert_candidates, list_candidates, change_stage

class RecruitFlowTests(unittest.TestCase):
    def test_validation(self):
        record={'name':'A','email':'A@EXAMPLE.COM','role':'Ops','stage':'Applied','applied_date':'2026-12-01'}
        self.assertEqual(validate(record)['email'],'a@example.com')
        record['email']='invalid'
        with self.assertRaises(ValueError): validate(record)
    def test_csv_duplicate(self):
        text='name,email,role,stage,applied_date,last_contact,next_followup,owner\nA,a@example.com,Ops,Applied,2026-12-01,,,R\nB,a@example.com,Ops,Applied,2026-12-01,,,R\n'
        valid,issues, corrections=import_csv(text)
        self.assertEqual((len(valid),len(issues)),(1,1))
    def test_overdue(self):
        r={'stage':'Applied','next_followup':'2026-12-01','owner':'R'}
        self.assertEqual(metrics([r],date(2026,12,3))['overdue'],1)
        self.assertEqual(len(overdue([r],date(2026,12,3),threshold_days=3)),0)
    def test_database_and_audit(self):
        c=connect(':memory:');init_db(c)
        row=validate({'name':'A','email':'a@example.com','role':'Ops','stage':'Applied','applied_date':'2026-12-01'})
        self.assertEqual(insert_candidates(c,[row,row]),1)
        cid=list_candidates(c)[0]['id']
        self.assertTrue(change_stage(c,cid,'Interview','Test'))
        self.assertEqual(c.execute('SELECT COUNT(*) FROM activity').fetchone()[0],1)
        c.close()
if __name__=='__main__': unittest.main()
