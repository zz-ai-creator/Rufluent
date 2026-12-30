const fs = require('node:fs')
const assert = require('node:assert/strict')
const {chromium} = require('playwright-core')
const {settle} = require('./stable.cjs')
const version = require('./node_modules/@fluentui/react-components/package.json').version
const code = require('esbuild').buildSync({entryPoints:['surface_themes.jsx'],bundle:true,write:false}).outputFiles[0].text

// Probe Fluent's actual CSS, including descendant slots rendered through portals.
function inspect(scene) {
  const read=(selector,index=0)=>{
    const node=document.querySelectorAll('.fui-'+selector)[index]
    if(!node || !node.getBoundingClientRect().width) throw new Error(selector)
    const s=getComputedStyle(node)
    return {fg:s.color,bg:s.backgroundColor,edge:s.borderRightColor,
      rim:getComputedStyle(node,'::after').borderRightColor}
  }
  if(scene==='base') return {Card:read('Card'),Alternative:read('Card',1),Disabled:read('Card',2),
    Outline:read('Card',3),Inline:read('InlineDrawer'),Avatar:read('AvatarGroupPopover__triggerButton')}
  if(scene==='dialog'||scene==='drawer'){
    const el=scene==='dialog'?'DialogSurface':'OverlayDrawer'
    return {[scene]:read(el),[scene+'Shade']:read(el+'__backdrop')}
  }
  const type=['hint','inverse'].includes(scene)?'Tooltip__content':scene==='Menu'?'MenuPopover':'PopoverSurface'
  return {[scene]:read(type)}
}

async function run(){
  assert.equal(version,'9.75.0')
  const root=fs.mkdtempSync('../../target/rust/surface-themes-web-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try {
    for(const theme of ['light','dark']){
      const page=await browser.newPage({viewport:{width:928,height:510},colorScheme:theme,reducedMotion:'reduce',offline:true})
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(dark=>window.dark=dark,theme==='dark')
      await page.addScriptTag({content:code})
      const states={}
      for(const name of ['custom','standard','restore']){
        const rows=states[name]={}
        for(const scene of ['base','Default','Inverted','Brand','Menu','hint','inverse','dialog','drawer']){
          await page.evaluate(([s,c])=>window.show(s,c),[scene,name!=='standard'])
          await settle(page)
          const sample=await page.evaluate(inspect,scene)
          for(let i=1;i<5;i++) assert.deepEqual(await page.evaluate(inspect,scene),sample)
          Object.assign(rows,sample)
        }
        assert.equal(Object.keys(rows).length,16)
      }
      assert.deepEqual(states.custom,states.restore)
      assert.notDeepEqual(states.custom,states.standard)
      fs.writeFileSync(root+'/'+theme+'.json',JSON.stringify({version,browser:browser.version(),states},null,2))
      await page.close()
    }
  } finally {await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
