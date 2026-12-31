const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {settle,capture}=require('./stable.cjs')
const focus=process.argv.includes('--focus')
const version=require('./node_modules/@fluentui/react-components/package.json').version
const code=require('esbuild').buildSync({entryPoints:['selections.jsx'],bundle:true,write:false}).outputFiles[0].text
function inspect(){
  return [...document.querySelectorAll('.fui-Tab,.fui-Tag,.fui-InteractionTagPrimary,.fui-InteractionTagSecondary')].map(el=>{
    const {x,y,width,height}=el.getBoundingClientRect()
    const s=getComputedStyle(el)
    return {name:el.getAttribute('aria-label')||el.querySelector('.fui-Tab__content')?.textContent||el.textContent,
      box:[x,y,width,height],color:s.color,fill:s.backgroundColor,stroke:s.borderTopColor,
      indicator:getComputedStyle(el,'::after').backgroundColor,selected:el.getAttribute('aria-selected'),
      active:el.matches(':active'),hover:el.matches(':hover'),focused:el===document.activeElement}
  })
}
async function record(page,key,root){
  const states=[]
  async function shot(mode,actions){
    for(const step of actions){
      if(step.pointerMove) await page.mouse.move(...step.pointerMove)
      if(step.pointerDown) await page.mouse.down()
      if(step.pointerUp) await page.mouse.up()
      if(step.key) await page.keyboard.press(step.key)
    }
    await settle(page)
    const rows=await page.evaluate(inspect)
    assert.equal(rows.length,17)
    assert.equal(new Set(rows.map(row=>row.name)).size,17)
    const hashes=await capture(page,root+'/'+key+'-'+mode+'.png',{frozen:true})
    states.push({mode,rows,actions,hashes})
  }
  const outside={pointerMove:[1,1]}
  if(focus){
    for(const name of ['Browse','Keep','Remove']){
      await shot(name+'-focus',Array.from({length:name==='Browse'?6:1},()=>({key:'Tab'})))
      assert.deepEqual(states.at(-1).rows.filter(row=>row.focused).map(row=>row.name),[name])
    }
    return states
  }
  await shot('custom',[outside])
  let release=[]
  for(const name of ['Files','Tuesday','Red','Spring','Summer','Browse','Keep','Remove']){
    const [x,y,w,h]=states[0].rows.find(row=>row.name===name).box
    const p=[Math.floor(x+w/2),Math.floor(y+h/2)]
    await shot(name+'-hover',[...release,{pointerMove:p}])
    assert(states.at(-1).rows.find(row=>row.name===name).hover)
    await shot(name+'-pressed',[{pointerDown:p}])
    assert(states.at(-1).rows.find(row=>row.name===name).active)
    release=[outside,{pointerUp:[1,1]}]
  }
  const toggle=[{pointerMove:[64,32]},{pointerDown:[64,32]},{pointerUp:[64,32]},outside]
  await shot('standard',[...release,...toggle])
  await shot('restore',toggle)
  assert.deepEqual(states[0].rows,states.at(-1).rows)
  return states
}
async function run(){
  assert.equal(version,'9.75.0')
  const root=fs.mkdtempSync(focus?'../../target/rust/selections-focus-web-':'../../target/rust/selections-web-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try{
    for(const theme of ['light','dark']) for(const scale of [1,2]){
      const key=theme+'-'+scale
      const page=await browser.newPage({viewport:{width:480,height:392},colorScheme:theme,
        deviceScaleFactor:scale,reducedMotion:'reduce',offline:true})
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(value=>window.dark=value,theme==='dark')
      await page.addScriptTag({content:code})
      await page.waitForSelector('.fui-InteractionTagSecondary')
      const states=await record(page,key,root)
      fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({version,browser:browser.version(),states},null,2))
      await page.close()
    }
  }finally{await browser.close()}
}
run().catch(error=>{console.error(error);process.exitCode=1})
