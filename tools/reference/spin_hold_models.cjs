// Run in tools/reference: node spin_hold_models.cjs [output-parent]
// Recheck stored browser records without a browser: node spin_hold_models.cjs --recheck directory
const fs=require('node:fs')
const path=require('node:path')
const crypto=require('node:crypto')
const assert=require('node:assert/strict')
const ref=process.cwd()
const lib=require('node:module').createRequire(path.join(ref,'spin_limits.cjs'))
const baseDir=path.resolve(ref,'../../target/rust')
const recheck=process.argv[2]==='--recheck'
assert(recheck?process.argv.length===4:process.argv.length<=3)
const parent=path.resolve(process.argv[recheck?3:2]||baseDir)
const relative=path.relative(baseDir,parent)
assert(!relative.startsWith('..')&&!path.isAbsolute(relative))
if(!recheck) fs.mkdirSync(parent,{recursive:true})
const real=path.relative(fs.realpathSync(baseDir),fs.realpathSync(parent))
assert(!real.startsWith('..')&&!path.isAbsolute(real))
const root=recheck?parent:fs.mkdtempSync(path.join(parent,'model-groups-web-'))
const sha=b=>crypto.createHash('sha256').update(b).digest('hex')
const read=name=>fs.readFileSync(path.join(root,name))
const json=name=>JSON.parse(read(name))
const write=(name,x)=>fs.writeFileSync(path.join(root,name),JSON.stringify(x,null,2),{flag:'wx'})
const source=recheck?read('source.cjs'):fs.readFileSync(__filename)
if(!recheck){
  console.log(root)
  process.env.TEMP=process.env.TMP=process.env.TMPDIR=root
  fs.writeFileSync(path.join(root,'source.cjs'),source,{flag:'wx'})
}
const version=lib('@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const cases=[
 {name:'Accept'},
 {name:'Reject',reject:true},
 {name:'Local',local:true},
 {name:'Rewrite',first:20},
 {name:'Async',later:[[150,'number',20]]},
 {name:'Restore',later:[[150,'number',3]]},
 {name:'Same',first:3},
 {name:'Caption',reject:true,later:[[150,'required',true]]},
 {name:'ParentOnly',reject:true,later:[[150,'other',1]]},
 {name:'Clear',later:[[150,'number',null]]},
 {name:'ClearRestore',later:[[150,'number',null],[450,'number',20]]},
 {name:'PreRestore',later:[[150,'number',null],[250,'number',20]]},
 {name:'Ceiling',first:30},
 {name:'Floor',first:1,down:true},
 {name:'Down',first:20,down:true},
 {name:'Fraction',first:8.5,step:.25},
 {name:'EmptyAccept',initial:null,times:2},
 {name:'EmptyReject',initial:null,times:2,reject:true},
 {name:'EmptyLocal',initial:null,times:2,local:true},
 {name:'RepeatedReject',times:2,reject:true},
 {name:'Return',first:2},
 {name:'ReturnRecover',first:2,later:[[450,'number',20]]},
 {name:'Late',later:[[450,'number',20]]},
 {name:'ChangeStep',later:[[150,'step',2]],times:2},
 {name:'ChangeMax',later:[[150,'max',4]]},
 {name:'LowClear',initial:2,later:[[150,'number',null]]}
].map(v=>({initial:3,min:1,max:30,step:1,times:1,...v}))
const ticks=[149,151,249,251,299,301,449,451,533,535,600]
const viewport={width:320,height:32+44*cases.length}
const base={version,react:lib('react/package.json').version,script:sha(source),viewport,cases,ticks}
if(!recheck) write('plan.json',base)
const jsx=`
import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider,SpinButton,webLightTheme,webDarkTheme} from '@fluentui/react-components'
function Field({spec}) {
 const {name,min,local,reject,later}=spec
 const [value,setValue]=React.useState(spec.initial)
 const [required,setRequired]=React.useState(false)
 const [other,setOther]=React.useState(0)
 const [step,setStep]=React.useState(spec.step)
 const [max,setMax]=React.useState(spec.max)
 const binding=local ? {defaultValue:spec.initial} : {value}
 const count=React.useRef(0)
 React.useLayoutEffect(()=>{
  window.models[name]={value,required,other,step,max,commits:++count.current}
 })
 const handler=(event,data)=>{
  const ctx=window.ctx
  if(ctx.name!==name) throw Error('late request from '+name)
  const first=!ctx.requests.length && ctx.press===1
  const request=data.value
  ctx.requests.push({ms:Date.now()-ctx.start,value:request,text:data.displayValue??null,type:event.type,
     nativeType:event.nativeEvent.type,sameEvent:event.nativeEvent===window.downEvent,
     target:event.target.tagName,current:event.currentTarget?.tagName??null})
  if(first&&later) for(const [time,kind,to] of later) setTimeout(()=>{
     const setters={number:setValue,required:setRequired,other:setOther,step:setStep,max:setMax}
     ctx.updates.push([Date.now()-ctx.start,kind,to])
     setters[kind](to)
  },time)
  if(!reject&&!local) setValue(first && 'first' in spec ? spec.first : request)
 }
 return <div><SpinButton aria-label={name} {...binding} required={required} min={min} max={max} step={step}
   incrementButton={{'aria-label':name+' up'}} decrementButton={{'aria-label':name+' down'}} onChange={handler}/></div>
}
function App(){return <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}
  style={{display:'flex',flexDirection:'column',gap:12,padding:16,boxSizing:'border-box',height:'100vh'}}>
  {window.fields.map(spec=><Field key={spec.name} spec={spec}/>)}
</FluentProvider>}
createRoot(document.getElementById('app')).render(<App/>)
`
const bundle=recheck?null:lib('esbuild').buildSync({stdin:{contents:jsx,loader:'jsx',resolveDir:ref},bundle:true,write:false}).outputFiles[0].text


