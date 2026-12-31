const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {settle,capture}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
async function record(page,key,root,{inspect,names,viewport,keyboard,scenario,extraModes=[]}){
  const states=[]
  async function shot(mode,actions,delay=0){
    for(const step of actions){
      if(step.key) await page.keyboard.press(step.key)
      if(step.assertFocused) {
        const focused=await page.evaluate(()=>document.activeElement.getAttribute('aria-label'))
        assert.equal(focused,step.assertFocused)
      }
      if(step.pointerMove) await page.mouse.move(...step.pointerMove)
      if(step.pointerDown) await page.mouse.down()
      if(step.pointerUp) await page.mouse.up()
    }
    await settle(page)
    if(delay){
      await page.waitForTimeout(delay)
      await settle(page)
    }
    const rows=await page.evaluate(inspect)
    assert.deepEqual(rows.map(r=>r.name),names)
    assert(rows.every(r=>r.direction===(mode.endsWith("rtl")?"rtl":"ltr")))
    const hashes=await capture(page,root+'/'+key+'-'+mode+'.png',{frozen:true})
    states.push({mode,rows,actions,hashes})
  }
  const outside={pointerMove:[1,1]}
  const click=([x,y,w,h])=>{
    const p=[x+w/2,y+h/2]
    return [{pointerMove:p},{pointerDown:p},{pointerUp:p},outside]
  }
  if(scenario){
    await scenario(page,states,shot,click,outside)
    return states
  }
  if(keyboard){
    for(const name of keyboard) await shot(name,[{key:'Tab'},{assertFocused:name}])
    return states
  }
  await shot('standard',[outside])
  for(const mode of ['custom','custom-rtl','standard-rtl',...extraModes,'restore']){
    const {x,y,width,height}=await page.getByRole('button',{name:'Next',exact:true}).boundingBox()
    assert(y+height<=viewport.height)
    await shot(mode,click([x,y,width,height]))
  }
  assert.deepEqual(states[0].rows,states.at(-1).rows)
  return states
}
module.exports=async function run(options){
  const {entry, prefix, viewport, ready}=options
  const code=require('esbuild').buildSync({entryPoints:[entry],bundle:true,write:false}).outputFiles[0].text
  assert.equal(version,'9.75.0')
  const root=fs.mkdtempSync('../../target/rust/'+prefix+'-web-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try{
    for(const theme of ['light','dark']) for(const scale of [1,2]){
      const key=theme+'-'+scale
      const page=await browser.newPage({viewport,colorScheme:theme,
        deviceScaleFactor:scale,reducedMotion:'reduce',offline:true})
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(value=>window.dark=value,theme==='dark')
      await page.addScriptTag({content:code})
      await page.waitForSelector(ready)
      const states=await record(page,key,root,options)
      fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({version,browser:browser.version(),states},null,2))
      await page.close()
    }
  }finally{await browser.close()}
}
