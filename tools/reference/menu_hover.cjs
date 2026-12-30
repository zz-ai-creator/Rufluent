const fs = require('node:fs')
const assert = require('node:assert/strict')
const {chromium} = require('playwright-core')
const version = require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const code = require('esbuild').buildSync({entryPoints:['menus.jsx'],bundle:true,write:false}).outputFiles[0].text
async function run(){
  const root=fs.mkdtempSync('../../target/rust/menu-hover-web-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try{
    for(const theme of ['light','dark'])for(const scale of [1,2]){
      const page=await browser.newPage({viewport:{width:400,height:320},deviceScaleFactor:scale,reducedMotion:'reduce'})
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(d=>{window.dark=d;window.nested=true},theme==='dark')
      await page.clock.install({time:new Date('2026-01-01T00:00:00Z')})
      await page.addScriptTag({content:code})
      await page.waitForSelector('button')
      await page.keyboard.press('Tab')
      await page.keyboard.press('Enter')
      await page.waitForSelector('[role=menu]')
      await page.clock.pauseAt(new Date('2026-01-01T00:00:10Z'))
      const states=[]
      for(const step of ['Share',200,'Copy',550,'Share',499,1,50,'Mail',600,'Delete',499,1,100]){
        let action
        if(typeof step==='number'){
          await page.clock.runFor(step)
          action={advanceMs:step}
        }else{
          const {x,y,width,height}=await page.getByRole('menuitem',{name:step}).boundingBox()
          action={pointerMove:[x+width/2,y+height/2]}
          await page.mouse.move(...action.pointerMove)
        }
        // Allow React to commit without advancing the virtual clock.
        await page.waitForTimeout(40)
        states.push({action,...await page.evaluate(()=>({
          focus:document.activeElement.textContent,
          expanded:document.querySelector('[role=menuitem][aria-haspopup]').getAttribute('aria-expanded'),
          events:window.events.slice()
        }))})
      }
      console.log(theme,scale,states.map(s=>s.focus+(s.expanded==='true'?'+':'-')).join(' '))
      fs.writeFileSync(root+'/'+theme+'-'+scale+'.json',JSON.stringify({version,states},null,2))
      await page.close()
    }
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
