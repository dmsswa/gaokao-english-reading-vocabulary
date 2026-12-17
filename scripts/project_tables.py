"""Private-side projection of known v0.5 research files. Review inputs before distribution."""
from pathlib import Path
from collections import Counter
import csv, re, sys, json, hashlib

source, out = map(Path, sys.argv[1:3])
v5 = source/'v0.5/data'
dest = out/'data'
if dest.exists() and any(dest.iterdir()):
    raise ValueError("Choose an empty destination")
log = []
hashes=json.loads(Path(__file__).with_name("input_hashes.json").read_text("utf8"))
for name, digest in hashes.items():
    if hashlib.sha256((source/name).read_bytes()).hexdigest()!=digest:
        raise ValueError("Different input version: "+name)


def read(file):
    with file.open(encoding='utf-8-sig', newline='') as f:
        yield from csv.DictReader(f)


def save(name, cols, rows, origin):
    file = dest/(name+'.csv')
    file.parent.mkdir(parents=True, exist_ok=True)
    with file.open('w', encoding='utf-8-sig', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(cols)
        count = 0
        for row in rows:
            assert len(row) == len(cols)
            writer.writerow(row)
            count += 1
    log.append([name,count,origin,hashlib.sha256(file.read_bytes()).hexdigest()])


def index(filename, field, order):
    items=sorted(read(v5/(filename+'.csv')),key=lambda r:tuple(r[k] for k in order))
    return {row[field]:str(i) if field=='topic_id' else 'M%05d'%(i+1)
            for i,row in enumerate(items)}


mapping=index('form_lemma_map','mapping_id',['form','lemma','pos','alternate_lemma'])
topics=index('topic_summary','topic_id',['field','parent','label'])
assert len(mapping)==6473
exclude=set('example example2 example_index example_sentence context context_key context_examples context_note penn_context penn_filename filename lemma_audit_occurrence_ids lemma_audit_notes sentence_text context_review 原文窗口 例句来源 occurrence_id char_start char_end manual_notes'.split())
nc=set('learning_reason head band families family_band family_matches relation in23 v1_band v1_head v2_head v2_band 词族等级 bnc_coca_family_head bnc_coca_band_v1_0_0'.split())
bnc=set('BNC每百万词 相对BNC倍数 去一年最低倍数 v04_BNC_pm v04_ratio bnc_frequency_per_million bnc_relative_ratio'.split())
keys=set('word lemma pos pos_fine pos_coarse item unit 单词 词性代码 词元及词性 surface_lower form spelling'.split())
skip={'contexts','contexts_LOCAL_ONLY','candidate_contexts','lemma_contexts','pattern_contexts','new_contexts','alignment_excluded_audit','version_all','version_diff','version_review','segment_check'}
groups={'v05':v5,'lemma':source/'ProjectA','form':source/'output_v0_1_1',
        'selection':source/'src','input':source/'ProjectA/input'}
for group, folder in groups.items():
    for f in sorted(folder.glob('*.csv')):
        name=f.stem
        if f.relative_to(source).as_posix() not in hashes or name in skip:
            continue
        with f.open(encoding='utf-8-sig',newline='') as handle:
            names=next(csv.reader(handle))
        drop=exclude-({'filename'} if name=='target_manifest' else set())
        cols=[k for k in names if k not in drop]
        if group=='v05' and name=='family_match':
            parts=[('bnccoca',cols)]
        elif group=='input' and name=='v0.4_wordlist':
            parts=[('bnc',cols)]
        else:
            parts=[('core',[k for k in cols if k not in nc|bnc])]
            for category,fields in [('bnc',bnc),('bnccoca',nc)]:
                if fields.intersection(cols):
                    parts.append((category,[k for k in cols if k in fields|keys]))
        for category,fields in parts:
            if category=='core' and name=='history73':
                continue
            path=category+'/'+group+'/'+name
            def entries():
                for row in read(f):
                    if 'mapping_id' in row:
                        row['mapping_id']=mapping[row['mapping_id']]
                    if 'mappings' in row:
                        row['mappings']=' | '.join(sorted(mapping[x] for x in row['mappings'].split(' | ')))
                    if 'topic_id' in row:
                        row['topic_id']=topics[row['topic_id']]
                    for k in ['terms','original_forms','surface_variants','form_list','lemma']:
                        if k in row:
                            row[k]=' | '.join(sorted(row[k].split(' | ')))
                    yield [row[k] for k in fields]
            # Do not preserve order of first appearance, even for ties.
            save(path,fields,sorted(entries()),group+'/'+f.name)

for name in ['version_diff','version_all','version_review','alignment_excluded_audit','segment_check']:
    folder=source/('ProjectA/input' if name=='alignment_excluded_audit' else 'ProjectA')
    cols=[k for k in next(read(folder/(name+'.csv'))) if k in
          'surface year quality_status alignment_status old_lemma new_lemma old_pos_coarse new_pos_coarse old_pos_fine new_pos_fine old_alignment_status new_alignment_status old_morph new_morph changes new_lemma_3_8_21_rule_patch old_tokens old_sentences new_tokens new_sentences'.split()]
    counts=Counter(tuple(r[k] for k in cols) for r in read(folder/(name+'.csv')))
    save('core/audit/'+name,cols+['records'],[list(k)+[v] for k,v in sorted(counts.items())],name+'.csv')

with (dest/'inventory.csv').open('w',newline='',encoding='utf-8-sig') as f:
    csv.writer(f).writerows([['table','rows','source','sha256'],*log])
print(len(log),'projections',sum(r[1] for r in log),'rows')

