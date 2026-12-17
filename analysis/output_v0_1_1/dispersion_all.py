from kitconc.kit_corpus import Corpus
from pathlib import Path
root=max((p.parent for p in Path('work').glob('tmp*/masc_reference')),key=lambda p:p.stat().st_mtime)
c=Corpus(root.resolve().as_posix()+'/','gaokao_target','english')
df=c.wordlist(dispersion=True,min_freq=1,min_range=1).df
print(len(df),df.FREQUENCY.sum())
df.to_csv(Path(__file__).parent/'dispersion_all.csv',index=False,encoding='utf-8-sig')
