const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({entryPoints:['toaster_placement.jsx'],bundle:true,write:false}).outputFiles[0].text
const viewport={width:1008,height:480}

async function measure(page,key,root){
  await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
  await page.evaluate(dark=>window.dark=dark,key.startsWith('dark'))
  await page.addScriptTag({content:code})
  await page.waitForSelector('button')
  const cdp=await page.context().newCDPSession(page)
  await page.keyboard.press('Tab')
  const states=[]
  for(let i=0;i<5;i++){
    await page.keyboard.press('Enter')
    await page.waitForFunction(()=>document.querySelectorAll('.fui-Toast').length===8)
    const hashes=await capture(page,root+'/'+key+'-'+i+'.png',{store:root+'/frames'})
    const state=await page.evaluate(()=>{
      const box=n=>{
        const {x,y,width,height}=n.getBoundingClientRect()
        return [x,y,width,height]
      }
      const groups=Array.from(document.querySelectorAll('.fui-Toaster'),group=>({
        position:group.dataset.toasterPosition,dir:getComputedStyle(group).direction,box:box(group),
        items:Array.from(group.querySelectorAll('[role=listitem]'),item=>{
          const toast=item.querySelector('.fui-Toast')
          const title=item.querySelector('.fui-ToastTitle')
          const body=item.querySelector('.fui-ToastBody')
          return {title:title.textContent,body:body.textContent,
            boxes:{item:box(item),toast:box(toast),title:box(title),body:box(body)}}
        }),
      }))
      return {groups,focus:document.activeElement.textContent,button:box(document.querySelector('button')),
        provider:document.querySelector('.fui-FluentProvider .fui-FluentProvider').dir}
    })
    const {nodes}=await cdp.send('Accessibility.getFullAXTree')
    const ax=nodes.filter(n=>!n.ignored&&['list','listitem','button'].includes(n.role.value))
      .map(n=>[n.role.value,n.name?.value??'',n.description?.value??'',n.properties?.some(p=>p.name==='focused'&&p.value.value)??false])
    states.push({...state,ax,hashes})
  }
  assert.deepEqual(states[0],states[4])
  return states
}

async function run(){
  const root=fs.mkdtempSync('../../target/rust/toaster-placement-web-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try{
    for(const theme of ['light','dark'])for(const scale of [1,2]){
      const key=theme+'-'+scale
      const page=await browser.newPage({offline:true,locale:'en-US',viewport,deviceScaleFactor:scale,reducedMotion:'reduce'})
      try{
        const states=await measure(page,key,root)
        fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({version,theme,scale,viewport,chrome:browser.version(),states},null,2))
        console.log(key,states.length)
      }finally{await page.close()}
    }
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
