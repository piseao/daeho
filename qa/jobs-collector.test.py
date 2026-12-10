import copy
import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location('collector', Path(__file__).resolve().parents[1] / 'tools/jobs/collector.py')
c = importlib.util.module_from_spec(spec)
spec.loader.exec_module(c)

class CollectorTests(unittest.TestCase):
    def setUp(self):
        self.source = {'id':'test','home':'https://example.org/','board':'https://example.org/board','feed':'https://example.org/rss','enabled':True,'adapter':'rss','maxItems':50,'intervalSeconds':1,'policy':{'mode':'index-only','evidence':'fixture'}}
        self.xml = '<rss><channel><item><guid>123</guid><title>서울 새빛교회 교육전도사 파트타임 모집</title><link>https://example.org/jobs/123</link><pubDate>Thu, 10 Dec 2026 00:00:00 +0000</pubDate><description>교회주소: 서울특별시 강남구. 기독교대한감리회. 지원자격: 재학생. 전화: 010-1234-5678. test@example.org</description></item></channel></rss>'
    def test_rss_and_redaction(self):
        row = c.parse_rss(self.xml,self.source)[0]
        self.assertEqual(row['sourceID'],'123')
        self.assertIn('교육전도사',row['roles'])
        self.assertNotIn('010-1234-5678',str(row))
        self.assertNotIn('test@example.org',str(row))
        self.assertEqual(row['denomination'],'기독교대한감리회')
        self.assertNotIn('description',row)
    def test_does_not_infer_school_denomination(self):
        row=c.extract('새빛교회 전도사 모집','',self.source)
        self.assertEqual(row['denomination'],'미확인')
        self.assertEqual(row['region'],'미확인')
    def test_xml_external_entities_rejected(self):
        with self.assertRaises(ValueError):c.parse_rss('<!DOCTYPE rss [<!ENTITY x SYSTEM "file:///etc/passwd">]><rss/>',self.source)
    def test_network_boundaries(self):
        for url in ['http://example.org/rss','https://evil.example/rss','https://user:pass@example.org/rss','https://example.org:444/rss']:
            with self.assertRaises(ValueError):c.safe_target(url,self.source)
    def test_failure_preserves_records(self):
        old={'version':1,'records':[{'id':'kept','church':'교회명 미확인','firstCollectedAt':'2026-12-01','bodyHash':'hash'}],'sourceStates':{}}
        initial=copy.deepcopy(old)
        def fail(*args):raise TimeoutError('fixture failure')
        out=c.collect({'sources':[self.source]},old,fetcher=fail,now='2026-12-10T00:00:00+00:00')
        self.assertEqual(out['records'],initial['records'])
        self.assertEqual(old,initial)
        self.assertEqual(out['lastRun']['errors'],['test'])

if __name__=='__main__':unittest.main()
