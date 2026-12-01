import sys; sys.path.insert(0,'/home/user/hd')
import hdload, pandas as pd
for p in sys.argv[1:]:
    X=hdload.load(p,'new','/home/user/hd/fx'); X=X.astype('float32'); X.to_pickle(f'/home/user/hd/vp/{p}.pkl'); print(p,len(X),X.index[0],X.index[-1],flush=True)
