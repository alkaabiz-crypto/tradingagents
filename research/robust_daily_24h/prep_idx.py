import sys; sys.path.insert(0,'/home/user/hd/new'); sys.path.insert(0,'/home/user/hd'); import os; os.chdir('/home/user/hd')
import prep
for p in sys.argv[1:]: prep.build(p)
