const {chromium}=require('playwright-core');
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const avatar=process.argv.includes('--avatar');
const code=require('esbuild').buildSync({
  stdin:{resolveDir:__dirname,loader:'jsx',contents:`
    import React from "react";
    import {createRoot} from "react-dom/client";
    import {flushSync} from "react-dom";
    import {Avatar, Image, FluentProvider, webLightTheme} from "@fluentui/react-components";
    import src from "../gallery/landscape.svg";
    const root=createRoot(document.getElementById('root'));
    window.show=async step=>{
      if(${avatar}){
        const statuses=['available','away','blocked','busy','do-not-disturb','offline','out-of-office','unknown'];
        const active=['unset','active','inactive','unset'][step]??'unset';
        const items=[
          {name:step===4?'林':step===5?'ليلى':'Ada Lovelace',active},
          {initials:'JS',active},
          {name:'湖',image:{src},active},
          {name:'Hidden','aria-hidden':true,badge:{status:'busy'}},
          {name:'Original','aria-label':'사용자',active,badge:{status:'away'}},
          {name:'Icon',initials:null,active,'aria-hidden':step===2},
          {initials:'XY',active,badge:{status:'busy','aria-label':'占用'}},
          {},
          ...statuses.map(status=>({name:'Lin',active,badge:{status,outOfOffice:step===1}}))
        ];
        const rtl=step===5, varied=step===4||rtl;
        const sizes=[16,20,24,28,32,36,40,48,56,64,72,96,120,128,28,40];
        flushSync(()=>root.render(<FluentProvider dir={rtl?'rtl':'ltr'} theme={webLightTheme}>
          {items.map((props,i)=><Avatar key={i} size={varied?sizes[i]:32}
            style={{position:'absolute',left:(rtl?7-i%8:i%8)*136,top:Math.floor(i/8)*136}} {...props}/>)}
        </FluentProvider>));
        await Promise.all([...document.images].map(el=>el.decode()));
        return;
      }
      const items=[
        {alt:"Mountain lake"},
        {alt:""},
        {alt:"Hidden","aria-hidden":true},
        {alt:"Original","aria-label":"湖泊"},
        {alt:"","aria-label":"호수"},
        {alt:["Lake","湖","","Lake"][step]},
        {alt:"水面","aria-hidden":step===1},
        {alt:"Forest","aria-label":step===2?"森":""}
      ];
      flushSync(()=>root.render(<FluentProvider theme={webLightTheme}>
        {items.map((props,i)=><Image key={i} src={src} width={80} height={48} {...props}/>)}
      </FluentProvider>));
      await Promise.all([...document.images].map(el=>el.decode()));
    };
  `},loader:{".svg":"dataurl"},bundle:true,write:false,define:{"process.env.NODE_ENV":'"production"'}
}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try {
  const page=await browser.newPage();
  await page.setContent('<div id="root"></div>');
  await page.addScriptTag({content:code});
  const session=await page.context().newCDPSession(page);
  await session.send('Accessibility.enable');
  const frames=[],bounds=[];
  for(let step=0;step<(avatar?7:4);step++){
    await page.evaluate(step=>show(step),step);
    assert.equal(await page.locator('img').count(),avatar?1:8);
    const {nodes}=await session.send('Accessibility.getFullAXTree');
    const byId=new Map(nodes.map(n=>[n.nodeId,n]));
    const images=[],parents=[];
    function visit(node,parent){
      if(!node.ignored && node.role.value==='image'){
        images.push(node);
        parents.push(parent);
        parent=images.length-1;
      }
      for(const child of node.childIds||[]) visit(byId.get(child),parent);
    }
    visit(nodes.find(n=>!n.parentId),-1);
    assert.equal(images.length,nodes.filter(n=>!n.ignored && n.role.value==='image').length);
    assert(images.every(n=>!n.properties.some(p=>p.name==='focusable'&&p.value.value)));
    bounds.push(await Promise.all(images.map(async (image,i)=>{
      const {model}=await session.send('DOM.getBoxModel',{backendNodeId:image.backendDOMNodeId});
      return {parent:parents[i],left:model.border[0],top:model.border[1],width:model.width,height:model.height};
    })));
    frames.push(images.map(n=>n.name.value));
  }
  if(avatar){
    assert.deepEqual(frames.map(f=>f.length),[25,25,24,25,25,25,25]);
    assert.deepEqual(bounds[6],bounds[0]);
    assert(frames[1].includes('Lin do not disturb out of office active'));
    assert(frames[2].includes('XY 占用 inactive'));
  }
  assert.deepEqual(frames[3],frames[0]);
  assert(frames[0].includes(avatar?'Ada Lovelace':'Mountain lake'));
  const dir=path.resolve(__dirname,avatar?'../.local/avatar-uia':'../.local/image-uia');
  fs.mkdirSync(dir,{recursive:true});
  fs.writeFileSync(path.join(dir,'react.json'),JSON.stringify(frames));
  fs.writeFileSync(path.join(dir,'bounds.json'),JSON.stringify(bounds));
  console.log('React images per phase',frames.map(f=>f.length));
 }finally{await browser.close();}
})();
