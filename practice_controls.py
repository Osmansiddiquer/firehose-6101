"""Restore the publicly visible controls of licensed reading exercises.

No upstream JavaScript, hidden controls, grader data, or checked values are copied.
The independent answer key is separately authored and only used for optional practice feedback.
"""
import json, re, html as escape
from pathlib import Path
from html.parser import HTMLParser
from lxml import html
ROOT=Path(__file__).resolve().parent

def manifest(originals, pages):
    result={}
    for file in sorted(Path(originals).glob('*.html')):
        slug=file.stem
        if '/fall26/readings/'+slug not in pages: continue
        doc=html.parse(str(file))
        for q in doc.xpath('//div[starts-with(@id,"cs_qdiv_") and contains(concat(" ",normalize-space(@class)," ")," question ")]'):
            qid=q.get('id')[8:]
            if not re.fullmatch(r'[A-Za-z0-9_]+',qid): raise ValueError(qid)
            cls=q.get('class').split()
            t=next((c[9:] for c in cls if c.startswith('question-')),None)
            if t not in {'multiplechoice','pythonic','smallbox','bigbox','pythoncode'}: continue
            node=q.xpath('.//*[@id="'+qid+'_rendered_question"]')[0]
            choices=node.xpath('.//input[@type="checkbox" or @type="radio"]')
            select=node.xpath('.//select')
            if choices:
                kind=choices[0].get('type')
                if any(x.get('type')!=kind for x in choices):raise ValueError(qid)
                data={'kind':kind,'count':len(choices)}
            elif select:
                assert len(select)==1
                options=[{'value':x.get('value',''),'label':x.text_content()} for x in select[0].xpath('./option')]
                assert options and len(options)<=100
                data={'kind':'select','options':options}
            elif t=='pythoncode':
                data={'kind':'code'}
                assert node.xpath('.//div[contains(concat(" ",normalize-space(@class)," ")," embedded_ace_code ")]')
            elif t=='bigbox':
                assert node.xpath('.//textarea')
                data={'kind':'textarea'}
            else:
                assert node.xpath('.//input[@type="text"]')
                data={'kind':'text','size':50 if t=='pythonic' else 30}
            result.setdefault(slug,{})[qid]=data
    return result

class QuestionSpans(HTMLParser):
    """Identify exact native question source ranges without reserializing whole pages."""
    def __init__(self,s):
        super().__init__(convert_charrefs=False)
        self.starts=[0]
        for m in re.finditer(r'\n',s): self.starts.append(m.end())
        self.s=s;self.stack=[];self.out={}
        self.feed(s);self.close()
    def pos(self):
        l,c=self.getpos();return self.starts[l-1]+c
    def handle_starttag(self,t,attrs):
        if t!='div':return
        ident=dict(attrs).get('id','')
        self.stack.append((ident if ident.startswith('cs_qdiv_') else '',self.pos()))
    def handle_endtag(self,t):
        if t!='div' or not self.stack:return
        ident,start=self.stack.pop()
        if ident:self.out[ident[8:]]=(start,self.s.index('>',self.pos())+1)

