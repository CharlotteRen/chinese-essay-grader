"""Readable assessment with evidence and review flags."""
from highschool import RUBRIC
from proof import read
from pathlib import Path

def trait_table_text():
    # Adapted from Yang et al., HiFTS hifts/prompts.py::trait_table_text
    # https://github.com/Atiyahsama/HiFTS (CC BY 4.0). High-school items are local.
    return "\n".join(f"{code}: {definition}" for group in RUBRIC.values()
                     for code,definition in group.items())

def table_text(text):
    return str(text).replace('|','｜').replace('\n',' ')

def render(report,source):
    result=report['results']
    outline=result['01_paragraphs']
    logic=result['02_logic']
    scores=result['04_marks']
    lines=[f"# {source.get('title') or '未提供标题'} · 高中议论文评阅",
           f"**初评 {report['total']}/60**　{report['mode']}　|　{'待复核' if report['status']=='needs_review' else '已完成自动检查'}",
           '分项采用项目试用量表。标记为待复核的结论不宜直接用于正式打分。',
           '## 1　审题和段落',outline['overview'],outline['alignment'],
           '|段号|功能|对全文的贡献|','|---|---|---|']
    for p in outline['paragraphs']:
        lines.append(f"|{p['p']}|{table_text(p['role'])}|{table_text(p['point'])}|")
    lines.extend(['## 2　论证关系','|节点|位置|作用|主张或依据|','|---|---|---|---|'])
    for n in logic['nodes']:
        lines.append(f"|{n['id']}|第{n['p']}段|{n['type']}|{table_text(n['idea'])}|")
    for e in logic['edges']:
        lines.extend([f"**{e['source']} → {e['target']} · {e['relation']}**",e['bridge'],'需检查的推理环节　'+e.get('gap','')])
    lines.extend(['## 3　语言证据'])
    for x in result['03_language']['observations']:
        if x in report['pending_language']:
            continue
        lines.extend([f"**第{x['p']}段 · {x['kind']}**　「{x['quote']}」",x['effect']])
        if x.get('revision'):
            lines.append('可尝试改为「'+x['revision']+'」')
    lines.extend([f"另有 {len(report['pending_language'])} 条意见涉及识别分歧，已从评分依据中移出。",'## 4　分项初评',
        '每项 0–4 分，依次表示未体现、较弱、部分达成、主要达成和充分达成。'])
    for group,items in RUBRIC.items():
        lines.extend([f"### {group}　{report['scores'][group]}/{4*len(items)}",
            '|指标|等级|证据|初评依据|','|---|---|---|---|'])
        for code,trait in items.items():
            t=scores['marks'][code]
            flag='（待查）' if code in report['review_marks'] else ''
            lines.append(f"|{code} {trait}{flag}|{t['level']}|第{t['p']}段「{table_text(t['quote'])}」|{table_text(t['reason'])}|")
    lines.extend(['## 5　复核与修改',report['feedback']])
    for i,x in enumerate(report.get('audit',{}).get('issues',[])):
        flags=[f['reason'] for f in report['audit_flags'] if f['index']==i]
        if any('外部事实' in f for f in flags):
            lines.append('有一条涉及外部事实的复核意见未经验证，已隔离，不能据此改分。')
        else:
            lines.append(x['suggestion']+('（指标编号须人工核对）' if flags else ''))
    lines.extend(['## 附录　指标速查','```text\n'+trait_table_text()+'\n```'])
    return '\n'.join(line if line.startswith('|') else '\n'+line+'\n' for line in lines)

if __name__=='__main__':
    import sys
    d=Path(sys.argv[1])
    (d/'report.md').write_text(render(read(d/'report.json'),read(d/'source.json')))
