import unittest
from argument import prepare,evaluate
from proof import reconcile

class ArgumentTests(unittest.TestCase):
    def test_modes(self):
        d={'text':'文章'}
        for label in ['内容评价','题文呼应','命题扣题']:
            ctx=prepare(d)
            self.assertEqual(ctx['mode'],label)
            self.assertEqual(sum(t[0] for t in ctx['rubric'].values()),60)
            d['title' if label=='内容评价' else 'topic']='重复'

    def test_alignment(self):
        raw={'text':'一天早晨。\n味气，呼气。'}
        visual='一天早晨！\n吸气，呼气。'
        self.assertEqual(reconcile(raw,visual,{})['text'],raw['text'])
        self.assertEqual(reconcile(raw,visual,{'4':['。','吸']})['text'],'一天早晨。\n吸气，呼气。')

    def test_keep_uncertain(self):
        raw={'text':'今天晴朗。'}
        d=reconcile(raw,'今夭晴朗。',{})
        self.assertEqual(d['text'],raw['text'])
        self.assertEqual(d['uncertain'][0]['p'],1)

    def test_grade(self):
        d={'text':'重复并非停滞。'}
        def fake(stage,system,data):
            if stage=='analysis':
                return dict(nodes=[{'p':1}],edges=[])
            return dict(traits={k:dict(p=1,quote='重复并非',reason='点题',score=v[0]) for k,v in data['rubric'].items()},feedback='补足证据')
        self.assertEqual(evaluate(d,fake)['total'],60)
