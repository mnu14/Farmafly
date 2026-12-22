import sys
from OCP.STEPCAFControl import STEPCAFControl_Reader, STEPCAFControl_Writer
from OCP.TDocStd import TDocStd_Document
from OCP.TCollection import TCollection_ExtendedString
from OCP.XCAFDoc import XCAFDoc_ColorTool, XCAFDoc_DocumentTool, XCAFDoc_ColorSurf, XCAFDoc_ColorGen, XCAFDoc_ColorCurv
from OCP.TDF import TDF_LabelSequence, TDF_Label
from OCP.TDataStd import TDataStd_Name
from OCP.Quantity import Quantity_ColorRGBA, Quantity_Color, Quantity_TOC_RGB
from OCP.IFSelect import IFSelect_RetDone
from OCP.XCAFApp import XCAFApp_Application
def read(path):
    app=XCAFApp_Application.GetApplication_s()
    doc=TDocStd_Document(TCollection_ExtendedString('XmlXCAF')); app.InitDocument(doc)
    r=STEPCAFControl_Reader(); r.SetColorMode(True); r.SetNameMode(True)
    assert r.ReadFile(path)==IFSelect_RetDone; r.Transfer(doc)
    return doc
def name(l):
    n=TDataStd_Name()
    return n.Get().ToExtString() if l.FindAttribute(TDataStd_Name.GetID_s(),n) else ''
def walk(doc):
    st=XCAFDoc_DocumentTool.ShapeTool_s(doc.Main()); ct=XCAFDoc_DocumentTool.ColorTool_s(doc.Main())
    free=TDF_LabelSequence(); st.GetFreeShapes(free)
    out=[]
    def rec(l,depth):
        ref=TDF_Label(); tgt=l
        if st.IsReference_s(l) and st.GetReferredShape_s(l,ref): tgt=ref
        cols={}
        for lab,tag in ((l,'inst'),(tgt,'def')):
            for typ,tn in ((XCAFDoc_ColorGen,'gen'),(XCAFDoc_ColorSurf,'surf'),(XCAFDoc_ColorCurv,'curv')):
                c=Quantity_ColorRGBA()
                if XCAFDoc_ColorTool.GetColor_s(lab,typ,c):
                    rgb=c.GetRGB(); cols[tag+'_'+tn]=(round(rgb.Red(),3),round(rgb.Green(),3),round(rgb.Blue(),3),round(c.Alpha(),2))
        # subshape kleuren
        subs=TDF_LabelSequence(); st.GetSubShapes_s(tgt,subs); nsubcol=0; subcol=None
        for i in range(1,subs.Length()+1):
            c=Quantity_ColorRGBA()
            for typ in (XCAFDoc_ColorSurf,XCAFDoc_ColorGen):
                if XCAFDoc_ColorTool.GetColor_s(subs.Value(i),typ,c):
                    nsubcol+=1; rgb=c.GetRGB(); subcol=(round(rgb.Red(),3),round(rgb.Green(),3),round(rgb.Blue(),3),round(c.Alpha(),2)); break
        out.append((depth,name(l),name(tgt),cols,subs.Length(),nsubcol,subcol,l,tgt))
        comps=TDF_LabelSequence(); st.GetComponents_s(tgt,comps)
        for i in range(1,comps.Length()+1): rec(comps.Value(i),depth+1)
    for i in range(1,free.Length()+1): rec(free.Value(i),0)
    return out,st,ct
if __name__=='__main__':
    doc=read(sys.argv[1]); out,st,ct=walk(doc)
    for d,n1,n2,cols,ns,nsc,sc,_,_ in out: print('  '*d+'%-34s %s  sub %d/%d %s'%(n1 or n2,cols,nsc,ns,sc))