// The page clock is paused. Only advance it before all presses and after the final
// quiet period. Five device-scale PNGs must match before a frame is accepted.
async function capturePanel(page,theme,scale,phase){
 for(let attempt=1;attempt<=3;attempt++){
   const frame=await captureFive(page,theme,scale,phase,attempt)
   if(frame)return frame
 }
 throw Error('Missing stable set of five for '+theme+'-'+scale+'-'+phase)
}

async function captureFive(page,theme,scale,phase,attempt){
 const file=theme+'-'+scale+'-'+phase+'.png'
 await page.evaluate(async()=>{
   await document.fonts.ready
   const finite=document.getAnimations().filter(a=>a.effect?.getTiming().iterations!==Infinity)
   await Promise.allSettled(finite.map(a=>a.finished))
 })
 const inspect=()=>page.evaluate(()=>{
   function box(el){
    const {x,y,width,height}=el.getBoundingClientRect()
    return {x,y,width,height}
   }
   const rows=window.fields.map(({name})=>{
     const input=document.querySelector('input[aria-label="'+name+'"]')
     const node=input.parentElement
     const up=node.querySelector('button[aria-label="'+name+' up"]')
     const down=node.querySelector('button[aria-label="'+name+' down"]')
     return {name,bounds:box(node),row:box(node.parentElement),editor:box(input),up:box(up),down:box(down),
       display:input.value,raw:input.getAttribute('aria-valuenow'),disabled:[up.disabled,down.disabled]}
   })
   return {rows,focus:document.activeElement.getAttribute('aria-label'),scroll:[scrollX,scrollY],
      viewport:{width:innerWidth,height:innerHeight},scale:devicePixelRatio}
 })
 // Playwright freezes page time, but a completed CSS effect can still have a
 // composited layer. Leave Chrome time to retire it before sampling all five.
 await page.clock.runFor(34)
 await new Promise(done=>setTimeout(done,500))
 const state=await inspect()
 const hashes=[]
 let png
 for(let i=0;i<5;i++){
   await page.clock.runFor(34)
   png=await page.screenshot({caret:'initial',scale:'device'})
   const digest=sha(png)
   hashes.push(digest)
   const folder=path.join(root,'frames')
   fs.mkdirSync(folder,{recursive:true})
   const dest=path.join(folder,digest+'.png')
   if(!fs.existsSync(dest))fs.writeFileSync(dest,png,{flag:'wx'})
   assert.equal(sha(fs.readFileSync(dest)),digest)
 }
 const frame={file,attempt,hashes,...state}
 fs.appendFileSync(path.join(root,'frames','attempts.jsonl'),JSON.stringify(frame)+'\n')
 assert.deepEqual(await inspect(),state)
 if(new Set(hashes).size!==1)return null
 fs.writeFileSync(path.join(root,file),png,{flag:'wx'})
 return frame
}

