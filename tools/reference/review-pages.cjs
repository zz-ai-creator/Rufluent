const fs = require('node:fs')
const path = require('node:path')
const assert = require('node:assert/strict')
const from = require('node:module').createRequire(path.resolve('package.json'))
const { chromium } = from('playwright-core')
const { capture, settle } = from('./stable.cjs')
const version = from('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const code = from('esbuild').buildSync({stdin:{contents:fs.readFileSync(path.join(__dirname,'review-pages.jsx'),'utf8'),loader:'jsx',resolveDir:process.cwd()},bundle:true,write:false}).outputFiles[0].text
const actions = JSON.parse(fs.readFileSync('../../examples/providers/ReviewPages.json')).filter(a=>a.click||a.key)
async function main(){
  const root=fs.mkdtempSync('../../target/rust/review-pages-web-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try {
    for(const theme of ['light','dark']) for(const scale of [1,2]){
      const key=theme+'-'+scale
      const page=await browser.newPage({viewport:{width:580,height:420},deviceScaleFactor:scale,reducedMotion:'reduce',offline:true})
      page.setDefaultTimeout(5000)
      page.on('pageerror',e=>console.error(e.message))
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(t=>window.dark=t==='dark',theme)
      await page.addScriptTag({content:code})
      await page.waitForSelector('button[aria-label="Next topic"]:enabled')
      const states=[]
      for(const action of [null,...actions]){
        if(action?.key) await page.keyboard.press(action.key)
        if(action?.click) await page.getByRole('button',{name:action.click,exact:true}).click()
        // Let Embla finish scrolling and release the transient compositing layer.
        if(action?.key==='Enter'||action?.click==='Previous topic') await page.waitForTimeout(1500)
        await settle(page)
        await page.evaluate(async()=>{
          const slider=document.querySelector('.fui-CarouselSlider')
          let last, stable=0
          for(let i=0;i<240;i++){
            await new Promise(requestAnimationFrame)
            const current=getComputedStyle(slider).transform
            stable=current===last ? stable+1 : 0
            if(stable===8) return
            last=current
          }
          throw Error('Carousel did not settle')
        })
        const hashes=await capture(page,root+'/'+key+'-'+states.length+'.png',{store:root+'/frames'})
        const state=await page.evaluate(()=>{
          function name(el){return el.getAttribute('aria-label')||el.innerText.trim()}
          const boxes=[...document.querySelectorAll('button,[role=menuitem],[role=dialog],[role=menu]')].filter(el=>el.getClientRects().length).map(el=>{
            const {x,y,width,height}=el.getBoundingClientRect()
            return {name:name(el),x,y,width,height,role:el.getAttribute('role')||el.localName,disabled:el.matches(':disabled'),expanded:el.getAttribute('aria-expanded')}
          })
          const viewport=document.querySelector('.fui-CarouselViewport').getBoundingClientRect()
          const slide=[...document.querySelectorAll('.fui-CarouselCard')].find(el=>Math.abs(el.getBoundingClientRect().left-viewport.left)<1)
          const textBoxes = [document.querySelector('.fui-Title1'), slide].map(el=>{
            const {x,y,width,height}=el.getBoundingClientRect()
            return {x,y,width,height,name:el.innerText}
          })
          return {boxes,textBoxes,title:slide?.innerText,focus:document.activeElement===document.body?null:name(document.activeElement)}
        })
        assert(state.title)
        states.push({action,...state,hashes})
        console.log(key,states.length,state.title,state.focus)
      }
      fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({version,browser:browser.version(),states}))
      await page.close()
    }
  } finally {await browser.close()}
}
main().catch(e=>{console.error(e);process.exitCode=1})
