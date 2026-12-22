import tempfile,unittest
from pathlib import Path
from pages_ocr import merge,page_layout
from highschool import assess,check,disputed,RUBRIC
from audit import screen

def line(text,x,y,w=100):
    return dict(text=text,box=[[x,y],[x+w,y],[x+w,y+15],[x,y+15]])

class TestV2(unittest.TestCase):
    def test_columns(self):
        ls=[line('题目：选择',5,5),line('甲'*10,0,45),line('丙'*10,150,45),
            line('乙'*10,0,65),line('丁'*10,150,65),line('123',60,180)]
        d=merge([page_layout(ls,270,200)])
        self.assertEqual(d['title'],'选择')
        self.assertEqual(d['text'],''.join(c*10 for c in '甲乙丙丁'))
        self.assertEqual(len(d['excluded']),2)
    def test_continuation(self):
        pages=[page_layout([line(c*10,0,10)],100,100,i+1) for i,c in enumerate('甲乙丙')]
        d=merge(pages)
        self.assertEqual(len(d['locations']),1)
        self.assertEqual([s['page'] for s in d['locations'][0]],[1,2,3])
        self.assertEqual(len(merge(pages,[0,2])['locations']),2)
    def test_language_guard(self):
        self.assertTrue(disputed(dict(p=2,quote='勿以善小'),[dict(p=2,fragment='勿以善小而不为')]))
    def test_fact_guard(self):
        self.assertEqual(len(screen(dict(issues=[dict(id='B1',issue='不知名',suggestion='修改C2')]))),2)
    def test_resume(self):
        calls=[]
        evidence=dict(p=1,quote='甲乙')
        def call(stage,system,data):
            calls.append(stage)
            if stage=='01_paragraphs':
                return dict(overview='概括',alignment='扣题',paragraphs=[dict(**evidence,role='点题',point='主张')])
            if stage=='02_logic':
                return dict(nodes=[dict(**evidence,id='N1',type='中心论点',idea='观点')],edges=[],objection='无',revision='修改')
            if stage=='03_language':
                return dict(observations=[dict(**evidence,kind='问题',effect='存疑')],summary='评价')
            self.assertFalse(data['03_language']['observations'])
            return dict(overall='总评',dimensions={g:'评' for g in RUBRIC},marks={k:dict(**evidence,level=3,reason='依据') for g in RUBRIC.values() for k in g},feedback='建议')
        with tempfile.TemporaryDirectory() as folder:
            doc=dict(text='甲乙',uncertain=[dict(p=1,fragment='甲乙')])
            for resume in (False,True):
                result=assess(doc,call,Path(folder),resume)
                self.assertEqual(result['total'],45)
            self.assertEqual(len(calls),4)
    def test_bad_quote(self):
        with self.assertRaises(ValueError):
            check(2,dict(observations=[dict(p=1,quote='错')],summary='评价'),['对'])

if __name__=='__main__':
    unittest.main()