function verifyFrame(frame,data,phase){
 const {theme,scale}=data
 const {file,hashes,rows}=frame
 const attempts=read('frames/attempts.jsonl').toString().trim().split('\n').map(s=>JSON.parse(s)).filter(s=>s.file===file)
 assert.deepEqual(attempts.at(-1),frame)
 assert.equal(attempts.length,frame.attempt)
 for(const [i,sample] of attempts.entries()){
  assert.equal(sample.attempt,i+1)
  assert.equal(sample.hashes.length,5)
  assert.equal(new Set(sample.hashes).size===1,i+1===attempts.length)
  for(const h of sample.hashes)assert.equal(sha(read('frames/'+h+'.png')),h)
 }
 assert.equal(file,theme+'-'+scale+'-'+phase+'.png')
 const png=read(file),digest=sha(png)
 assert.deepEqual(hashes,Array(5).fill(digest))
 assert.equal(sha(read('frames/'+digest+'.png')),digest)
 assert.equal(png.readUInt32BE(16),viewport.width*scale)
 assert.equal(png.readUInt32BE(20),viewport.height*scale)
 assert.equal(frame.scale,scale)
 assert.deepEqual(frame.viewport,viewport)
 assert.deepEqual(frame.scroll,[0,0])
 assert.deepEqual(rows.map(r=>r.name),cases.map(c=>c.name))
 for(const [i,{name,down}] of cases.entries()){
   const row=rows[i],item=data.cases[name]
   const sample=phase==='initial'?item.presses[0].rows[0]:item.presses.at(-1).rows.at(-1)
   for(const k of ['display','raw','disabled'])assert.deepEqual(row[k],sample[k])
   assert.deepEqual(down?row.down:row.up,item.box)
   for(const box of [row.bounds,row.row,row.editor,row.up,row.down]){
     assert(box.x>=0&&box.y>=0&&box.width>0&&box.height>0)
     assert(box.x+box.width<=viewport.width&&box.y+box.height<=viewport.height)
   }
   if(i)assert(rows[i-1].bounds.y+rows[i-1].bounds.height<=row.bounds.y)
 }
 if(phase==='initial')assert.equal(frame.focus,null)
 if(phase==='final')assert.equal(frame.focus,data.cases[cases.at(-1).name].presses.at(-1).rows.at(-1).focus)
 return digest
}

async function profile(browser,theme,scale){
 const page=await browser.newPage({offline:true,viewport,deviceScaleFactor:scale})
 const errors=[]
 page.on('pageerror',error=>errors.push(String(error)))
 const data={version,browser:browser.version(),theme,scale,bundle:sha(bundle),cases:{},frames:{},errors}
 const file=path.join(root,theme+'-'+scale+'.json')
 try{
  await page.clock.install({time:new Date('2026-01-01T00:00:00Z')})
  await page.clock.pauseAt(new Date('2026-01-01T00:00:10Z'))
  await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
  await page.evaluate(({cases,theme})=>{
    window.fields=cases;window.dark=theme==='dark';window.models={}
    for(const type of ['pointerdown','mousedown','pointerup','mouseup','click','mouseleave','pointercancel']){
     document.addEventListener(type,event=>{
       const c=window.ctx,b=event.target.closest?.('button')
       if(!c||!b||b.getAttribute('aria-label')!==c.label||(type==='mouseleave'&&b!==event.target)) return
       if(type==='mousedown')window.downEvent=event
       c.events.push({ms:Date.now()-c.start,type,disabled:b.disabled,target:event.target.tagName,button:b.getAttribute('aria-label'),trusted:event.isTrusted})
     },true)
    }
  },{cases,theme})
  await page.addScriptTag({content:bundle})
  await page.waitForSelector('input',{state:'attached'})
  await page.evaluate(()=>document.fonts.ready)
  data.frames.initial=await capturePanel(page,theme,scale,'initial')
  for(const {name,down,times} of cases){
    const label=name+(down?' down':' up')
    const box=await page.locator('button[aria-label="'+label+'"]').boundingBox()
    const point=[box.x+box.width/2,box.y+box.height/2]
    const record=data.cases[name]={label,box,point,presses:[]}
    for(let press=1;press<=times;press++){
     await page.mouse.move(...point)
     await page.evaluate(({name,label,point,press})=>{
       const b=document.elementFromPoint(...point)?.closest('button')
       if(b?.getAttribute('aria-label')!==label||b.disabled) throw Error('bad hit '+label)
       window.ctx={name,label,press,start:Date.now(),events:[],updates:[],requests:[]}
     },{name,label,point,press})
     const rows=[]
     async function sample(stage){
      rows.push(await page.evaluate(stage=>{
        const c=window.ctx
        const input=document.querySelector('input[aria-label="'+c.name+'"]')
        const buttons=[...input.parentElement.querySelectorAll('button')]
        return {stage,ms:Date.now()-c.start,display:input.value,raw:input.getAttribute('aria-valuenow'),
          disabled:buttons.map(b=>b.disabled),focus:document.activeElement.getAttribute('aria-label'),
          parent:window.models[c.name],requests:c.requests.map(r=>r.value),eventCount:c.events.length}
      },stage))
     }
     await sample('before')
     await page.mouse.down();await sample('down')
     let t=0
     for(const ms of ticks){await page.clock.runFor(ms-t);t=ms;await sample('held-'+ms)}
     await page.mouse.up();await sample('release')
     await page.clock.runFor(500);await sample('wait')
     await page.mouse.move(6,6);await page.clock.runFor(500);await sample('leave')
     const ctx=await page.evaluate(()=>{const c=window.ctx;window.ctx=null;return c})
     record.presses.push({rows,requests:ctx.requests,events:ctx.events,updates:ctx.updates})
    }
  }
  data.frames.final=await capturePanel(page,theme,scale,'final')
  return data
 } finally{
  fs.writeFileSync(file,JSON.stringify(data,null,2))
  await page.close()
 }
}

