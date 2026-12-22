"""Independent evidence check. Never overwrite the proposed score."""
import json
from pathlib import Path
from highschool import COMMON,DIR,RUBRIC,STAGES,prepare,check_quote,require
from essay import save
from proof import read

def screen(result):
    import re
    flags=[]
    for i,item in enumerate(result['issues']):
        text=item['issue']+item['suggestion']
        if re.search('虚构|虚假|经核查|知名|广为人知|查无此人|人物真实性|人名可能|经查证',text):
            flags.append(dict(index=i,reason='外部事实未核实，禁止据此调整分数'))
        codes=set(re.findall(r'[A-E][1-4]',text))
        if codes and item['id'] not in codes:
            flags.append(dict(index=i,reason='指标编号与描述冲突，需核对'))
    return flags

def audit(doc,report,q,out):
    ctx=prepare(doc)
    ps=list(ctx['paragraphs'].values())
    data=dict(ctx,rubric=RUBRIC,draft=report['results'][STAGES[-1]],flagged=report['review_marks'])
    system=COMMON+(DIR/'05_audit.txt').read_text()
    save(out/'05_audit.input.json',dict(system=system,data=data))
    result=q('05_audit',system,data)
    for issue in result['issues']:
        require(issue['id'] in data['draft']['marks'],'无效指标')
        check_quote(issue,ps)
        require(issue['issue'] and issue['suggestion'],'缺复核意见')
    save(out/'05_audit.output.json',result)
    report['audit_flags']=screen(result)
    report['audit']=result
    if result['issues']:
        report['status']='needs_review'
    save(out/'report.json',report)
    return result

if __name__=='__main__':
    import argparse
    from grade import Qwen
    p=argparse.ArgumentParser()
    p.add_argument('out',type=Path)
    p.add_argument('--interface')
    args=p.parse_args()
    q=Qwen(args.interface)
    q.thinking=False
    d=args.out
    result=audit(read(d/'proof.json' if (d/'proof.json').exists() else d/'source.json'),read(d/'report.json'),q,d)
    print(result['summary'])
