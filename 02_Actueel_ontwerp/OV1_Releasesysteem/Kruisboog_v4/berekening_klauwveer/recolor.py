import sys, re
from xcaf import *
from OCP.Quantity import Quantity_TOC_sRGB
from OCP.TopLoc import TopLoc_Location
from OCP.Interface import Interface_Static
import cadquery as cq
def lin(r,g,b,a=1.0): return Quantity_ColorRGBA(Quantity_Color(r,g,b,Quantity_TOC_RGB),a)
def srgb(r,g,b,a=1.0): return Quantity_ColorRGBA(Quantity_Color(r,g,b,Quantity_TOC_sRGB),a)
CASE=srgb(0.62,0.70,0.78,0.28)          # doorschijnend rookgrijs-blauw
CASE2=srgb(0.45,0.78,0.55,0.30)         # doorschijnend groen (touwhuis)
HUIS=srgb(0.98,0.80,0.25,0.40)          # doorschijnend geel (klauwveerhuis)
PEN=lin(0.745,0.745,0.745); CLIP=lin(0.888,0.44,0.034); STEEL=lin(0.479,0.515,0.565); SPACER=lin(0.323,0.352,0.392)
RED=lin(0.711,0.022,0.047); HOOK=lin(0.694,0.223,0.024); SEAR=lin(0.045,0.205,0.694); SEARSPR=lin(0.028,0.212,0.672)
def setcol(ct,label,col):
    for typ in (XCAFDoc_ColorSurf,XCAFDoc_ColorGen,XCAFDoc_ColorCurv):
        ct.UnSetColor(label,typ)
    ct.SetColor(label,col,XCAFDoc_ColorSurf); ct.SetColor(label,col,XCAFDoc_ColorGen)
def clear_sub(st,ct,label):
    subs=TDF_LabelSequence(); st.GetSubShapes_s(label,subs)
    for i in range(1,subs.Length()+1):
        for typ in (XCAFDoc_ColorSurf,XCAFDoc_ColorGen,XCAFDoc_ColorCurv): ct.UnSetColor(subs.Value(i),typ)
def write(doc,path):
    w=STEPCAFControl_Writer(); w.SetColorMode(True); w.SetNameMode(True)
    Interface_Static.SetCVal_s('write.step.schema','AP214IS')
    assert w.Transfer(doc); assert w.Write(path)==IFSelect_RetDone
def setname(label,nm): TDataStd_Name.Set_s(label,TCollection_ExtendedString(nm))

def trebuchet(src,dst):
    doc=read(src); out,st,ct=walk(doc); done=[]
    for d,n1,n2,cols,ns,nsc,sc,l,tgt in out:
        nm=n2 or n1
        if nm=='frame': setcol(ct,tgt,CASE); done.append(nm)
        elif nm=='rope_housing': setcol(ct,tgt,CASE2); done.append(nm)
        elif nm=='pen_pawlas_d4': setcol(ct,tgt,STEEL); done.append(nm)      # pen Q is nu van staal
    setname(out[0][8],'Trebuchet_Armslot_v12')
    write(doc,dst); print('trebuchet',done)

def kruisboog(src,dst,newdir):
    doc=read(src); out,st,ct=walk(doc); root=out[0][8]
    for d,n1,n2,cols,ns,nsc,sc,l,tgt in out:
        nm=n2 or n1
        if nm in ('klauwveer_huls','klauwveer_stoter','drukveer_klauw_6x40') and d>0: st.RemoveComponent(l); st.RemoveShape(tgt,True); continue
        c=None
        if nm in ('wand_L','wand_R','eindwand'): c=CASE
        elif nm=='klauw': c=HOOK
        elif nm=='sear': c=SEAR
        elif nm=='hefboom_H': c=srgb(0.55,0.30,0.85)
        elif nm.startswith('pen_'): c=PEN
        elif nm.startswith('borgclip'): c=CLIP
        elif nm.startswith('staal_'): c=STEEL
        elif nm.startswith('afstandsbus'): c=SPACER
        elif nm.startswith('ISO'): c=STEEL
        elif nm.startswith('608'): c=srgb(0.72,0.75,0.78)
        elif nm=='safety_handle': c=lin(0.672,0.028,0.028)
        elif nm=='sear_leaf_spring_printed': c=SEARSPR
        elif nm=='solenoid_plate': c=lin(0.253,0.319,0.38)
        elif nm=='solenoid_slede': c=lin(0.848,0.355,0.013)
        elif nm=='solenoid': c=srgb(0.80,0.80,0.82)
        elif nm=='plunger': c=lin(0.587,0.604,0.638)
        elif nm=='plunjerkap': c=lin(0.95,0.55,0.15)
        elif nm.startswith('trekdraad'): c=lin(0.9,0.1,0.1)
        if c is not None and d>0:
            clear_sub(st,ct,tgt); setcol(ct,tgt,c)
    for nm,c in (('klauwveer_huls',HUIS),('klauwveer_stoter',srgb(0.85,0.51,0.17)),('klauwveer_zigzag_geprint',lin(0.672,0.06,0.047))):
        s=cq.importers.importStep(newdir+nm+'.step').val().wrapped
        comp=st.AddComponent(root,s,False)
        ref=TDF_Label(); st.GetReferredShape_s(comp,ref); setname(ref,nm); setname(comp,nm); setcol(ct,ref,c)
    st.UpdateAssemblies(); setname(root,'Kruisboog_release_v4')
    write(doc,dst); print('kruisboog ok')
if __name__=='__main__':
    trebuchet('/mnt/user-data/outputs/assemblies/Trebuchet_Armslot_v12_Assemblage.step','out/Trebuchet_Armslot_v12_Assemblage_transparant.step')
    kruisboog('/mnt/user-data/uploads/GIP/05_Kruisboog/Kruisboog_release_v3/Kruisboog_release_v3_Assemblage.step','out/Kruisboog_release_v4_Assemblage_kleur.step','out/CAD_onderdelen/')
