import pandas as pd,numpy as np,unicodedata
def norm(s):
    s=unicodedata.normalize("NFKD",str(s)).encode("ascii","ignore").decode().lower().replace(".","").replace("'","")
    for suf in (" jr"," sr"," iii"," ii"," iv"):
        if s.endswith(suf): s=s[:-len(suf)]
    return " ".join(s.split())
