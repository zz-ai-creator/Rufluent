const fs = require('node:fs')
const assert = require('node:assert/strict')
const {chromium} = require('playwright-core')
const {capture,settle} = require('./stable.cjs')
const version = require('./node_modules/@fluentui/react-components/package.json').version
const code = require('esbuild').buildSync({entryPoints:['foreground_themes.jsx'],bundle:true,write:false}).outputFiles[0].text

function inspect() {
  if(!window.getSelection().isCollapsed) throw Error('Unexpected text selection')
  const read=(selector,index=0)=>{
    const el=document.querySelectorAll('.fui-'+selector)[index]
    if(!el) throw Error(selector)
    const {x,y,width,height}=el.getBoundingClientRect()
    if(!width || !height) throw Error(selector+' has no box')
    const style=getComputedStyle(el)
    return {box:[x,y,width,height],color:style.color,hover:el.matches(':hover'),press:el.matches(':active')}
  }
  return {
    Calendar:read('AppItem'),Workspace:read('AppItemStatic'),Inbox:read('NavItem'),
    Home:read('Tab__content'),Files:read('Tab__content',1),Locked:read('Tab__content',2),
    Projects:read('TreeItemLayout'),Archive:read('TreeItemLayout',1),Arrow:read('TreeItemLayout__expandIcon'),
    Design:read('Tag'),Finance:read('Tag',1),Draft:read('Tag',2),Details:read('InfoButton'),
    Sharing:read('TeachingPopoverHeader'),Symbol:read('TeachingPopoverHeader__icon'),
    Dismiss:read('TeachingPopoverHeader__dismissButton')
  }
}

async function run(){
  assert.equal(version,'9.75.0')
  const root=fs.mkdtempSync('../../target/rust/foreground-themes-web-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try {
    for(const theme of ['light','dark']) for(const scale of [1,2]){
      const key=theme+'-'+scale
      const page=await browser.newPage({viewport:{width:800,height:440},deviceScaleFactor:scale,
        colorScheme:theme,reducedMotion:'reduce',offline:true})
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(dark=>window.dark=dark,theme==='dark')
      await page.addScriptTag({content:code})
      const states={}
      await page.evaluate(()=>window.show(true))
      await page.waitForSelector('.fui-TeachingPopoverHeader')
      for(const mode of ['custom','standard','restore']){
        if(mode==='custom') await page.mouse.click(16,32)
        else await page.mouse.click(64,32)
        await page.mouse.move(1,1)
        for(const state of ['rest','hover','press']){
          if(state==='hover') await page.mouse.move(124,336)
          if(state==='press') await page.mouse.down()
          await settle(page)
          const row=await page.evaluate(inspect)
          assert.equal(row.Projects.hover,state!=='rest')
          assert.equal(row.Projects.press,state==='press')
          const name=mode+'-'+state
          const hashes=await capture(page,root+'/'+key+'-'+name+'.png',{frozen:true})
          assert.deepEqual(await page.evaluate(inspect),row)
          states[name]={row,hashes}
        }
        await page.mouse.move(1,1)
        await page.mouse.up()
        // Releasing outside the tree avoids activation but may leave a drag selection.
        await page.mouse.click(1,1)
      }
      for(const state of ['rest','hover','press'])
        assert.deepEqual(states['custom-'+state].row,states['restore-'+state].row)
      fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({version,browser:browser.version(),states},null,2))
      await page.close()
    }
  } finally {await browser.close()}
}
run().catch(error=>{console.error(error);process.exitCode=1})
