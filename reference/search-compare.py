from pathlib import Path
from PIL import Image,ImageStat,ImageChops
import csv,sys
rtl='--rtl' in sys.argv
folder=Path(__file__).resolve().parents[1]/('.local/search-rtl' if rtl else '.local/search')
proof=Image.new('RGB',(1584,600))
rows=[]
for mode in (0,1):
 for style in ['outline','underline','filled-lighter','filled-darker']:
  for focus in ('','focus-'):
   images=[]
   for i,prefix in enumerate(['','native-']):
    im=Image.open(folder/f'{focus}{prefix}{mode}-{style}.png').convert('RGB')
    assert im.size==(792,300)
    if focus and style=='outline':proof.paste(im,(i*792,mode*300))
    images.append(im)
   diff=ImageChops.difference(*images)
   def bounds(rect):
    l,t,r,b=rect
    return (2*x+236-r,t,2*x+236-l,b) if rtl else rect
   def check(region,rect):
    err=sum(ImageStat.Stat(diff.crop(bounds(rect))).mean)/3
    rows.append([mode,style,focus or 'rest',col,row,region,round(err,3)])
   for col in range(3):
    for row in range(5):
     x=16+col*260
     y=16+row*56
     h=24+8*col
     icon=16+4*col
     left=x+6+2*col+(style!='underline')
     top=y+(h-icon)//2
     check('box',(x,y,x+236,y+h))
     check('search',(left,top,left+icon,top+icon))
     check('text',(left+icon+6,y+2,left+icon+100,y+h-2))
     if focus and (col,row)==(1,1):
      right=x+236-(left-x)
      check('dismiss',(right-icon,top,right,top+icon))
      check('focus line',(x+4,y+h-2,x+232,y+h))
      for image in images:
       assert len(image.crop(bounds((right-icon,top,right,top+icon))).getcolors(1000))>1
proof.save(folder/'comparison.png')
with (folder/'search.csv').open('w',newline='',encoding="utf-8") as f:
 w=csv.writer(f);w.writerow(['dark','appearance','frame','column','row','region','mae']);w.writerows(rows)
for label in ['box','search','text','dismiss','focus line']:
 values=[r for r in rows if r[-2]==label]
 print(label,len(values),round(sum(x[-1] for x in values)/len(values),3),max(values,key=lambda x:x[-1]))
assert len(rows)==736 and all(row[-1]<10 for row in rows)
