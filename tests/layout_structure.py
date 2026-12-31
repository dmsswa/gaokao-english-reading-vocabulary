"""Verify the redesigned explorer has unique controls and progression groups."""
from html.parser import HTMLParser
from pathlib import Path
import re,json
ROOT=Path(__file__).resolve().parents[1]
class Parser(HTMLParser):
    VOID={'area','base','br','col','embed','hr','img','input','link','meta','param','source','track','wbr'}
    def __init__(self):super().__init__();self.stack=[];self.ids={}
    def handle_starttag(self,tag,attrs):
        attrs=dict(attrs);ident=attrs.get('id');classes=attrs.get('class','').split()
        if ident:
            assert ident not in self.ids,ident
            self.ids[ident]=([x[1] for x in self.stack if x[1]],[c for x in self.stack for c in x[2]])
        if tag not in self.VOID:self.stack.append((tag,ident,classes))
    def handle_endtag(self,tag):
        for i in range(len(self.stack)-1,-1,-1):
            if self.stack[i][0]==tag:
                del self.stack[i:];break
def check(path,private=False):
    s=Path(path).read_text('utf8')
    p=Parser();p.feed(s)
    for x in ['query','match','unit','band']:assert 'search-primary' in p.ids[x][1],x
    for x in ['pos','cefr','theme','signal','compare','toggle','add','rules','logic']:
        assert 'advanced' in p.ids[x][0],x
    for x in ['status','reset']:assert 'advanced' not in p.ids[x][0],x
    for x in ['multi','info','refinfo','reason']:assert 'reader-meta' in p.ids[x][1],x
    for x in ['year','doc','contexts']:assert 'detail-body' in p.ids[x][0],x
    for x in ['export','metric-toggle','total','range','page','next','prev','help','reader-stats']:assert x in p.ids,x
    assert 'class="advanced-disclosure" id="advanced" open' not in s
    indexed=json.loads(re.search(r'^const \{docs,occ,rows\}=(.*);$',s,re.M).group(1))
    assert len(indexed['docs'])==118 and len(indexed['rows']['lemma'])==4774 and len(indexed['rows']['form'])==6470
    assert ('const privateOriginals=' in s)==private
    assert '词族等级 · BNC/COCA' in s and '[bands,levels,ts.length?' in s and 'class="family-cell"' not in s
    assert 'workspace-grid' in p.ids['filters'][0] and 'results-panel' in p.ids['list'][0]
    print('PASS layout controls, reader groups, aggregate counts', 'private' if private else 'public')
if __name__=='__main__':
    import sys
    check(sys.argv[1] if len(sys.argv)>1 else ROOT/'site/index.html',len(sys.argv)>2 and sys.argv[2]=='private')
