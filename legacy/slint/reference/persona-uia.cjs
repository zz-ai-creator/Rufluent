const {chromium}=require('playwright-core');
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const code=require('esbuild').buildSync({
  stdin:{resolveDir:__dirname,loader:'jsx',contents:`
    import React from "react";
    import {createRoot} from "react-dom/client";
    import {flushSync} from "react-dom";
    import {Body1, Persona, FluentProvider, webLightTheme} from "@fluentui/react-components";
    const root=createRoot(document.getElementById('root'));
    window.show=step=>{
      const position=['after','before','below'][step%3];
      const items=[
        {name:'Ada Lovelace',secondaryText:'Engineer',tertiaryText:'Lab',quaternaryText:'London',presence:{status:'busy'}},
        {name:'Lin',primaryText:'林',avatar:null},
        {name:'Kai',presenceOnly:true,presence:{status:'away'}},
        {name:'Kim',avatar:{'aria-hidden':true},secondaryText:'서울'},
        {name:'Emi',avatar:{'aria-label':'写真'},tertiaryText:'東京'},
        {name:'Sam',presenceOnly:true}
      ];
      flushSync(()=>root.render(<FluentProvider dir={step>=3?'rtl':'ltr'} theme={webLightTheme}>
        <Body1>{"Step "+step}</Body1>
        {items.map((props,i)=><Persona key={i} textPosition={position} {...props}/>)}
      </FluentProvider>));
    };
  `},bundle:true,write:false,define:{"process.env.NODE_ENV":'"production"'}
}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try {
  const page=await browser.newPage();
  await page.setContent('<div id="root"></div>');
  await page.addScriptTag({content:code});
  const session=await page.context().newCDPSession(page);
  await session.send('Accessibility.enable');
  const frames=[];
  for(let step=0;step<6;step++){
    await page.evaluate(step=>show(step),step);
    const {nodes}=await session.send('Accessibility.getFullAXTree');
    const map=new Map(nodes.map(n=>[n.nodeId,n])),frame=[];
    function visit(node,insideImage){
      const role=node.role.value;
      if(!node.ignored && (role==='image'||role==='group'||(role==='StaticText'&&!insideImage))){
        frame.push(role+':'+node.name.value);
      }
      for(const id of node.childIds||[])visit(map.get(id),insideImage||role==='image');
    }
    visit(nodes.find(n=>!n.parentId),false);
    assert.equal(frame[0],'StaticText:Step '+step);
    assert.equal(frame.length,16);
    if(step>=3)assert.deepEqual(frame.slice(1),frames[step-3].slice(1));
    frames.push(frame);
  }
  assert.notDeepEqual(frames[0].slice(1),frames[1].slice(1));
  const dir=path.resolve(__dirname,'../.local/persona-uia');
  fs.mkdirSync(dir,{recursive:true});
  fs.writeFileSync(path.join(dir,'react.json'),JSON.stringify(frames));
  console.log(frames[0]);
 }finally{await browser.close();}
})();
