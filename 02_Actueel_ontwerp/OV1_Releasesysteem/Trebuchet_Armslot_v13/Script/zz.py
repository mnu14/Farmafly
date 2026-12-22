import numpy as np
def centerline(P, nfull, t=0.7, gv=0.6, Wz=20.2, xc=0.0, ds=0.25, e0=None):
    """zigzag: onderste nok op de hartlijn, halve poot naar links, nfull volle poten, halve poot terug naar het hart.
    P = steek per poot (verticaal tussen opeenvolgende bochten). Geeft punten (x,z) van de hartlijn."""
    rc=(t+gv)/2; xb=Wz/2-rc-t/2            # x van de bochtcentra
    # bochtcentra: j=0 links op z=z0, j=1 rechts op z0+P, ...
    nb=nfull+1
    if e0 is None: e0=P/2
    cz=[e0+ j*P for j in range(nb)]; cx=[(-xb if j%2==0 else xb) for j in range(nb)]
    pts=[(0.0,0.0)]
    def arc(cxj,czj,side,up=True):
        # halve cirkel aan de buitenkant: van onderkant (cz-rc) naar bovenkant (cz+rc)
        th=np.linspace(-np.pi/2,np.pi/2,13)
        return [(cxj+side*rc*np.cos(a), czj+rc*np.sin(a)) for a in th]
    for j in range(nb):
        side=-1 if j%2==0 else 1
        pts+=arc(cx[j],cz[j],side)
    ztop=cz[-1]+e0
    pts.append((0.0,ztop))
    # verfijnen
    out=[pts[0]]
    for a,b in zip(pts[:-1],pts[1:]):
        L=np.hypot(b[0]-a[0],b[1]-a[1]); m=max(1,int(np.ceil(L/ds)))
        for k in range(1,m+1): out.append((a[0]+(b[0]-a[0])*k/m, a[1]+(b[1]-a[1])*k/m))
    return np.array(out)+np.array([xc,0]), ztop
def frame_k(pts,E=2050.,b=16.,t=0.7):
    n=len(pts); A=b*t; I=b*t**3/12; K=np.zeros((3*n,3*n))
    for e in range(n-1):
        x1,z1=pts[e]; x2,z2=pts[e+1]; L=np.hypot(x2-x1,z2-z1); c=(x2-x1)/L; s=(z2-z1)/L
        k=np.array([[E*A/L,0,0,-E*A/L,0,0],[0,12*E*I/L**3,6*E*I/L**2,0,-12*E*I/L**3,6*E*I/L**2],[0,6*E*I/L**2,4*E*I/L,0,-6*E*I/L**2,2*E*I/L],
                    [-E*A/L,0,0,E*A/L,0,0],[0,-12*E*I/L**3,-6*E*I/L**2,0,12*E*I/L**3,-6*E*I/L**2],[0,6*E*I/L**2,2*E*I/L,0,-6*E*I/L**2,4*E*I/L]])
        T=np.zeros((6,6)); R=np.array([[c,s,0],[-s,c,0],[0,0,1]]); T[:3,:3]=R; T[3:,3:]=R
        kg=T.T@k@T; idx=[3*e,3*e+1,3*e+2,3*e+3,3*e+4,3*e+5]
        K[np.ix_(idx,idx)]+=kg
    fix=[0,1,3*(n-1)]          # onder: ux,uz vast; boven: ux vast
    top=3*(n-1)+1
    free=[i for i in range(3*n) if i not in fix and i!=top]
    # eenheidsverplaatsing boven uz=-1
    u=np.zeros(3*n); u[top]=-1.0
    rhs=-K[np.ix_(free,[top])].flatten()*u[top]
    u[free]=np.linalg.solve(K[np.ix_(free,free)],rhs)
    F=(K@u)[top]          # reactie bij 1 mm
    # momenten per element
    Mmax=0
    for e in range(n-1):
        x1,z1=pts[e]; x2,z2=pts[e+1]; L=np.hypot(x2-x1,z2-z1); c=(x2-x1)/L; s=(z2-z1)/L
        R=np.array([[c,s,0],[-s,c,0],[0,0,1]]); T=np.zeros((6,6)); T[:3,:3]=R; T[3:,3:]=R
        ul=T@u[[3*e,3*e+1,3*e+2,3*e+3,3*e+4,3*e+5]]
        M1=E*I*( 6/L**2*(ul[1]-ul[4])+4/L*ul[2]+2/L*ul[5]); M2=E*I*(6/L**2*(ul[1]-ul[4])+2/L*ul[2]+4/L*ul[5])
        Mmax=max(Mmax,abs(M1),abs(M2))
    return abs(F), Mmax, u
if __name__=='__main__':
    for t in (0.7,0.8):
      for nfull in (10,11,12,13,14):
        for gv in (0.6,):
            pts,zt=centerline(3.0,nfull,t=t,gv=gv)
            k,M,u=frame_k(pts,t=t)
            sig=M*6/(16*t*t)      # MPa per mm
            travel=16.3; Fc=2.4; Fo=Fc-k*travel; dc=Fc/k
            Pc_min=t+gv/2+0.15
            print('t=%.1f n=%2d  k=%.4f N/mm  Fo=%.2f N  Dc=%.1f mm  sigma_c=%.1f MPa (overslag %.1f)  min hoogte %.1f  vrije lengte>=%.1f'%(t,nfull,k,Fo,dc,sig*dc,sig*(dc+.65),(nfull+1)*Pc_min,(nfull+1)*Pc_min+dc+.65))
