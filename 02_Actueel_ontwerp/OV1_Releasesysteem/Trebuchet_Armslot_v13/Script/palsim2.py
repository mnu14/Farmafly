import numpy as np
E=2050.; b=1.9
Q=np.array([18.0,16.0])
def sim(t, a0, r=4.0, rn=1.0, zleg=-13.4, ztip=13.4, Lh=5.0, M0=0.75, steps=151):
    I=b*t**3/12
    nub=lambda phi: Q+r*np.array([np.cos(np.radians(a0+phi)),np.sin(np.radians(a0+phi))])
    comp=lambda h: (h**3/3+h*h*Lh)/(E*I)
    n0=nub(0); h0=n0[1]-zleg; F0=M0/(-(n0[1]-Q[1])); d0=F0*comp(h0)
    xface0=n0[0]+rn; xrel=xface0-d0
    rows=[]
    for phi in np.linspace(0,75,steps):
        n=nub(phi); zc=min(n[1],ztip); h=zc-zleg; dz=zc-n[1]
        xc=n[0]+np.sqrt(max(rn*rn-dz*dz,0)); d=xc-xrel
        F=max(d,0)/comp(h)
        if abs(dz)<1e-9: fd=np.array([-1.,0.])
        else: v=n-np.array([xc,zc]); fd=v/np.linalg.norm(v)
        rr=n-Q; tau=(rr[0]*fd[1]-rr[1]*fd[0])*F
        eps=F*h*(t/2)/(E*I)
        rows.append((phi,F,tau,d,eps,n[0],n[1]))
    o=np.array(rows)
    return dict(t=t,a0=a0,F0=F0,d0=d0,xrel=xrel,xface0=xface0,taumax=o[:,2].max(),Mend=o[-1,2],epsmax=o[:,4].max(),eps0=o[0,4],dmax=o[:,3].max(),o=o)
if __name__=='__main__':
  best=[]
  for Lh in (4.,5.,6.):
   for a0 in range(240,280,5):
    for t in np.arange(0.7,1.6,0.05):
      s=sim(t,a0,Lh=Lh)
      if s['taumax']<0 and s['Mend']<-0.3: best.append((round(s['epsmax'],4),Lh,a0,round(t,2),round(s['d0'],2),round(s['Mend'],2),round(s['dmax'],2),round(s['xrel'],2),round(s['eps0'],4)))
  best.sort()
  for x in best[:10]: print(x)
