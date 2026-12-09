import csv, os, tempfile, unittest
from python_engine.phase47_dashboard import run

class Phase47DashboardTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.path=os.path.join(self.tmp.name,'sample.csv')
        with open(self.path,'w',newline='',encoding='utf-8') as f:
            w=csv.DictWriter(f,fieldnames=['Region','Sales','Units']); w.writeheader(); w.writerows([
                {'Region':'North','Sales':'100','Units':'2'}, {'Region':'South','Sales':'200','Units':'4'},
                {'Region':'North','Sales':'150','Units':'3'}, {'Region':'West','Sales':'','Units':'1'}])
    def tearDown(self): self.tmp.cleanup()
    def test_kpi_count_with_filter(self):
        r=run(self.path,'kpi',{'metric':'count','filters':[{'column':'Region','operator':'equals','value':'North'}]})
        self.assertEqual(r['value'],2)
    def test_kpi_sum_numeric_filter(self):
        r=run(self.path,'kpi',{'metric':'sum','column':'Sales','filters':[{'column':'Sales','operator':'gte','value':'150'}]})
        self.assertEqual(r['value'],350)
    def test_filtered_chart(self):
        r=run(self.path,'chart',{'chart':{'type':'bar','x':'Region','y':'Sales','aggregation':'sum'},'filters':[{'column':'Region','operator':'contains','value':'or'}]})
        self.assertEqual(r['rows_after_filters'],2); self.assertEqual(r['chart']['values'],[250.0])
    def test_reject_invalid_filter_column(self):
        with self.assertRaises(ValueError): run(self.path,'kpi',{'filters':[{'column':'Unknown','operator':'equals','value':'x'}]})
    def test_reject_bad_numeric_filter(self):
        with self.assertRaises(ValueError): run(self.path,'kpi',{'filters':[{'column':'Sales','operator':'gt','value':'abc'}]})
    def test_empty_filter(self):
        r=run(self.path,'kpi',{'metric':'count','filters':[{'column':'Sales','operator':'is_empty'}]})
        self.assertEqual(r['value'],1)

if __name__=='__main__': unittest.main()
