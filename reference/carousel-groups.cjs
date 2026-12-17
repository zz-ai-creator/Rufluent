const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const resize=process.argv.includes('--resize');
const mixed=resize||process.argv.includes('--mixed');
const raised=process.argv.includes('--elevated');
const dir=path.resolve(__dirname,resize?'../.local/carousel-resize':mixed?'../.local/carousel-mixed':raised?'../.local/carousel-elevated':'../.local/carousel-groups');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'carousel.jsx')],loader:{".svg":"dataurl"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const tests=[];
 for(const [cardWidth,groupSize,align,whitespace,circular,elevated=raised] of (resize?[
    [[88,152,112,180,96,100,156],0,'center',false,false,false],
    [[88,152,112,180,96,100,156],0,'center',false,false,true]
 ]:mixed?[
    [[88,152,112,180,96,100,156],0,'center',false,false,false],
    [[124,106,174,92,96,142,108],2,'end',true,false,false],
    [[84,96,142,122,180,164,96],0,'start',false,true,false],
    [[124,106,174,92,96,142,108],0,'center',false,false,true],
    [[88,152,112,180,96,100,156],2,'center',true,false,true],
    [[84,96,142,122,180,164,96],0,'end',false,true,true]
 ]:raised?[
    [104,0,'center',false,false],[142,2,'start',false,false],[130,2,'center',true,false],
    [112,2,'end',true,false],[168,0,'center',false,true],[136,2,'start',false,true]
 ]:[
    [104,0,'center',false,false],[142,2,'start',false,false],[120,1,'end',false,false],
    [130,2,'center',true,false],[112,3,'end',true,false],[168,0,'center',false,true],
    [136,2,'start',false,true],[152,2,'end',false,true]
 ]))for(const rtl of [false,true]){
  const id=tests.length,cfg={id,elevated,rtl,dark:rtl,brand:rtl,circular,cardWidth,groupSize,align,whitespace};
  const p=await browser.newPage({viewport:{width:400,height:220}});
  await p.setContent('<!doctype html><html dir="'+(rtl?"rtl":"ltr")+'"><body style="margin:0"><div id="root"></div>');
  await p.addScriptTag({content:code});await p.evaluate(o=>show(o),cfg);
  await p.waitForSelector(".fui-CarouselNavButton");
  const steps=[];
  const run=async (key,target)=>{
   if(resize&&target){
    await p.locator('.fui-Carousel').evaluate((el,w)=>el.style.width=w+'px',target[0]);
   }else if(key==="click")await p.mouse.click(...target);
   else if(key==="move")await p.mouse.move(...target);
   else if(key==="down")await p.mouse.down();
   else if(key==="up")await p.mouse.up();
   else if(key!=="base")await p.keyboard.press(key);
   await p.waitForTimeout(resize?300:key==='click'?350:160);
   // Wait for the slider and individual loop transforms to settle. A rounded
   // DOMRect alone can hide a pending change at Embla's 0.1px loop boundary.
   await p.evaluate(async()=>{
    const nodes=[...document.querySelectorAll('.fui-CarouselSlider,.fui-CarouselCard')];
    let old='',stable=0;
    const start=performance.now();
    while(stable<5){
     await new Promise(resolve=>requestAnimationFrame(resolve));
     const now=nodes.map(n=>n.style.transform).join('|');
     stable=now===old?stable+1:0;
     old=now;
     if(performance.now()-start>3000)throw Error('Carousel still moving');
    }
   });
   const data=await p.evaluate(()=>{
    const options=Array.from(document.querySelectorAll("button"));
    const boxes=Array.from(document.querySelectorAll(".fui-CarouselViewport,.fui-CarouselNavContainer,.fui-CarouselNav,button"),el=>{
     const {x,y,width,height}=el.getBoundingClientRect();return [el.classList[0],x,y,width,height]});
    const active=options.indexOf(document.activeElement);
    const dots=Array.from(document.querySelectorAll('.fui-CarouselNavButton'));
    const state=dots.findIndex(b=>b.getAttribute('aria-selected')==='true');
    const cards=Array.from(document.querySelectorAll('.fui-CarouselCard'),b=>b.getBoundingClientRect());
    const outer=document.querySelector('.fui-Carousel').getBoundingClientRect();
    const positions=cards.map(b=>Math.round(b.x));
    for(const [i,b] of cards.entries()){
      const l=Math.max(outer.left,Math.round(b.left)),r=Math.min(outer.right,Math.round(b.right));
      if(r>l)boxes.push(['card'+i,l,20,r-l,112]);
    }
    if(outer.left===4){
      if(outer.left!==4||cards[0].y!==20)throw Error('Unexpected viewport');
      boxes.push(['shadow-top',4,4,outer.width,16],['shadow-bottom',4,132,outer.width,12]);
      for(const [i,x] of positions.entries()){
        if(x>=4&&x<outer.right-15)boxes.push(['corner'+i,x,20,12,12]);
        if(x>=28&&x<=outer.right)boxes.push(['gap'+i,x-24,32,24,88]);
      }
    }
    const widths=cards.map(b=>b.width);
    const groups=window.slideGroups;
    return {viewport:boxes[0][3],boxes,active,state,positions,widths,groups,count:dots.length,events:window.events.join("-")};
   });
   assert.ok(data.state>=0);
   if(mixed){
    assert.equal(data.groups.length,data.count);
    assert.deepEqual(data.groups.flat(),[0,1,2,3,4,5,6]);
   }
   await p.screenshot({path:path.join(dir,id+"-"+steps.length+".png")});
   steps.push({...data,key,target});
  };
  await run("base");
  if(resize){
   for(const width of [349,350,351,280,261,262,360]){
    await run('click',[width,209]);
    assert.equal(steps.at(-1).viewport,width);
   }
   console.log(id,steps.map(s=>s.groups.map(g=>g.length).join('')).join(' '));
   tests.push({...cfg,steps});await p.close();continue;
  }
  const first=steps[0],bs=first.boxes.filter(b=>b[0].includes('Button'));
  const pos=b=>[b[1]+b[3]/2,b[2]+b[4]/2];
  for(let i=1;i<first.count;i++)await run('click',pos(bs.at(-1)));
  if(circular)await run('click',pos(bs.at(-1)));
  await run('click',pos(bs[0]));
  await run('click',pos(bs[1]));
  console.log(id,steps.map(s=>s.state+':'+s.positions.join(',')).join(' '));
  tests.push({...cfg,steps});await p.close();
 }
 fs.writeFileSync(path.join(dir,"tests.json"),JSON.stringify(tests));
 }finally{await browser.close()}
})();