// Expected request prefixes through release. Repeat requests from one press
// reuse its down event and compare with the value captured for that press.
const expected={
 Accept:[[4,5,6]], Reject:[[4,5,6]], Local:[[4,5,6]], Rewrite:[[4,21,22]],
 Async:[[4,21,22]], Restore:[[4,4,5]], Same:[[4,5,6]], Caption:[[4,4,5]],
 ParentOnly:[[4,4,5]], Clear:[[4,2]], ClearRestore:[[4,2]], PreRestore:[[4,21,22]],
 Ceiling:[[4,30,30]], Floor:[[2,1,1]], Down:[[2,19,18]], Fraction:[[3.25,8.75,9]],
 EmptyAccept:[[2],[3,4,5]], EmptyReject:[[2],[3,4,5]], EmptyLocal:[[2],[3,4,5]],
 RepeatedReject:[[4,5,6],[7,8,9]], Return:[[4]], ReturnRecover:[[4,21]], Late:[[4,5,21]],
 ChangeStep:[[4,5,6],[8,10,12]], ChangeMax:[[4,5,6]], LowClear:[[3]]
}
const stages=['before','down',...ticks.map(t=>'held-'+t),'release','wait','leave']
const clock=[0,0,...ticks,600,1100,1600]

function verifyPress(spec,press,index,state){
 const {name,local,reject}=spec
 const {rows,events,updates,requests}=press
 const held=expected[name][index]
 const bound=name==='Ceiling'||name==='Floor'
 const after=bound?[...held,...Array(4).fill(held.at(-1))]:held
 const times=name==='ReturnRecover'?[0,534]:[0,300,534].slice(0,held.length)
 const label=name+(spec.down?' down':' up')
 assert.deepEqual(rows.map(s=>s.stage),stages)
 assert.deepEqual(rows.map(s=>s.ms),clock)
 assert.deepEqual(updates,index?[]:spec.later||[])
 assert.deepEqual(requests.map(r=>r.value),after)
 assert.deepEqual(requests.slice(0,held.length).map(r=>r.ms),times)
 let last=-1
 for(const r of requests){
   assert(r.ms>last&&r.ms<1100)
   if(r.ms>534)assert(bound&&r.ms>600)
   assert.deepEqual(r,{ms:r.ms,value:r.value,text:null,type:'mousedown',nativeType:'mousedown',
    sameEvent:true,target:'svg',current:r.ms===0?'BUTTON':null})
   last=r.ms
 }
 const order=bound?['pointerdown','mousedown','pointerup','mouseleave']:
    ['pointerdown','mousedown','pointerup','mouseup','click','mouseleave']
 assert.deepEqual(events.map(e=>e.type),order)
 for(const e of events){
   assert.deepEqual(e,{type:e.type,ms:e.type==='mouseleave'?1100:e.type.endsWith('down')?0:600,
      target:e.type==='mouseleave'?'BUTTON':'svg',disabled:bound&&!e.type.endsWith('down'),trusted:true,button:label})
 }
 const transitions=updates.map(([ms,key,to])=>[ms,key==='number'?'value':key,to])
 if(!reject)requests.forEach((r,i)=>{
   const to=!index&&!i&&'first' in spec?spec.first:r.value
   transitions.push([r.ms,local?'local':'value',to])
 })
 transitions.sort((a,b)=>a[0]-b[0])
 for(const [pos,row] of rows.entries()){
    while(pos&&transitions.length&&transitions[0][0]<=row.ms){
       const [,key,v]=transitions.shift()
       if(key==='local')state.local=v
       else if(state.parent[key]!==v){state.parent[key]=v;state.parent.commits++}
    }
    const n=local?state.local:state.parent.value
    assert.deepEqual(row.parent,state.parent)
    assert.equal(row.display,n===null?'':String(n))
    assert.equal(row.raw,n===null?null:String(n))
    assert.deepEqual(row.disabled,[n===state.parent.max,n===spec.min])
    const count=pos===0?0:row.stage.startsWith('held-')||row.stage==='down'?2:row.stage==='leave'?order.length:order.length-1
    assert.equal(row.eventCount,count)
    assert.deepEqual(row.requests,pos?requests.filter(r=>r.ms<=row.ms).map(r=>r.value):[])
    assert(Object.hasOwn(row,'focus'))
 }
 assert.equal(transitions.length,0)
 assert.deepEqual(rows.at(-4).requests,held)
 assert.deepEqual(rows.at(-3).requests,held)
 assert.deepEqual(rows.at(-2).requests,after)
 assert.deepEqual(rows.at(-1).requests,after)
 return {held,release:rows.at(-3).requests,wait:rows.at(-2).requests,leave:rows.at(-1).requests,
     time:requests.map(r=>r.ms),display:rows.at(-4).display}
}

