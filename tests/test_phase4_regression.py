import unittest
from datetime import date, timedelta
from db import connect, init_db, insert_candidates, list_candidates, change_stage
from logic import import_csv, validate, overdue, metrics

class RegressionTests(unittest.TestCase):
    def setUp(self):
        self.conn=connect(':memory:')
        init_db(self.conn)
    def tearDown(self): self.conn.close()
    def candidate(self, email='one@example.test'):
        return validate({'name':'Candidate One','email':email,'role':'Operations Associate',
          'stage':' applied ','applied_date':(date.today()-timedelta(days=3)).isoformat(),
          'next_followup':(date.today()-timedelta(days=1)).isoformat(),'owner':'Recruiter A'})
    def test_normalization(self):
        r=self.candidate()
        self.assertEqual(r['stage'],'Applied')
    def test_import_exceptions(self):
        headers='name,email,role,stage,applied_date,last_contact,next_followup,owner'
        d=date.today().isoformat()
        rows=[f'A,a@example.test,Ops,applied,{d},,,',
              f'B,a@example.test,Ops,applied,{d},,,',
              f'C,not-email,Ops,applied,{d},,,']
        valid,issues,corrections=import_csv('\n'.join([headers]+rows))
        self.assertEqual((len(valid),len(issues)),(1,2))
        self.assertTrue(corrections)
    def test_duplicate_database(self):
        r=self.candidate()
        self.assertEqual(insert_candidates(self.conn,[r,r]),1)
    def test_stage_audit_and_persistence(self):
        insert_candidates(self.conn,[self.candidate()])
        cid=list_candidates(self.conn)[0]['id']
        self.assertTrue(change_stage(self.conn,cid,'Interview','Test transition'))
        self.assertEqual(list_candidates(self.conn)[0]['stage'],'Interview')
        self.assertEqual(self.conn.execute('SELECT COUNT(*) FROM activity').fetchone()[0],1)
    def test_overdue(self):
        r=self.candidate();r['id']=1
        self.assertEqual(len(overdue([r])),1)
        self.assertEqual(metrics([r])['overdue'],1)
    def test_future_date_record_editor(self):
        from db import init_phase3,edit_candidate
        init_phase3(self.conn)
        insert_candidates(self.conn,[self.candidate()])
        cid=list_candidates(self.conn)[0]['id']
        with self.assertRaises(ValueError):
            edit_candidate(self.conn,cid,{'applied_date':(date.today()+timedelta(days=1)).isoformat()},'Test')
    def test_correction_audit(self):
        from db import init_phase3,edit_candidate
        init_phase3(self.conn)
        insert_candidates(self.conn,[self.candidate()])
        cid=list_candidates(self.conn)[0]['id']
        self.assertEqual(edit_candidate(self.conn,cid,{'name':'Candidate Updated'},'Correct name'),1)
        self.assertEqual(self.conn.execute('SELECT COUNT(*) FROM record_corrections').fetchone()[0],1)

if __name__=='__main__': unittest.main()
