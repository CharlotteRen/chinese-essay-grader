"""Grade argumentative essays on a project-specific 60 point scale."""
import argparse,json
from pathlib import Path
from grade import Qwen
from pipeline import ROOT,require,check_quote

def prepare(doc):
    topic=doc.get('topic','').strip()
    title=doc.get('title','').strip()
    mode='命题扣题' if topic else '题文呼应' if title else '内容评价'
    focus={'命题扣题':'逐项检查命题材料核心关系及写作任务，不用标题替代材料',
           '题文呼应':'仅看文章是否兑现标题提出的问题，禁止判断考试是否偏题',
           '内容评价':'只看中心是否明确、内容是否聚焦，禁止评价扣题'}[mode]
    rubric={mode:[8,focus],'立意与思辨':[12,'辨析概念、限定条件、回应异议、独立见解'],
            '论据与推理':[16,'材料是否具体、典型、能证明观点，关键因果是否成立'],
            '篇章结构':[12,'主张推进、反方转折、段间逻辑、首尾深化'],
            '语言表达':[12,'论述准确、语句通顺、修辞有助论证。排除不确定的识别错误']}
    paras=[s.strip() for s in doc['text'].splitlines() if s.strip()]
    require(paras,'空作文')
    return dict(mode=mode,title=title,topic=topic,paragraphs=dict(enumerate(paras,1)),
                uncertain=doc.get('uncertain',[]),rubric=rubric)

def evaluate(doc,call):
    ctx=prepare(doc)
    ps=list(ctx['paragraphs'].values())
    def task(name,data,extra=''):
        system=(ROOT/'prompts'/('argument'+name+'.txt')).read_text()+extra
        return call('analysis' if not name else 'score',system,data)
    graph=task('',ctx)
    require([n['p'] for n in graph['nodes']]==list(ctx['paragraphs']),'段号错误')
    for e in graph['edges']:
        require(e['from'] in ctx['paragraphs'] and e['to'] in ctx['paragraphs'],'关系引用不存在的段落')
    template={'traits':{k:dict(p=1,quote='连续原文',reason='理由',score=0) for k in ctx['rubric']},'feedback':'建议'}
    score=task('_score',dict(ctx,analysis=graph),'\n模板：'+json.dumps(template,ensure_ascii=False))
    traits=score['traits']
    require(traits.keys()==ctx['rubric'].keys(),'评分项不齐')
    for key,t in traits.items():
        check_quote(t,ps)
        require(type(t['score']) is int and 0<=t['score']<=ctx['rubric'][key][0] and t['reason'].strip(),key+'分数无效')
    return dict(**ctx,analysis=graph,**score,total=sum(t['score'] for t in traits.values()),maximum=60)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('inputs',nargs='+',type=Path)
    p.add_argument('--interface')
    p.add_argument('--topic')
    p.add_argument('--title')
    p.add_argument('--out',type=Path,default=Path('runs'))
    a=p.parse_args()
    a.out.mkdir(exist_ok=True,parents=True)
    q=Qwen(a.interface)
    q.thinking=False
    for path in a.inputs:
        doc=json.loads(path.read_text()) if path.suffix=='.json' else {'text':path.read_text()}
        for k in ['topic','title']:
            if getattr(a,k) is not None:
                doc[k]=getattr(a,k)
        q.checkpoint=a.out/(path.stem+'-argument.json')
        q.usage={}
        res=evaluate(doc,q)
        res.update(tokens=q.usage,model='qwen3.8-flash',thinking=False)
        q.checkpoint.write_text(json.dumps(res,ensure_ascii=False,indent=2))
        print(path,res['total'],flush=True)
