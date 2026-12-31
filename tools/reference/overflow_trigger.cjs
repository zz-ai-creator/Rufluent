const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {settle,capture}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
const keyboard=process.argv.includes('--keyboard')
const code=require('esbuild').buildSync({entryPoints:['overflow_trigger.jsx'],bundle:true,write:false}).outputFiles[0].text
function inspect(){
  const el=document.querySelector('.fui-AvatarGroup button')
  const {x,y,width,height}=el.getBoundingClientRect()
  const css=getComputedStyle(el)
  const surface=document.querySelector('.fui-PopoverSurface')
  return [{name:'More',box:[x,y,width,height],expanded:el.getAttribute('aria-expanded')==='true',
    focused:el===document.activeElement,surfaceFocus:surface===document.activeElement,surfaceOutline:surface&&getComputedStyle(surface).outline,
    hover:el.matches(':hover'),pressed:el.matches(':active'),color:css.color,background:css.backgroundColor,border:css.borderColor}]
}
async function record(page,key,root){
  const states=[]
  await settle(page)
  await page.clock.pauseAt(new Date('2026-01-01T00:01:00Z'))
  async function shot(mode,actions){
    for(const step of actions){
      if(step.pointerMove) await page.mouse.move(...step.pointerMove)
      if(step.pointerDown) await page.mouse.down()
      if(step.pointerUp) await page.mouse.up()
      if(step.key) await page.keyboard.press(step.key)
    }
    await page.clock.runFor(32)
    await page.evaluate(async()=>Promise.allSettled(document.getAnimations().map(a=>a.finished)))
    const rows=await page.evaluate(inspect)
    const hashes=await capture(page,root+'/'+key+'-'+mode+'.png',{frozen:true,virtualClock:true})
    assert.deepEqual(await page.evaluate(inspect),rows)
    states.push({mode,rows,actions,hashes})
  }
  if(keyboard){
    await shot('keyboard-focus',[{key:'Tab'},{key:'Tab'}])
    await shot('keyboard-open',[{key:'Enter'}])
    await shot('keyboard-return',[{key:'Escape'}])
    return states
  }
  const outside={pointerMove:[1,1]},over={pointerMove:[200,236]}
  const down={pointerDown:over.pointerMove},up={pointerUp:over.pointerMove}
  const reset=[{pointerMove:[200,32]},{pointerDown:[200,32]},{pointerUp:[200,32]},outside]
  for(const palette of ['standard','custom']){
    await shot(palette+'-rest',palette==='custom'?reset:[outside])
    await shot(palette+'-hover',[over])
    await shot(palette+'-press',[down])
    await shot(palette+'-open',[up,outside])
    await shot(palette+'-close',[over,down,up,outside])
  }
  return states
}
async function run(){
  assert.equal(version,'9.75.0')
  const root=fs.mkdtempSync('../../target/rust/overflow-trigger-web-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try{
    for(const theme of ['light','dark']) for(const scale of [1,2]){
      const key=theme+'-'+scale
      const page=await browser.newPage({viewport:{width:400,height:320},colorScheme:theme,
        deviceScaleFactor:scale,reducedMotion:'reduce',offline:true})
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(value=>window.dark=value,theme==='dark')
      await page.clock.install({time:new Date('2026-01-01T00:00:00Z')})
      await page.addScriptTag({content:code})
      await page.waitForSelector('.fui-AvatarGroup button')
      const states=await record(page,key,root)
      fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({version,browser:browser.version(),states},null,2))
      await page.close()
    }
  }finally{await browser.close()}
}
run().catch(error=>{console.error(error);process.exitCode=1})
