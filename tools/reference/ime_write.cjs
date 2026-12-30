const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const root=fs.mkdtempSync('../../target/rust/ime-write-')
console.log(root)
async function run(){
 const browser=await chromium.launch({channel:'chrome',headless:true})
 const out={browser:browser.version(),cases:{}}
 try{
  for(const scale of [1,2])for(const theme of ['light','dark'])for(const kind of ['input','textarea'])for(const mode of ['reject','echo','accept','preeditOnly','replaceOnce']){
   const page=await browser.newPage({offline:true,deviceScaleFactor:scale,colorScheme:theme})
   const cdp=await page.context().newCDPSession(page)
   await page.setContent('<!doctype html><body><'+kind+' id="field"></'+kind+'><button>Next</button>')
   await page.evaluate(mode=>{
    const f=document.querySelector('#field')
    f.value='Base'
    f.focus()
    f.select()
    window.events=[]
    const selection=()=>[f.value,f.selectionStart,f.selectionEnd]
    let first=true
    window.snapshot=()=>({focused:document.activeElement===f,selection:selection(),events:window.events.splice(0)})
    for(const type of ['compositionstart','compositionupdate','compositionend','beforeinput','input','change']){
     document.addEventListener(type,e=>{
      window.events.push([type,e.isComposing,e.inputType,e.data,...selection()])
      if(type!=='input')return
      if(mode==='reject'||(mode==='preeditOnly'&&e.isComposing))f.value='Base'
      if(mode==='echo')f.value=f.value
      if(mode==='replaceOnce'&&first)f.value='Q\u{1F600}'
      first=false
     })
    }
   },mode)
   const states=[]
   for(const text of ['n','ni']){
    await cdp.send('Input.imeSetComposition',{text,selectionStart:text.length,selectionEnd:text.length})
    states.push(await page.evaluate(()=>window.snapshot()))
   }
   await cdp.send('Input.insertText',{text:'\u4f60'})
   states.push(await page.evaluate(()=>window.snapshot()))
   await page.keyboard.press('Tab')
   states.push(await page.evaluate(()=>window.snapshot()))
   const key=kind+'-'+mode
   if(out.cases[key])assert.deepEqual(states,out.cases[key])
   else out.cases[key]=states
   fs.writeFileSync(root+'/'+theme+'-'+scale+'-'+key+'.json',JSON.stringify(states,null,2))
   await page.close()
  }
  for(const kind of ['input','textarea']){
   const rows=mode=>out.cases[kind+'-'+mode]
   assert.deepEqual(rows('echo'),rows('accept'))
   assert.deepEqual(rows('reject').map(row=>row.selection),Array(4).fill(['Base',4,4]))
   assert.deepEqual(rows('reject').flatMap(row=>row.events.map(event=>event[0])),
     [...Array(2).fill(['compositionstart','compositionupdate','beforeinput','input']).flat(),'beforeinput','input'])
   assert.deepEqual(rows('preeditOnly')[3].events.map(e=>e[0]),['change'])
   assert.deepEqual(rows('replaceOnce')[2].selection,['Q\u{1F600}\u4f60',4,4])
  }
  fs.writeFileSync(root+'/report.json',JSON.stringify(out,null,2))
 }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
