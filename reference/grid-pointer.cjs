const assert=require('node:assert/strict'),path=require('node:path'),fs=require('node:fs');
const scrolling=process.argv.includes('--scroll');
const root=path.resolve(__dirname,'..'),dir=path.join(root,scrolling?'.local/grid-scroll':'.local/grid-pointer');
fs.mkdirSync(dir,{recursive:true});
async function run(){
 const code=require('esbuild').buildSync({stdin:{resolveDir:__dirname,loader:'jsx',contents:`
 import React from 'react';
 import {createRoot} from 'react-dom/client';
 import {flushSync} from 'react-dom';
 import {DataGrid,DataGridBody,DataGridHeader,DataGridRow,DataGridCell,DataGridHeaderCell,createTableColumn,
  FluentProvider,webLightTheme} from '@fluentui/react-components';
 const columns=['Name','Owner'].map((columnId,i)=>createTableColumn({columnId,
  renderHeaderCell:()=>columnId,renderCell:id=>i?'Mia':id}));
 const root=createRoot(document.getElementById('root'));
 window.mount=({mode,control,dir,key,scrolling,initial})=>{
  let items=initial,value=new Set(['B']),events=[];
  const render=()=>flushSync(()=>root.render(<FluentProvider theme={webLightTheme} dir={dir} key={key}>
   <DataGrid items={items} columns={columns} getRowId={id=>id} selectionMode={mode}
    defaultSelectedItems={['B']} selectedItems={control==='local'?undefined:value}
    onSelectionChange={(_,data)=>{events.push([...data.selectedItems].join(','));if(control==='accept'){value=data.selectedItems;render()}}}>
    <DataGridHeader><DataGridRow selectionCell={{'aria-label':'All'}}>
     {({renderHeaderCell})=><DataGridHeaderCell>{renderHeaderCell()}</DataGridHeaderCell>}
    </DataGridRow></DataGridHeader>
    <DataGridBody style={scrolling?{height:227,overflow:'hidden'}:undefined}>{({rowId,item})=><DataGridRow key={rowId} selectionCell={{'aria-label':item}}>
     {({renderCell})=><DataGridCell>{renderCell(item)}</DataGridCell>}
    </DataGridRow>}</DataGridBody>
   </DataGrid></FluentProvider>));
  render();
  window.replace=ids=>{items=ids;render()};
  const rows=()=>document.querySelectorAll('[role=row]');
  const bodyElement=()=>document.querySelector('.fui-DataGridBody');
  window.jump=index=>{bodyElement().scrollTop=index*45};
  window.pos=([r,c])=>{
   const rect=rows()[r].children[c].getBoundingClientRect();
   return [rect.x+rect.width/2,rect.y+rect.height/2];
  };
  window.read=()=>{
   const [header,...body]=rows();
   const selected=items.filter((id,i)=>body[i].getAttribute('aria-selected')==='true');
   const checked=mode==='single'?'-':header.children[0].getAttribute('aria-selected')??'mixed';
   const result=[selected.join(','),checked,events.length,events.join(';')];
   if(scrolling)result.push(Math.floor(bodyElement().scrollTop/45),selected.map(id=>items.indexOf(id)).join(','));
   events=[];return result.join('|');
  };
 };
 `},bundle:true,write:false,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
 const browser=await require('playwright-core').chromium.launch({channel:'chrome'});
 const rows=[];
 try{
  const page=await browser.newPage({viewport:{width:480,height:260}});
  await page.setContent('<body style="margin:0"><div id="root"></div>');await page.addScriptTag({content:code});
  for(const mode of ['single','multiselect'])for(const control of ['local','accept','reject'])for(const dir of ['ltr','rtl']){
   const initial=scrolling?Array.from({length:256},(_,i)=>i===1?'B':'R'+i):['A','B','C'];
   await page.evaluate(o=>mount(o),{mode,control,dir,key:rows.length,scrolling,initial});
   let ids=initial.join(',');
   const reverse=[...initial].reverse().join(',');
   const actions=scrolling?['mount',[1,1],127,[129,0],251,[256,2],0,[2,0],reverse,128,[131,1],
     251,[252,0],0,[0,0],[0,0],127,[129,2],'R0,B,R128',[3,0],0,ids,251,[254,1],0]:['mount',[2,0],'space',[2,0],[1,1],'space',[3,2],'C,A',[0,0],'space','C,B,A',[1,0],[0,0],[0,0],'B',[1,1],'space','','A,B,C',[2,2],[3,0],'space','space'];
   for(const op of actions){
    let step;
    if(typeof op==='number'){
     await page.evaluate(index=>jump(index),op);step='scroll|'+op;
    }else if(op==='space'){await page.keyboard.press('Space');step='space'}
    else if(typeof op==='string'){
     step=op==='mount'?'mount':'rows';
     if(step==='rows'){ids=op;await page.evaluate(ids=>replace(ids),ids?ids.split(','):[])}
    }else{
     const [x,y]=await page.evaluate(o=>pos(o),op);
     assert.ok(y>=0&&y<260,JSON.stringify({op,x,y}));
     await page.mouse.click(x,y);
     step='click|'+x+'|'+y;
    }
    rows.push({focus:await page.evaluate(()=>[document.activeElement.tagName,document.activeElement.getAttribute('role'),document.activeElement.getAttribute('type')]),input:[mode,control,dir,ids,step].join('|'),expected:await page.evaluate(()=>read())});
   }
  }
 }finally{await browser.close()}
 const input=path.join(dir,'steps.txt'),output=path.join(dir,'native.txt');
 fs.writeFileSync(input,rows.map(r=>r.input).join('\n'));
 require('node:child_process').execFileSync('python',['-I','-c',
  'import sys;sys.path.insert(0,sys.argv[1]);from hidden_viewer import run_hidden;run_hidden(*sys.argv[2:],timeout=75)',
  __dirname,path.join(root,'.local/text-cargo/debug/grid-pointer.exe'),input,output,...(scrolling?['--scroll']:[])],
  {windowsHide:true,env:{...process.env,SLINT_BACKEND:'winit-skia-software',SLINT_SCALE_FACTOR:'1'}});
 const result=fs.readFileSync(output,'utf8').trimEnd().split(/\r?\n/);
 if(scrolling){
  assert.equal(rows.length,300);
  assert.ok(rows.some(r=>r.expected.split('|')[4]==='250'));
  assert.ok(rows.some(r=>r.expected.endsWith('|0|255')));
  assert.ok(rows.some(r=>r.expected.split('|')[5].split(',').length===256));
  assert.equal(result.length,rows.length);
 }else{
 assert.equal(rows.length,276);
 assert.equal(result.length,2*rows.length);
 assert.equal(rows.filter(r=>r.input.includes('|click|')).length,132);
 assert.equal(rows.filter(r=>r.input.endsWith('|space')).length,72);
 }
 assert.ok(rows.some(r=>r.expected.includes('|mixed|')));
 assert.ok(rows.some(r=>r.expected.includes('|true|')));
 assert.ok(rows.some(r=>r.expected.includes('|false|')));
 const evidence=result.map((actual,i)=>({...rows[i%rows.length],virtual:scrolling||i>=rows.length,actual}));
 fs.writeFileSync(path.join(dir,'results.json'),JSON.stringify(evidence,null,2));
 const errors=evidence.filter(r=>r.actual!==r.expected);
 console.log(evidence.length,'grid snapshots',errors.length,'differences');
 assert.equal(errors.length,0,JSON.stringify(errors.slice(0,4)));
}
run().catch(e=>{console.error(String(e).slice(0,900));process.exitCode=1});
