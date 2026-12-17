const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {execFileSync}=require('node:child_process');
const out=path.resolve(__dirname,'../.local');
async function run(){
 const code=require('esbuild').buildSync({stdin:{resolveDir:__dirname,loader:'jsx',contents:`
 import React from 'react';
 import {createRoot} from 'react-dom/client';
 import {flushSync} from 'react-dom';
 import {useTableSelection,useTableFeatures} from '@fluentui/react-components';
 const root=createRoot(document.getElementById('root'));
 let selection;
 function Grid({mode,control,items,initial,value,onChange}){
  const [selected,setSelected]=React.useState(initial);
  const result=useTableFeatures({columns:[],items,getRowId:item=>item},[
   useTableSelection({selectionMode:mode,defaultSelectedItems:initial,
    selectedItems:control==='local'?undefined:selected,
    onSelectionChange:(_,data)=>{
     onChange([...data.selectedItems]);
     if(control==='accept')setSelected(data.selectedItems);
    }})
  ]);
  selection=result.selection;
  window.replaceRows=setSelected;
  return null;
 }
 window.compare=()=>{
  const results=[];
  let id=0;
  for(const mode of ['single','multiselect'])for(const control of ['local','accept','reject'])
   for(const initial of [[],['B'],['旧'],['旧','B'],['A','A','B','C']]){
    ++id;
    let items=['A','B','C'],change;
    const render=()=>root.render(<Grid key={id} {...{mode,control,items,initial}} onChange={next=>{
      if(change!==undefined)throw Error('duplicate event');
      change=next;
    }}/>);
    const steps=[['mount'],['toggle','B'],['toggle','B'],['select','C'],['select','C'],
     ['rows',['C','A']],['all'],['rows',['C','B','A']],['all'],['all'],['select','旧'],
     ['rows',[]],['all'],['rows',['D','B','D']],['toggle','D'],['deselect','C'],
     ['rows',['B','D','A','旧']],['select','A'],['deselect','B'],['clear'],['clear']];
    if(control!=='local')steps.push(['replace',['旧','C']],['rows',['A','C']],['toggle','A'],['all']);
    for(const [op,arg] of steps){
     change=undefined;
     flushSync(()=>{
      if(op==='mount')render();
      else if(op==='rows'){items=arg;render()}
      else if(op==='replace')window.replaceRows(arg);
      else selection[({toggle:'toggleRow',select:'selectRow',deselect:'deselectRow',clear:'clearRows',all:'toggleAllRows'})[op]]({},arg);
     });
     const {selectedRows,allRowsSelected:all,someRowsSelected:some,isRowSelected}=selection;
     const flags=['A','B','C','D','旧'].map(key=>Number(isRowSelected(key))).join('');
     results.push({input:[mode,control,items.join(','),(op==='replace'?arg:initial).join(','),op,typeof arg==='string'?arg:''].join('|'),
      expected:[[...selectedRows].join(','),change===undefined?'-':change.join(','),all,some,mode==='multiselect'&&some&&!all,flags].join('|')});
    }
   }
  return results;
 };
 `},bundle:true,write:false,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
 const browser=await require('playwright-core').chromium.launch({channel:'chrome'});
 let rows;
 try{
  const page=await browser.newPage();
  await page.setContent('<div id="root"></div>');await page.addScriptTag({content:code});
  rows=await page.evaluate(()=>compare());
 }finally{await browser.close()}
 const result=execFileSync(path.join(out,'text-cargo/debug/grid-selection.exe'),{
  input:rows.map(r=>r.input).join('\n')+'\n',encoding:'utf8',windowsHide:true,timeout:30000,
  env:{...process.env,SLINT_BACKEND:'winit-skia-software'}
 }).trimEnd().split(/\r?\n/);
 assert.equal(rows.length,710);
 assert.equal(result.length,rows.length);
 rows.forEach((row,i)=>row.actual=result[i]);
 fs.writeFileSync(path.join(out,'grid-selection.json'),JSON.stringify(rows,null,2));
 const failures=rows.filter(r=>r.expected!==r.actual);
 console.log(rows.length,'selection snapshots',failures.length,'differences');
 assert.deepEqual(failures.slice(0,2),[]);
}
run().catch(e=>{console.error(String(e).slice(0,800));process.exitCode=1});