function audit(){
 assert.deepEqual(json('plan.json'),base)
 assert.deepEqual(cases.map(c=>c.name),Object.keys(expected))
 const report={hashes:{'source.cjs':sha(source),'plan.json':sha(read('plan.json'))},
    profiles:0,fields:0,presses:0,rows:0,requests:0,continued:0,focusDifferences:[],cases:{}}
 let first
 for(const theme of ['light','dark']) for(const scale of [1,2]){
  const profile=theme+'-'+scale
  const filename=profile+'.json'
  const data=json(filename)
  report.hashes[filename]=sha(read(filename))
  assert.deepEqual([data.theme,data.scale,data.version,data.errors],[theme,scale,version,[]])
  assert.match(data.browser,/^159\./)
  if(!first)first=data
  assert.equal(data.browser,first.browser)
  assert.equal(data.bundle,first.bundle)
  assert.deepEqual(Object.keys(data.cases),Object.keys(expected))
  for(const phase of ['initial','final']){
    const frame=data.frames[phase]
    report.hashes[frame.file]=verifyFrame(frame,data,phase)
    assert.deepEqual(frame.rows,first.frames[phase].rows)
  }
  report.profiles++
  for(const spec of cases){
   const {name,times}=spec
   const item=data.cases[name]
   const {label,point,box,presses}=item
   assert.equal(label,name+(spec.down?' down':' up'))
   assert.deepEqual(point,[box.x+box.width/2,box.y+box.height/2])
   assert.deepEqual(box,first.cases[name].box)
   assert.equal(presses.length,times)
   const state={local:spec.initial,parent:{value:spec.initial,required:false,other:0,step:spec.step,max:spec.max,commits:1}}
   report.fields++
   if(!report.cases[name])report.cases[name]=[]
   for(const [i,press] of presses.entries()){
     const s=verifyPress(spec,press,i,state)
     if(data===first)report.cases[name].push(s)
     else assert.deepEqual(s,report.cases[name][i])
     for(const [j,row] of press.rows.entries()){
       const ref=first.cases[name].presses[i].rows[j]
       if(row.focus!==ref.focus)report.focusDifferences.push({profile,name,press:i+1,stage:row.stage,actual:row.focus,light1:ref.focus})
       assert.deepEqual(Object.keys(row),Object.keys(ref))
       for(const key of Object.keys(ref)) if(key!=='focus')assert.deepEqual(row[key],ref[key])
     }
     report.presses++
     report.rows+=press.rows.length
     report.requests+=press.requests.length
     if(s.wait.length>s.held.length)report.continued++
   }
  }
 }
 report.version=version
 report.browser=first.browser
 report.bundle=first.bundle
 return report
}
async function main(){
 if(!recheck){
  const browser=await lib('playwright-core').chromium.launch({channel:'chrome',headless:true,args:['--disable-background-networking']})
  try{
   for(const theme of ['light','dark']) for(const scale of [1,2]){
     await profile(browser,theme,scale)
   }
  }finally{await browser.close()}
 }
 const report=audit()
 if(recheck)console.log(JSON.stringify(report,null,2))
 else write('browser-audit.json',report)
}
main().catch(e=>{console.error(e);process.exitCode=1})
