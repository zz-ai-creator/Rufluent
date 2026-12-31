const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {settle,capture}=require('./stable.cjs')
const clear=process.argv.includes('--clear-selection')
const version=require('./node_modules/@fluentui/react-components/package.json').version
const code=require('esbuild').buildSync({entryPoints:['surface_states.jsx'],bundle:true,write:false}).outputFiles[0].text
function inspect(){
  const items=[...document.querySelectorAll('.fui-Card,.fui-TreeItemLayout')]
  return items.map(el=>{
    const {x,y,width,height}=el.getBoundingClientRect()
    const name=el.getAttribute('aria-label')||el.innerText
    return {name,box:[x,y,width,height],color:getComputedStyle(el).color,fill:getComputedStyle(el).backgroundColor,rim:getComputedStyle(el,"::after").borderColor,hover:el.matches(':hover'),active:el.matches(':active')}
  })
}
async function record(page,key,root){
  const states=[]
  async function shot(mode,actions){
    for(const step of actions){
      if(step.pointerMove) await page.mouse.move(...step.pointerMove)
      if(step.pointerDown) await page.mouse.down()
      if(step.pointerUp) await page.mouse.up()
    }
    await settle(page)
    const rows=await page.evaluate(inspect)
    assert.equal(rows.length,6)
    assert.equal(new Set(rows.map(row=>row.name)).size,6)
    const hashes=await capture(page,root+'/'+key+'-'+mode+'.png',{frozen:true})
    const selection=await page.evaluate(()=>getSelection().toString())
    if(clear) assert.equal(selection,'')
    states.push({mode,rows,actions,hashes,selection})
  }
  const outside={pointerMove:[1,1]}
  await shot('custom',[outside])
  let release=[]
  for(const name of ['Archive','Filled','Alternative','Outline','Subtle','Clear']){
    const [x,y,w,h]=states[0].rows.find(row=>row.name===name).box
    const p=[Math.floor(x+w/2),Math.floor(y+h/2)]
    await shot(name+'-hover',[...release,{pointerMove:p}])
    assert(states.at(-1).rows.find(row=>row.name===name).hover)
    release=[outside]
    if(name==='Archive'||name==='Clear'){
      await shot(name+'-pressed',[{pointerDown:p}])
      assert(states.at(-1).rows.find(row=>row.name===name).active)
      release.push({pointerUp:[1,1]})
      if(clear) release.push({pointerDown:[1,1]},{pointerUp:[1,1]})
    }
  }
  const toggle=[{pointerMove:[64,32]},{pointerDown:[64,32]},{pointerUp:[64,32]},outside]
  await shot('standard',[...release,...toggle])
  await shot('restore',toggle)
  assert.deepEqual(states[0].rows,states.at(-1).rows)
  return states
}
async function run(){
  assert.equal(version,'9.75.0')
  const root=fs.mkdtempSync(clear?'../../target/rust/surface-clear-web-':'../../target/rust/surface-states-web-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try{
    for(const theme of ['light','dark']) for(const scale of [1,2]){
      const key=theme+'-'+scale
      const page=await browser.newPage({viewport:{width:384,height:440},colorScheme:theme,
        deviceScaleFactor:scale,reducedMotion:'reduce',offline:true})
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(value=>window.dark=value,theme==='dark')
      await page.addScriptTag({content:code})
      await page.waitForSelector('.fui-TreeItemLayout')
      const states=await record(page,key,root)
      fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({version,browser:browser.version(),states},null,2))
      await page.close()
    }
  }finally{await browser.close()}
}
run().catch(error=>{console.error(error);process.exitCode=1})