def insert_controls(fragment,qid,spec,key):
    root=html.fragment_fromstring(fragment)
    wrapper=root.xpath('.//*[@id="'+qid+'_rendered_question"]')[0]
    label='catsoop_prompt_'+qid
    root.set('data-fh-practice',qid)
    kind=spec['kind'];root.set('data-fh-kind',kind)
    def add(tag,attrs,tail=None):
        x=html.Element(tag,**attrs)
        if tail:x.tail=tail
        return x
    if kind in {'radio','checkbox'}:
        # Existing CC BY-SA option labels already survived sanitization intact.
        # Restore the controls *inside* those labels, preserving math and code markup.
        children=[x for x in wrapper if x.get('id') not in {'catsoop_preamble_'+qid,label} and x.tag=='div']
        if kind=='radio' and len(children)==1: children=list(children[0].xpath('./div'))
        if len(children)!=spec['count']:raise ValueError(f'{qid}: expected {spec["count"]} options; got {len(children)}')
        for n,opt in enumerate(children):
            old_text=opt.text;opt.text=None
            control=add('input',{'type':kind,'name':'fh_'+qid if kind=='radio' else f'fh_{qid}_{n}','id':f'fh_{qid}_{n}','value':str(n),'data-fh-answer':'','autocomplete':'off'})
            lab=add('label',{'for':f'fh_{qid}_{n}'})
            lab.text=old_text
            for child in list(opt):opt.remove(child);lab.append(child)
            opt.set('class','fh-practice-option')
            opt.append(control);opt.append(lab)
        wrapper.set('role','group');wrapper.set('aria-labelledby',label)
    elif kind=='select':
        node=add('select',{'id':'fh_'+qid,'aria-labelledby':label,'data-fh-answer':'','autocomplete':'off'})
        for opt in spec['options']:
            x=add('option',{'value':opt['value'] if opt['value']!='-1' else ''})
            x.text=opt['label'];node.append(x)
        wrapper.append(node)
    elif kind=='text':
        wrapper.append(add('input',{'type':'text','id':'fh_'+qid,'size':str(spec['size']),'aria-labelledby':label,'data-fh-answer':'','autocomplete':'off','spellcheck':'false'}))
    elif kind in {'textarea','code'}:
        x=add('textarea',{'id':'fh_'+qid,'rows':'10' if kind=='textarea' else '14','cols':'60','aria-labelledby':label,'data-fh-answer':'','spellcheck':'false','autocomplete':'off'})
        if kind=='code':
            editor=wrapper.xpath('.//*[@id="editor'+qid+'"]')[0]
            x.text=editor.text_content()
            parent=editor.getparent()
            if parent.get('id')=='container'+qid:
                parent.drop_tree()
            else:editor.drop_tree()
            x.set('data-fh-code','')
        wrapper.append(x)
    else:raise ValueError(kind)
    buttons=root.xpath('.//*[@id="'+qid+'_buttons"]')
    if len(buttons)!=1:raise ValueError('buttons missing: '+qid)
    if key:
        b=add('button',{'type':'button','data-fh-check':''})
        b.text='Check answer';b.tail=' ';buttons[0].append(b)
    b=add('button',{'type':'button','data-fh-save':''});b.text='Save answer';b.tail=' ';buttons[0].append(b)
    status=add('span',{'data-fh-status':'','role':'status','aria-live':'polite'});buttons[0].append(status)
    if key:
        feedback=add('p',{'data-fh-feedback':'','role':'status','aria-live':'polite'});root.append(feedback)
    else:
        note=add('span',{'class':'fh-practice-self'});note.text=' Self-assessment only; no verified answer key.';buttons[0].append(note)
    loading=root.xpath('.//*[@id="'+qid+'_loading_wrapper"]')
    for x in loading:x.drop_tree()
    root.set('data-fh-checkable','yes' if key else 'no')
    return html.tostring(root,encoding='unicode',method='html')

def restore(pages,assets,descriptors,keys):
    totals={}
    patches={}
    for slug, qmap in descriptors.items():
        route='/fall26/readings/'+slug;s=pages[route]
        ranges=QuestionSpans(s).out
        if set(qmap)!={q for q,(a,b) in ranges.items() if re.search(r'class="question question-(multiplechoice|pythonic|smallbox|bigbox|pythoncode)"',s[a:a+150])}:
            raise ValueError(f'Question coverage mismatch {slug}: {set(qmap)-set(ranges)}')
        replacements=[]
        for q,spec in qmap.items():
            a,b=ranges[q];key=keys.get(slug+'/'+q)
            replacements.append((a,b,insert_controls(s[a:b],q,spec,key)))
            totals[spec['kind']]=totals.get(spec['kind'],0)+1
        # JS operates on UTF-16, unlike Python's Unicode codepoint indices.
        offset=lambda i: len(s[:i].encode('utf-16-le'))//2
        patches[route]=[[offset(a),offset(b),out] for a,b,out in sorted(replacements,reverse=True)]

    for name,mime in [('practice.js','text/javascript; charset=utf-8'),('practice.css','text/css; charset=utf-8')]:
        assets['/assets/'+name]={'type':mime,'text':(ROOT/'lib'/name).read_text()}
    assets['/assets/practice-keys.json']={'type':'application/json; charset=utf-8','text':json.dumps(keys,separators=(',',':'),ensure_ascii=False)}
    if sum(totals.values())!=131:raise ValueError(f'Expected 131 fields, got {totals}')
    print('Restored:',totals,'independent checks:',len(keys),flush=True)
    return patches

if __name__=='__main__':
    import sys
    pages=json.loads((ROOT.parent/'firehose-6101/native/pages.json').read_text())
    data=manifest(sys.argv[1],pages)
    (ROOT/'practice-controls.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
    print(sum(map(len,data.values())),'public exercise descriptors')
