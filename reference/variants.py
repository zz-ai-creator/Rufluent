import json
from PIL import Image,ImageChops,ImageStat
a,b=[Image.open('.local/variants'+suffix+'.png').convert('RGB') for suffix in ['-react','']]
assert a.size==b.size==(864,164)
proof=Image.new('RGB',(864,328))
proof.paste(a);proof.paste(b,(0,164));proof.save('.local/variants-proof.png')
diff=ImageChops.difference(a,b)
boxes=json.load(open('.local/variants-boxes.json',encoding='utf-8'))+[['Panel',i*288,0,288,164] for i in range(3)]
for name,x,y,w,h in boxes:
 score=sum(ImageStat.Stat(diff.crop((x,y,x+w,y+h))).mean)/3
 print(name,x,round(score,3))
 assert score<10
