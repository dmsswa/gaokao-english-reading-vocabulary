"""Attach BNC and annual sensitivity by explicit (lemma, mapped POS)."""
WHOLE='BNC1994_WHOLE_CORPUS_LEMMA'
GROUP={'VERB':'VERB_AUX','AUX':'VERB_AUX','SCONJ':'CONJ','CCONJ':'CONJ'}
def attach(db,rows):
    refs={}
    for t,g,n,per,b,lo in db.execute("""
      SELECT c.term,c.pos_coarse,c.exam_frequency,c.exam_per_million,c.reference_per_million,s.loo_min_rate_ratio
      FROM reference_comparisons c JOIN reference_comparison_stability s
        ON s.term=c.term AND s.pos_coarse=c.pos_coarse AND s.reference_id=c.reference_id
       AND s.unit=c.unit AND s.scope=c.scope AND s.exam_frequency=c.exam_frequency
       AND s.exam_denominator_tokens=c.exam_denominator_tokens AND s.reference_per_million=c.reference_per_million
      WHERE c.run_id=1 AND s.run_id=2 AND c.scope='unverified' AND c.unit='lemma'
       AND c.exam_denominator_tokens=32618 AND c.reference_id=?""",(WHOLE,)):
        ratio=per/b if b and b>0 else None
        if (ratio is None)!=(lo is None):raise ValueError((t,g))
        refs[t,g]=[g,n,per,b,ratio,lo]
    if len(refs)!=4255:raise ValueError('Incomplete reference join')
    for r in rows['lemma']:
        t,p=r[:2]
        primary=refs.get((t,GROUP.get(p,p)))
        merged=refs.get((t,'DET_PRON')) if p in ('DET','PRON') else None
        r.extend([primary or merged,merged if primary else None])
