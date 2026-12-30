const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const reflow=process.argv.includes('--reflow')
const arrows=reflow||process.argv.includes('--arrow')
const entry=reflow?'tooltip-reflow.jsx':arrows?'tooltip-arrow.jsx':'tooltip-direction.jsx'
const code=require('esbuild').buildSync({entryPoints:[entry],bundle:true,write:false}).outputFiles[0].text
const viewport=reflow?{width:600,height:400}:arrows?{width:520,height:400}:{width:800,height:520}

async function measure(page,key,root){
  await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
  await page.evaluate(dark=>window.dark=dark,key.startsWith('dark'))
  await page.addScriptTag({content:code})
  await page.waitForSelector('button')
  const cdp=await page.context().newCDPSession(page)
  const states=[]
  const actions=reflow?['rest','Tab',{scroll:80},{scroll:176},{scroll:80},{scroll:0},'Escape',
    'Tab',{width:800},{width:600},'Escape']:arrows?['rest','Tab','Tab','Tab','Tab','Escape']:
    ['rest',...Array(8).fill('Tab'),'Escape','Shift+Tab','Tab','Escape']
  for(const action of actions){
    if(typeof action==='object'){
      if(action.width)await page.setViewportSize({...viewport,width:action.width})
      else{
        const y=await page.locator('[data-pane]').evaluate(n=>n.scrollTop)
        await page.mouse.move(24,160)
        await page.mouse.wheel(0,action.scroll-y)
        await page.waitForFunction(y=>document.querySelector('[data-pane]').scrollTop===y,action.scroll)
      }
    }else if(action!=='rest')await page.keyboard.press(action)
    await page.waitForTimeout(380)
    const hashes=await capture(page,root+'/'+key+'-'+states.length+'.png',{store:root+'/frames'})
    const dom=await page.evaluate(withArrow=>{
      function box(n){
        const b=n.getBoundingClientRect()
        return [b.x,b.y,b.width,b.height]
      }
      const tip=Array.from(document.querySelectorAll('[role=tooltip]')).find(n=>n.offsetWidth&&getComputedStyle(n).visibility==='visible')
      const buttons=Array.from(document.querySelectorAll('button'))
      const parts=tip?Array.from(tip.querySelectorAll('.title,.detail'),n=>({box:box(n),text:n.textContent})):[]
      const extra={}
      const pane=document.querySelector('[data-pane]')
      if(pane)Object.assign(extra,{scroll:pane.scrollTop,width:innerWidth})
      if(withArrow&&tip){
        const arrow=tip.firstElementChild
        const css=getComputedStyle(arrow)
        extra.arrow={box:box(arrow),width:css.width,height:css.height,top:css.top,left:css.left,
          transform:css.transform,placement:tip.dataset.popperPlacement}
      }
      return {...extra,buttons:buttons.map(box),focus:buttons.indexOf(document.activeElement),
        tip:tip?box(tip):null,dir:tip?getComputedStyle(tip).direction:null,parts}
    },arrows)
    const {nodes}=await cdp.send('Accessibility.getFullAXTree')
    const ax=nodes.filter(n=>!n.ignored&&['button','tooltip'].includes(n.role.value)).map(n=>({
      role:n.role.value,name:n.name.value,description:n.description?.value??null,
      focused:n.properties.some(p=>p.name==='focused'&&p.value.value),
    }))
    assert.equal(ax.filter(n=>n.role==='button').length,reflow?2:arrows?4:8)
    states.push({action,hashes,...dom,ax})
  }
  return states
}

async function run(){
  const root=fs.mkdtempSync('../../target/rust/'+(reflow?'tooltip-reflow':arrows?'tooltip-arrow':'tooltip-dir')+'-web-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try{
    for(const theme of ['light','dark'])for(const scale of [1,2]){
      const key=theme+'-'+scale
      const page=await browser.newPage({offline:true,viewport,deviceScaleFactor:scale,locale:'en-US',reducedMotion:'reduce'})
      try{
        const states=await measure(page,key,root)
        fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({version,theme,scale,viewport,chrome:browser.version(),states},null,2))
        console.log(key,states.length)
      }finally{await page.close()}
    }
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
