# d=1 test-vector signer for K=9 A=17 Z=20 (u,w,l,S)=(13,18,31,375). pip install pycryptodome
from Crypto.Hash import keccak
K,A,Z,u,w,l,S=9,17,20,13,18,31,375;T=b'pq-gas-v2/Q16Bytes';M=w**l;LIM=2**256//M*M
def kk(b):h=keccak.new(digest_bits=256);h.update(b);return int.from_bytes(h.digest(),'big')
H=lambda x:x.to_bytes(32,'big');N=lambda x:x&~(2**128-1)
def th(a,*v):return N(kk(H(sd)+H(a)+b''.join(map(H,v))))
c=0
def rnd():
 global c;c+=1;return N(kk(T+c.to_bytes(8,'big')))
def digs(d):x=d%M;return[x//w**i%w for i in range(l)]
def ch(a,v,s,n):
 for j in range(s,s+n):v=th(a|j,v)
 return v
def wpk(f,e):return th((1<<96)|(f<<64),*e)
sd=rnd();msg=kk(T+b'message')
sk=[[rnd() for _ in range(l)] for _ in range(1<<u)]
lv=[wpk(f,[ch((f<<64)|(i<<32),sk[f][i],0,w-1) for i in range(l)]) for f in range(1<<u)];tr=[lv]
for h in range(1,u+1):p=tr[-1];tr.append([th((2<<96)|(h<<32)|j,p[2*j],p[2*j+1]) for j in range(len(p)//2)])
rt=tr[u][0];i=0
while 1:
 R=N(kk(i.to_bytes(8,'big')+b'R'));dg=kk(H(sd)+H(rt)+H(R)+H(msg)+H(2**256-1))
 if (dg>>(K-1)*A)%2**Z==0:break
 i+=1
f0=dg>>((K-1)*A+Z)&(2**u-1);fb=(3<<96)|(f0<<64);sec=[rnd() for _ in range(K)];au=[];ro=[]
for t in range(K-1):
 x=dg>>(t*A)&(2**A-1);n=th(fb|(t<<A)|x,sec[t])
 for h in range(A):
  s=rnd();au.append(s);x2=x>>1;n=th(fb|((h+1)<<32)|(t<<(A-1-h))|x2,*((n,s) if x%2==0 else (s,n)));x=x2
 ro.append(n)
ro.append(th(fb|((K-1)<<A),sec[K-1]));cur=th((4<<96)|(f0<<64),*ro);wa=f0<<64;n=0
while 1:
 d=kk(H(sd)+H(wa)+H(cur)+H(n))
 if d<LIM and sum(digs(d))==S:break
 n+=1
g=digs(d);v=[ch(wa|(i<<32),sk[f0][i],0,g[i]) for i in range(l)]
B=lambda x:(x>>128).to_bytes(16,'big')
sig=B(R)+b''.join(map(B,sec+au+v))+n.to_bytes(4,'big')+b''.join(B(tr[h][(f0>>h)^1]) for h in range(u))
print('0x%064x'%sd,'0x%064x'%rt,'0x%064x'%msg,'0x'+sig.hex())
