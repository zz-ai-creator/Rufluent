"""Count every differing RGB pixel. Region labels describe locations, not exemptions."""
from collections import Counter
from PIL import ImageChops


def modes(image, rect):
    crop = image.crop(rect)
    return max(crop.getcolors(crop.width*crop.height))[1]


def classify(web, native, controls, scale, state, rest):
    if web.size != native.size:
        raise ValueError("Inconsistent viewport")
    diff = ImageChops.difference(web,native)
    areas = {}
    for box in controls:
        x,y,w,h = [round(box[k]*scale) for k in ("x","y","width","height")]
        areas[box["tag"]] = (x,y,x+w,y+h)
    counts = Counter()
    fringe = []
    l,t,r,b = areas["select"]
    line = ((l+r)//2,b-1)
    stroke = web.getpixel(line)
    baseline = rest.getpixel(line)
    def covered(pos):
        bg = rest.getpixel(pos)
        pixel = web.getpixel(pos)
        if native.getpixel(pos)!=bg or stroke==baseline or native.getpixel(line)!=stroke:
            return False
        # Intersect per-channel coverage intervals after quantization to 8 bits.
        low, high = 0, 1
        for start,end,value in zip(bg,stroke,pixel):
            if start==end:
                if value!=start:
                    return False
                continue
            a,c = sorted((value-start+offset)/(end-start) for offset in (-0.5,0.5))
            low,high = max(low,a),min(high,c)
        if not 0<low<=high<1:
            return False
        fringe.append(dict(position=pos,background=bg,web=pixel,native=native.getpixel(pos),
                           stroke=stroke,coverage=[low,high]))
        return True
    for y in range(diff.height):
        for x in range(diff.width):
            if diff.getpixel((x,y)) == (0,0,0):
                continue
            for tag,(l,t,r,b) in areas.items():
                if l<=x<r and t<=y<b:
                    dx,dy = min(x-l,r-1-x),min(y-t,b-1-y)
                    if max(dx,dy)<5*scale:
                        part = "corner"
                    elif min(dx,dy)<2*scale:
                        part = "edge"
                    elif tag=="select" and x>=r-34*scale:
                        part = "icon"
                    elif tag=="button" and l+20*scale<=x<r-20*scale:
                        part = "caption"
                    elif tag in ("input","select") and l+8*scale<=x<l+60*scale:
                        part = "selection" if tag=="input" and state=="input-focus" else "text"
                    else:
                        part = "interior"
                    counts[tag+"."+part]+=1
                    break
            else:
                left,top,right,bottom = areas["select"]
                if state=="select-press" and left<=x<right and bottom<=y<bottom+64*scale:
                    counts["select.popup"]+=1
                elif (state in ("select-focus","select-press") and x in (left-1,right)
                      and bottom-2*scale<=y<bottom and covered((x,y))):
                    counts["select.cornerFringe"]+=1
                else:
                    counts["outside"]+=1
    result = dict(counts=dict(sorted(counts.items())),changed=sum(counts.values()))
    if fringe:
        result["cornerFringe"] = fringe
    if state in ("select-focus","select-press"):
        l,t,r,b = areas["select"]
        result["straightEdgeMismatch"] = sum(
            web.getpixel((x,y))!=native.getpixel((x,y))
            for x in range(l,r) for y in range(t,b)
            if (l+4*scale<=x<r-4*scale and (y==t or y>=b-2*scale))
            or (t+4*scale<=y<b-4*scale and x in (l,r-1)))
    if state=="input-focus":
        l,t,r,b = areas["input"]
        rect = (l+13*scale,t+6*scale,l+39*scale,t+26*scale)
        result["selectionBackground"] = [modes(im,rect) for im in (web,native)]
    if state=="button-focus":
        l,t,r,b = areas["button"]
        def thickness(im,x,y,dx,dy):
            color = im.getpixel((x,y))
            for i in range(1,5*scale):
                if im.getpixel((x+dx*i,y+dy*i))!=color:
                    return i/scale
            raise ValueError("No focus edge detected")
        result["focusWidth"] = [[thickness(im,*origin) for im in (web,native)] for origin in
            (((l+r)//2,t,0,1),((l+r)//2,b-1,0,-1),(l,(t+b)//2,1,0),(r-1,(t+b)//2,-1,0))]
    return result
